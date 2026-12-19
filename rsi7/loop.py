"""The loop of RSI-7: a rule is improved generation after generation, and what differs between
the arms is only *who searches for the successor*.

Arms (all start from the same rule, see the same problems, the same seeds and the same number of
evaluations in every generation):

* ``rec``       the current rule searches for its own successor (the recursive arm);
* ``fix_init``  the starting rule searches for every successor (the improver is never replaced);
* ``hand``      a hand-written rule (for example separable CMA-ES) searches for every successor.

A successor is adopted only if it beats the incumbent on problems the search did not see.
"""
from __future__ import annotations

import time
from dataclasses import asdict, dataclass

import numpy as np

from . import engine as E
from .stats import sign_flip


@dataclass(frozen=True)
class Config:
    n_meta: int = 32             # candidates per generation of a meta-step
    t_meta: int = 30             # generations of a meta-step
    sigma0: float = 0.2          # starting scale of a meta-step, in units of theta
    batch_per_family: int = 8    # problems of every train family in a batch
    fresh: bool = True           # a new batch every generation of a meta-step (else one per step)
    val_per_family: int = 200    # fresh problems of every train family that decide adoption
    alpha: float = 0.05          # level of the adoption gate (two-sided sign-flip test)
    elite: int = 0               # the second chance (rsi7/PLAN_S2.md): 0 recommends the mean only
    select_per_family: int = 16  # problems of every train family that pick among the elite
    families: tuple = E.TRAIN_FAMILIES


def stream(*keys) -> int:
    """An integer seed that depends on its keys only."""
    return int(np.random.default_rng([20261219] + [int(k) for k in keys]).integers(1, 2**31 - 1))


def compare(theta_new, theta_old, tasks: E.Tasks, resamples: int = 4000, scale: dict | None = None) -> dict:
    """The new rule against the old on the same problems and seeds. Negative is better for the
    new rule. ``utility`` is the mean over families of the family's mean squashed difference (the
    quantity a meta-step optimizes); ``score`` the same with the raw difference of log10 scores."""
    S = [E.scores(E.Rule.learned(theta_new), tasks), E.scores(E.Rule.learned(theta_old), tasks)]
    diff = S[0] - S[1]
    util = np.tanh(diff / E.task_scale(tasks, scale))
    by_u, by_s, per_family = {}, {}, {}
    for f in sorted(set(int(x) for x in tasks.fam)):
        mask = tasks.fam == f
        by_u[f] = util[mask]
        by_s[f] = diff[mask]
        per_family[E.FAMILY_NAMES[f]] = {"score": float(diff[mask].mean()), "utility": float(util[mask].mean()),
                                         "new": float(S[0][mask].mean()), "old": float(S[1][mask].mean())}
    test = sign_flip(by_u, resamples=resamples)
    return {"utility": test["mean"], "p": test["p"], "n": test["n"],
            "score": float(np.mean([v.mean() for v in by_s.values()])), "per_family": per_family}


def run_loop(arm: str, theta0, generations: int, cfg: Config, loop_seed: int, hand: E.Rule | None = None,
             monitor: dict | None = None, log=None) -> dict:
    """Run one arm for ``generations`` generations from ``theta0``. Every generation: a batch of
    problems and a validation set drawn from ``loop_seed`` and the generation (the same for every
    arm), one meta-step by the arm's improver, and the adoption gate."""
    theta_init = np.array(theta0, dtype=np.float64)
    theta = theta_init.copy()
    records, cpu0 = [], time.process_time()
    for g in range(1, generations + 1):
        if cfg.fresh:
            def batch(t, g=g):
                return E.draw_tasks(stream(loop_seed, g, 1, t), cfg.families, cfg.batch_per_family)
        else:
            batch = E.draw_tasks(stream(loop_seed, g, 1), cfg.families, cfg.batch_per_family)
        val = E.draw_tasks(stream(loop_seed, g, 2), cfg.families, cfg.val_per_family)
        if arm == "rec":
            improver = E.Rule.learned(theta)
        elif arm == "fix_init":
            improver = E.Rule.learned(theta_init)
        elif arm == "hand":
            improver = hand
        else:
            raise ValueError(arm)
        c0 = time.process_time()
        select = E.draw_tasks(stream(loop_seed, g, 4), cfg.families, cfg.select_per_family) if cfg.elite else None
        cand, trace = E.meta_step(improver, theta, batch, cfg.n_meta, cfg.t_meta, cfg.sigma0,
                                  seed=stream(loop_seed, g, 3), elite=cfg.elite, select=select)
        cpu_step = time.process_time() - c0
        gate = compare(cand, theta, val)
        adopted = bool(gate["utility"] < 0.0 and gate["p"] < cfg.alpha)
        rec = {"generation": g, "improver": improver.name(), "parent": E.digest(theta),
               "candidate": E.digest(cand), "gate_utility": gate["utility"], "gate_p": gate["p"],
               "gate_score": gate["score"], "adopted": adopted, "cpu_step": cpu_step,
               "search_best": trace[-1][0], "search_median": trace[-1][1], "search_step": trace[-1][2]}
        if cfg.elite:                # the last trace row is the choice: which of mean (0) and elite (1..)
            rec["recommended"] = int(trace[-1][2])
        if adopted:
            theta = cand
        rec["rule"] = E.digest(theta)
        rec["theta"] = [float(x) for x in theta]
        if monitor:
            rec["monitor"] = {name: float(E.scores(E.Rule.learned(theta), tk).mean()) for name, tk in monitor.items()}
        records.append(rec)
        if log:
            log(f"{arm:9s} seed {loop_seed} g{g:02d} gate {gate['utility']:+.4f} (p {gate['p']:.4f}) "
                f"{'ADOPT' if adopted else 'keep '} score {gate['score']:+.3f}"
                + ("" if not monitor else "  " + " ".join(f"{k} {v:+.3f}" for k, v in rec["monitor"].items())))
    return {"arm": arm, "loop_seed": loop_seed, "config": asdict(cfg), "hand": None if hand is None else hand.name(),
            "theta0": [float(x) for x in theta_init], "final": [float(x) for x in theta],
            "records": records, "cpu": time.process_time() - cpu0}
