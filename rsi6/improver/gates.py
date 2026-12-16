"""Track R: the gates' procedures (fixed machinery; ``rsi6/registry/track_r.json`` is their registration).

``r1`` runs the arms of the R1 decision on one panel in one job, interleaved generation by generation, measures the
CPU-seconds of every pass, builder call and test, adds the CPU-matched controls the registration asks for, and reads
the panel by exact McNemar tests with Holm's correction (``rsi6/experiments/paired.py``). Its null calibration runs the
same procedure on the development panel (``panel=None``) so that no sealed panel is spent.
"""
from __future__ import annotations

from copy import deepcopy
import math
import time

from rsi6.experiments.paired import holm, mcnemar
from rsi6.improver import chain as C

BAND = 0.10
MAX_STEPS = 20


def _run_arms(world, specs, guard, log):
    """Advance each active arm once per round. Test all final models in the same order."""
    states = {key: deepcopy(world.m6) for key in specs}
    history = {key: [] for key in specs}
    runs = {key: dict(generations=[], cpu_seconds=0.0, scale=spec[2]) for key, spec in specs.items()}
    for g in range(max(spec[1] for spec in specs.values())):
        for key, (builder, generations, scale, _) in specs.items():
            if g >= generations:
                continue
            hist, run = history[key], runs[key]
            out = C.generation(world, builder, states[key], guard=guard, scale=scale, history=hist)
            hist.append({"events": out["events"], "rows": out["rows"]})
            states[key], bcpu = C.build(world, builder, hist, states[key], guard=guard)
            run["cpu_seconds"] += out["cpu_seconds"] + bcpu
            run["generations"].append({k: v for k, v in out.items() if k != "events"} |
                                      {"n_events": len(out["events"]), "builder_cpu_seconds": bcpu,
                                       "model_state": states[key]})
    for key, (builder, generations, scale, test_units) in specs.items():
        run = runs[key]
        t = C.test(world, builder, states[key], test_units * scale, guard=guard)
        run["test"] = t
        run["cpu_seconds"] = round(run["cpu_seconds"] + t["cpu_seconds"], 2)
        if log:
            log(f"    {key} {generations} generation(s) at scale {scale:.2f}: "
                f"train {[x['proved'] for x in run['generations']]}, "
                f"test {t['proved']} of {t['of']}, {run['cpu_seconds']:.1f} CPU s")
    return runs


def run_arm(world, builder, generations: int, scale: float, test_units: float, guard=None, log=print) -> dict:
    """``generations`` passes from M6 with every unit scaled by ``scale``, then the test at ``test_units * scale``."""
    return _run_arms(world, {"single": (builder, generations, scale, test_units)}, guard, log)["single"]


def _matched(world, specs, arms, opponent, guard, log):
    """Increase the cheaper arm from its original scale. The 10% band is relative to F."""
    pair = {"F": arms["F"], opponent: arms[opponent]}
    cheaper = min(pair, key=lambda k: pair[k]["cpu_seconds"])
    builder, generations, scale, test_units = specs[cheaper]
    tried = []
    for step in range(MAX_STEPS + 1):
        f, other = pair["F"]["cpu_seconds"], pair[opponent]["cpu_seconds"]
        matched = abs(f - other) <= BAND * f
        if matched or step == MAX_STEPS:
            break
        scale *= 1.1
        run = run_arm(world, builder, generations, scale, test_units, guard, log)
        pair[cheaper] = run
        tried.append({"scale": scale, "cpu_seconds": run["cpu_seconds"], "proved": run["test"]["proved"]})
    control = {"arm": cheaper, "run": pair[cheaper], "tried": tried, "void": not matched} if tried else None
    return pair, control


def r1(world, found, base, generations: int = 3, test_units: float = 20000.0, guard=None, log=print) -> dict:
    """R1's decision on the development panel (null calibration) for builder ``found`` against builder ``base``."""
    t0 = time.time()
    if log:
        log("  F (found builder), B0, and QF (F given one generation with the chain's whole budget):")
    specs = {"F": (found, generations, 1.0, test_units), "B0": (base, generations, 1.0, test_units),
             "QF": (found, 1, float(generations), test_units / generations)}
    arms = _run_arms(world, specs, guard, log)
    items = [x["label"] for x in arms["F"]["test"]["rows"]]

    def solved(run):
        return [x["label"] for x in run["test"]["rows"] if x["proved"]]

    controls, void, tests = {}, {}, {}
    for name in ("B0", "QF"):
        pair, control = _matched(world, specs, arms, name, guard, log)
        if control:
            controls[name] = control
        void[name] = bool(control and control["void"])
        tests[f"F_vs_{name}"] = mcnemar(solved(pair["F"]), solved(pair[name]), items)
    adj = holm({k: v["p"] for k, v in tests.items()})
    need = math.ceil(0.01 * len(items))
    holds = (all(adj[k]["rejected"] and tests[k]["gained"] > tests[k]["lost"] for k in tests)
             and tests["F_vs_B0"]["difference"] >= need and not any(void.values()))
    return {"arms": arms, "controls": controls, "tests": tests, "holm": adj,
            "need": need, "void": void, "holds": holds, "seconds": round(time.time() - t0, 1)}
