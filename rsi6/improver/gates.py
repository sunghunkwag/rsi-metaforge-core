"""Track R: the gates' procedures (fixed machinery; ``rsi6/registry/track_r.json`` is their registration).

``r1`` runs the arms of the R1 decision on one panel in one job, interleaved generation by generation, measures the
CPU-seconds of every pass, builder call and test, adds the CPU-matched controls the registration asks for, and reads
the panel by exact McNemar tests with Holm's correction (``rsi6/experiments/paired.py``). Its null calibration runs the
same procedure on the development panel (``panel=None``) so that no sealed panel is spent.

The compute rule (``gates.R1.compute``; ``rsi6/RESEARCH_PLAN.md``, section 14, rule 3), as this module applies it to
each of the two comparisons (F against B0, F against QF): when the cheaper arm's CPU lies within 10% of the other
arm's, the two are compared as run; otherwise the cheaper arm, whichever it is (F included), is run again with its
units (per attempt, allowance and test) raised by a factor of 1.1 a step, until its CPU lies within 10% of the other
arm's, and the first run inside the band is the one compared. A step that overshoots the band ends the control (more
units only cost more), and so does the twentieth step; a control that ends outside the band makes its comparison void.
The controls that one reading needs are run interleaved with each other, generation by generation.

Bug fix of 2026-12-16 (Track R run 5; run 2's reading of three departures from the registration, failing tests first:
``rsi6.tests.test_improver.R1Procedure``): (a) the arms ran one after another; (b) when F was the cheaper arm the
opponent was compared as run; (c) the run made at the twentieth step was never checked against the band.
"""
from __future__ import annotations

import math
import time

from rsi6.experiments.paired import holm, mcnemar
from rsi6.improver import chain as C

BAND = 0.10
MAX_STEPS = 20
STEP = 1.1


class Arm:
    """One arm: ``generations`` passes from M6 with every unit scaled by ``scale``, then the test at ``test_units *
    scale``, advanced one pass (or the test) at a time so that arms can be interleaved. Each arm starts with no record
    of any other arm."""

    def __init__(self, world, builder, generations: int, scale: float, test_units: float, guard=None, name="arm"):
        self.world, self.builder, self.generations, self.scale = world, builder, generations, scale
        self.test_units, self.guard, self.name = test_units, guard, name
        self.state, self.hist, self.gens, self.cpu, self.test = world.m6, [], [], 0.0, None

    def next_pass(self) -> None:
        out = C.generation(self.world, self.builder, self.state, guard=self.guard, scale=self.scale, history=self.hist)
        self.hist.append({"events": out["events"], "rows": out["rows"]})
        self.state, bcpu = C.build(self.world, self.builder, self.hist, self.state, guard=self.guard)
        self.cpu += out["cpu_seconds"] + bcpu
        self.gens.append({k: v for k, v in out.items() if k != "events"} | {"n_events": len(out["events"]),
                                                                           "builder_cpu_seconds": bcpu,
                                                                           "model_state": self.state})

    def run_test(self) -> None:
        self.test = C.test(self.world, self.builder, self.state, self.test_units * self.scale, guard=self.guard)
        self.cpu += self.test["cpu_seconds"]

    def result(self) -> dict:
        return {"generations": self.gens, "test": self.test, "cpu_seconds": round(self.cpu, 2), "scale": self.scale}


def interleave(arms: list, log=print) -> list:
    """Pass 1 of every arm, then pass 2 of every arm that has one, and so on; then every arm's test, in the same
    order. Returns each arm's result."""
    for g in range(max(a.generations for a in arms)):
        for a in arms:
            if g < a.generations:
                a.next_pass()
    for a in arms:
        a.run_test()
        if log:
            log(f"    {a.name}: {a.generations} generation(s) at scale {a.scale:.4f}: train "
                f"{[x['proved'] for x in a.gens]}, test {a.test['proved']} of {a.test['of']}, {a.cpu:.1f} CPU s")
    return [a.result() for a in arms]


def run_arm(world, builder, generations: int, scale: float, test_units: float, guard=None, log=print) -> dict:
    """One arm alone."""
    return interleave([Arm(world, builder, generations, scale, test_units, guard)], log)[0]


def in_band(cpu: float, target: float) -> bool:
    return abs(cpu - target) <= BAND * target


def _controls(world, specs: dict, guard, log) -> dict:
    """``specs``: comparison -> (arm name, builder, generations, base scale, test units, target CPU) of the arm to
    raise. Raises every one of them a step at a time, interleaved, until each lands in its band, overshoots it, or has
    taken ``MAX_STEPS`` steps."""
    state = {k: {"scale": v[3], "tried": [], "run": None, "void": True, "ended": None} for k, v in specs.items()}
    for step in range(1, MAX_STEPS + 1):
        open_ = [k for k in specs if state[k]["ended"] is None]
        if not open_:
            break
        arms = []
        for k in open_:
            name, builder, gens, _, tu, _ = specs[k]
            state[k]["scale"] = round(state[k]["scale"] * STEP, 6)
            arms.append(Arm(world, builder, gens, state[k]["scale"], tu, guard, name=f"{name} raised for {k}"))
        if log:
            log(f"  CPU-matched controls, step {step}: {', '.join(a.name for a in arms)}")
        for k, run in zip(open_, interleave(arms, log)):
            target = specs[k][5]
            s = state[k]
            s["run"] = run
            s["tried"].append({"step": step, "scale": run["scale"], "cpu_seconds": run["cpu_seconds"],
                               "proved": run["test"]["proved"]})
            if in_band(run["cpu_seconds"], target):
                s["void"], s["ended"] = False, "in the band"
            elif run["cpu_seconds"] > target:
                s["ended"] = "overshot the band"
    for k in specs:
        if state[k]["ended"] is None:
            state[k]["ended"] = f"{MAX_STEPS} steps without landing in the band"
    return state


def r1(world, found, base, generations: int = 3, test_units: float = 20000.0, guard=None, log=print) -> dict:
    """R1's decision on the development panel (null calibration) for builder ``found`` against builder ``base``."""
    t0 = time.time()
    if log:
        log("  F (found builder), B0, and QF (F given one generation with the chain's whole budget), interleaved:")
    qf_units = test_units / generations
    F, B0, QF = interleave([Arm(world, found, generations, 1.0, test_units, guard, "F"),
                            Arm(world, base, generations, 1.0, test_units, guard, "B0"),
                            Arm(world, found, 1, float(generations), qf_units, guard, "QF")], log)
    arms = {"F": F, "B0": B0, "QF": QF}
    # the arm each comparison may raise: (arm name, builder, generations, base scale, test units)
    how = {"F": ("F", found, generations, 1.0, test_units), "B0": ("B0", base, generations, 1.0, test_units),
           "QF": ("QF", found, 1, float(generations), qf_units)}
    specs, compared = {}, {}
    for opp in ("B0", "QF"):
        key = f"F_vs_{opp}"
        cheaper, dearer = ("F", opp) if F["cpu_seconds"] < arms[opp]["cpu_seconds"] else (opp, "F")
        target = arms[dearer]["cpu_seconds"]
        compared[key] = {"F": F, opp: arms[opp], "raised": None, "target_cpu_seconds": target, "tried": [],
                         "ended": "compared as run: the cheaper arm within the band"}
        if not in_band(arms[cheaper]["cpu_seconds"], target):
            specs[key] = how[cheaper] + (target,)
            compared[key]["raised"] = cheaper
            if log:
                log(f"  {key}: {cheaper} ({arms[cheaper]['cpu_seconds']:.1f} CPU s) is outside the band of "
                    f"{dearer}'s {target:.1f}: {cheaper}'s units are raised")
    void = {"B0": False, "QF": False}
    if specs:
        done = _controls(world, specs, guard, log)
        for key, s in done.items():
            c = compared[key]
            c[c["raised"]] = s["run"]
            c["tried"], c["ended"] = s["tried"], s["ended"]
            void[key[len("F_vs_"):]] = s["void"]
    items = [x["label"] for x in F["test"]["rows"]]
    solved = lambda run: [x["label"] for x in run["test"]["rows"] if x["proved"]]  # noqa: E731
    tests = {}
    for opp in ("B0", "QF"):
        c = compared[f"F_vs_{opp}"]
        tests[f"F_vs_{opp}"] = mcnemar(solved(c["F"]), solved(c[opp]), items)
    adj = holm({k: v["p"] for k, v in tests.items()})
    need = math.ceil(0.01 * len(items))
    holds = (all(adj[k]["rejected"] and tests[k]["gained"] > tests[k]["lost"] for k in tests)
             and tests["F_vs_B0"]["difference"] >= need and not any(void.values()))
    controls = {k: {"raised": c["raised"], "tried": c["tried"], "ended": c["ended"], "void": void[k[len("F_vs_"):]],
                    "run": c[c["raised"]]}
                for k, c in compared.items() if c["raised"]}
    slim = {k: {"raised": c["raised"], "target_cpu_seconds": c["target_cpu_seconds"], "ended": c["ended"],
                "tried": c["tried"],
                **{a: {"scale": c[a]["scale"], "cpu_seconds": c[a]["cpu_seconds"], "proved": c[a]["test"]["proved"]}
                   for a in ("F", k[len("F_vs_"):])}}
            for k, c in compared.items()}
    return {"arms": arms, "controls": controls, "compared": slim, "tests": tests, "holm": adj, "need": need,
            "void": void, "holds": holds, "band": BAND, "max_steps": MAX_STEPS, "step": STEP,
            "seconds": round(time.time() - t0, 1)}


def fisher_greater(k1: int, n1: int, k2: int, n2: int) -> float:
    """One-sided Fisher's exact test that group 1's fraction of successes exceeds group 2's: P(K >= k1), K being the
    successes among group 1's ``n1`` items when the ``k1 + k2`` successes of all ``n1 + n2`` items fall at random."""
    if not (0 <= k1 <= n1 and 0 <= k2 <= n2) or n1 + n2 == 0:
        raise ValueError("counts out of range")
    total, succ = n1 + n2, k1 + k2
    tail = sum(math.comb(succ, x) * math.comb(total - succ, n1 - x) for x in range(k1, min(succ, n1) + 1))
    return tail / math.comb(total, n1)


def r2(prime: list, base: list, control: list = None, alpha: float = 0.05) -> dict:
    """R2's first part (``rsi6/registry/track_r.json``, ``gates.R2.decision``). ``prime``, ``base`` and ``control``
    are lists, one per meta-seed in the order registered, of the beats-parent outcomes (True or False) of the
    candidates the improver proposed under that seed (a builder proposed twice is counted each time, with its one
    screen). ``control`` is I given I''s measured meta-compute; ``None`` when I' spent no more than I, so that the
    control is I itself. It holds iff the one-sided Fisher tests of I' against I and of I' against the control are both
    rejected by Holm's correction at the family-wise ``alpha``, I''s fraction exceeds I's under every meta-seed (the
    k-th seed of I' paired with the k-th of I), and I' and I generated the same number of candidates (at least 24)
    under the same number of meta-seeds (at least two); if not, the reading is void."""
    control = base if control is None else control
    pooled = lambda arm: (sum(map(bool, sum(arm, []))), len(sum(arm, [])))  # noqa: E731
    kp, np_ = pooled(prime)
    kb, nb = pooled(base)
    kc, nc = pooled(control)
    void = []
    if len(prime) != len(base) or len(prime) < 2:
        void.append("I' and I need the same number of meta-seeds, at least two")
    if np_ != nb or np_ < 24:
        void.append("I' and I need the same number of candidates, at least 24")
    tests = {"Iprime_vs_I": fisher_greater(kp, np_, kb, nb), "Iprime_vs_C": fisher_greater(kp, np_, kc, nc)}
    adj = holm(tests, alpha)
    by_seed = [{"Iprime": [sum(map(bool, a)), len(a)], "I": [sum(map(bool, b)), len(b)],
                "above": (sum(map(bool, a)) / len(a) if a else 0.0) > (sum(map(bool, b)) / len(b) if b else 0.0)}
               for a, b in zip(prime, base)]
    every_seed = bool(by_seed) and all(s["above"] for s in by_seed)
    holds = not void and all(v["rejected"] for v in adj.values()) and every_seed
    return {"counts": {"Iprime": [kp, np_], "I": [kb, nb], "C": [kc, nc]}, "tests": tests, "holm": adj,
            "by_seed": by_seed, "every_seed": every_seed, "void": void, "holds": holds}
