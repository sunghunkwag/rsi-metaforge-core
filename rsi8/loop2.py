"""Level 2: a search for a better improver, its gate, and the loop of such searches.

A candidate improver is scored on its job: it is given level-1 episodes (``episodes.py``), and
what counts is how good the solvers it hands on are, against those of the incumbent improver on
the same episodes. The search
over candidates is run by a rule, and in the arm ``rec`` that rule is the improver itself: it
searches for its own successor, on the criterion of being a better improver.

Arms (all see the same episodes and seeds and make the same number of episode runs):

``rec``          the current improver searches (continuous numbers, the frame of RSI-7)
``tern``         the same with ternary connections (``tern.py``)
``fix_init``     the starting improver searches at every generation and is never replaced as the searcher
``hand:sepcma``  separable CMA-ES searches
"""
from __future__ import annotations

import time
from dataclasses import asdict, dataclass

import numpy as np

from rsi7 import engine as E
from rsi7.loop import stream
from rsi7.stats import sign_flip

from . import tern as TN
from .episodes import DEV, TRAIN, Size, draw_episode, product, versus

ARMS = ("rec", "tern", "fix_init", "hand:sepcma")


@dataclass(frozen=True)
class Config:
    n2: int = 12             # candidate improvers a generation of a level-2 search
    t2: int = 10             # generations of a level-2 search
    sigma2: float = 0.2      # its starting step
    e: int = 3               # episodes every candidate is scored on in a generation (the same for all)
    elite: int = 0           # candidates that may be recommended beside the search's mean (0: the mean only)
    e_select: int = 8        # fresh episodes that pick among them
    gate_train: int = 150    # fresh episodes of the gate on the train families
    gate_dev: int = 100      # and on the families no level-2 search sees
    alpha: float = 0.05
    monitor_train: int = 60
    monitor_dev: int = 40
    size: Size = Size()


def frame_of(arm: str) -> str:
    return "tern" if arm == "tern" else "real"


def start(frame: str) -> np.ndarray:
    """The starting improver: the designed rule of RSI-7, in the arm's frame."""
    return TN.designed(0) if frame == "tern" else E.theta_init(0)


def executed(lat, frame: str) -> np.ndarray:
    """The 171 numbers the core runs."""
    return TN.expand(lat) if frame == "tern" else np.asarray(lat, dtype=np.float64).copy()


def as_rule(lat, frame: str) -> E.Rule:
    return E.Rule.learned(executed(lat, frame))


def products(rule: E.Rule, episodes, size: Size) -> list:
    """The scores of what the improver hands on, episode by episode."""
    return [product(rule, ep, size)[1] for ep in episodes]


def against(a: list, b: list, episodes) -> np.ndarray:
    """Products ``a`` against products ``b``, episode by episode (negative: ``a`` is better)."""
    return np.array([versus(x, y, ep) for x, y, ep in zip(a, b, episodes)])


def l2_step(searcher: E.Rule, lat, frame: str, cfg: Config, seed: int, pool=TRAIN):
    """One search for a better improver, from ``lat``, run by ``searcher``. A candidate's value in
    a generation is the mean, over the generation's episodes, of its product against the
    incumbent's product on the same episode (lower is better). Returns what is recommended (the
    search's mean; with ``elite`` the best, on fresh episodes, of the mean and the elite), the
    trace and which was picked (0: the mean)."""
    lat = np.asarray(lat, dtype=np.float64)
    s = E.Search(searcher, d=lat.shape[0], N=cfg.n2, T=cfg.t2, x0=lat, sigma0=cfg.sigma2, seed=stream(seed, 3))
    inc = as_rule(lat, frame)
    trace, best = [], []
    for g in range(cfg.t2):
        X = s.ask()
        eps = [draw_episode(stream(seed, 1, g, i), pool, cfg.size) for i in range(cfg.e)]
        base = products(inc, eps, cfg.size)
        f = np.array([against(products(as_rule(x, frame), eps, cfg.size), base, eps).mean() for x in X])
        s.tell(f)
        trace.append([float(f.min()), float(np.median(f)), s.step_size()])
        if cfg.elite:
            best.extend((float(f[i]), X[i].copy()) for i in np.argsort(f)[:cfg.elite])
            best = sorted(best, key=lambda p: p[0])[:cfg.elite]
    if not cfg.elite:
        return s.mean(), trace, 0
    cands = [s.mean()] + [x for _, x in best]
    sel = [draw_episode(stream(seed, 4, i), pool, cfg.size) for i in range(cfg.e_select)]
    base = products(inc, sel, cfg.size)
    u = [float(against(products(as_rule(c, frame), sel, cfg.size), base, sel).mean()) for c in cands]
    pick = int(np.argmin(u))
    return cands[pick], trace, pick


def l2_gate(new, old, frame: str, cfg: Config, seed: int) -> dict:
    """The new improver's products against the old one's on fresh episodes: on the train families
    and on the families no level-2 search sees. Adopted when the pooled difference is significant
    and in the new one's favour and the unseen families' own mean is in its favour too."""
    a, b = as_rule(new, frame), as_rule(old, frame)
    d = {}
    for name, pool, n, key in (("train", TRAIN, cfg.gate_train, 5), ("dev", DEV, cfg.gate_dev, 6)):
        eps = [draw_episode(stream(seed, key, i), pool, cfg.size) for i in range(n)]
        d[name] = against(products(a, eps, cfg.size), products(b, eps, cfg.size), eps)
    test = sign_flip(d, resamples=4000)
    adopted = bool(test["mean"] < 0 and test["p"] < cfg.alpha and d["dev"].mean() < 0)
    return {"mean": test["mean"], "p": test["p"], "train": float(d["train"].mean()), "dev": float(d["dev"].mean()),
            "adopted": adopted, "values": {k: [round(float(x), 6) for x in v] for k, v in d.items()}}


def monitor(cfg: Config) -> dict:
    """Fixed episodes on which every improver of every loop is scored, with the products of
    separable CMA-ES on them as the reference. No decision reads it."""
    eps = {"train": [draw_episode(stream(4242, 1, i), TRAIN, cfg.size) for i in range(cfg.monitor_train)],
           "dev": [draw_episode(stream(4242, 2, i), DEV, cfg.size) for i in range(cfg.monitor_dev)]}
    return {"episodes": eps, "reference": {k: products(E.Rule.hand(E.SEPCMA), v, cfg.size) for k, v in eps.items()}}


def quality(rule: E.Rule, mon: dict, size: Size) -> dict:
    """An improver's products against those of separable CMA-ES on the monitor's episodes: negative
    means a better improver than separable CMA-ES, 0 as good."""
    return {k: float(against(products(rule, eps, size), mon["reference"][k], eps).mean())
            for k, eps in mon["episodes"].items()}


def run_loop(arm: str, generations: int, cfg: Config, loop_seed: int, mon: dict | None = None, log=print) -> dict:
    assert arm in ARMS
    frame = frame_of(arm)
    lat0 = start(frame)
    lat = lat0.copy()
    mon = monitor(cfg) if mon is None else mon
    q = quality(as_rule(lat, frame), mon, cfg.size)
    out = {"arm": arm, "frame": frame, "loop_seed": loop_seed, "config": asdict(cfg), "lat0": lat0.tolist(),
           "theta0": executed(lat0, frame).tolist(), "monitor0": q, "records": []}
    log(f"seed {loop_seed} {arm}: start, against separable CMA-ES as an improver: train {q['train']:+.4f} dev {q['dev']:+.4f}")
    c_all = time.process_time()
    for g in range(1, generations + 1):
        c0 = time.process_time()
        if arm == "hand:sepcma":
            searcher = E.Rule.hand(E.SEPCMA)
        else:
            searcher = as_rule(lat0 if arm == "fix_init" else lat, frame)
        cand, trace, pick = l2_step(searcher, lat, frame, cfg, seed=stream(loop_seed, g))
        gate = l2_gate(cand, lat, frame, cfg, seed=stream(loop_seed, g, 2))
        if gate["adopted"]:
            lat = cand
            q = quality(as_rule(lat, frame), mon, cfg.size)
        rec = {"generation": g, **gate, "recommended": pick, "search_best": trace[-1][0], "search_step": trace[-1][2],
               "trace": trace,
               "monitor": q, "lat": lat.tolist(), "theta": executed(lat, frame).tolist(),
               "connections": TN.connections(lat) if frame == "tern" else None, "cpu_step": time.process_time() - c0}
        out["records"].append(rec)
        log(f"{arm:11s} seed {loop_seed} g{g:02d} gate {gate['mean']:+.4f} (p {gate['p']:.4f}; train {gate['train']:+.4f} dev {gate['dev']:+.4f}) "
            f"{'ADOPT' if gate['adopted'] else 'keep '} pick {pick}  monitor {q['train']:+.4f} {q['dev']:+.4f}  {rec['cpu_step']:.0f} s")
    out["cpu"] = time.process_time() - c_all
    return out
