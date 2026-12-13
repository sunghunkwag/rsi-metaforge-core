"""Track R: the gates' procedures (fixed machinery; ``rsi6/registry/track_r.json`` is their registration).

``r1`` runs the arms of the R1 decision on one panel in one job, interleaved generation by generation, measures the
CPU-seconds of every pass, builder call and test, adds the CPU-matched controls the registration asks for, and reads
the panel by exact McNemar tests with Holm's correction (``rsi6/experiments/paired.py``). Its null calibration runs the
same procedure on the development panel (``panel=None``) so that no sealed panel is spent.
"""
from __future__ import annotations

import math
import time

from rsi6.experiments.paired import holm, mcnemar
from rsi6.improver import chain as C

BAND = 0.10
MAX_STEPS = 20


def run_arm(world, builder, generations: int, scale: float, test_units: float, guard=None, log=print) -> dict:
    """``generations`` passes from M6 with every unit scaled by ``scale``, then the test at ``test_units * scale``."""
    state = world.m6
    hist, gens, cpu = [], [], 0.0
    for g in range(generations):
        out = C.generation(world, builder, state, guard=guard, scale=scale)
        hist.append({"events": out["events"], "rows": out["rows"]})
        world.history = hist
        state, bcpu = C.build(world, builder, hist, state, guard=guard)
        cpu += out["cpu_seconds"] + bcpu
        gens.append({k: v for k, v in out.items() if k != "events"} | {"n_events": len(out["events"]),
                                                                       "builder_cpu_seconds": bcpu,
                                                                       "model_state": state})
    t = C.test(world, builder, state, test_units * scale, guard=guard)
    cpu += t["cpu_seconds"]
    if log:
        log(f"    {generations} generation(s) at scale {scale:.2f}: train {[x['proved'] for x in gens]}, "
            f"test {t['proved']} of {t['of']}, {cpu:.1f} CPU s")
    return {"generations": gens, "test": t, "cpu_seconds": round(cpu, 2), "scale": scale}


def _matched(world, builder, generations, target_cpu, first, test_units, guard, log) -> dict:
    """The cheaper arm's units raised in steps of at most 10% until its CPU lies within the band of ``target_cpu``."""
    scale, tried = 1.0, []
    run = first
    for _ in range(MAX_STEPS):
        if abs(run["cpu_seconds"] - target_cpu) <= BAND * target_cpu:
            return {"run": run, "tried": tried, "void": False}
        if run["cpu_seconds"] > target_cpu:
            return {"run": run, "tried": tried, "void": True}
        scale = round(scale * 1.1, 6)
        run = run_arm(world, builder, generations, scale, test_units, guard, log)
        tried.append({"scale": scale, "cpu_seconds": run["cpu_seconds"], "proved": run["test"]["proved"]})
    return {"run": run, "tried": tried, "void": True}


def r1(world, found, base, generations: int = 3, test_units: float = 20000.0, guard=None, log=print) -> dict:
    """R1's decision on the development panel (null calibration) for builder ``found`` against builder ``base``."""
    t0 = time.time()
    if log:
        log("  F (found builder), B0, and QF (F given one generation with the chain's whole budget):")
    arms = {}
    arms["F"] = run_arm(world, found, generations, 1.0, test_units, guard, log)
    arms["B0"] = run_arm(world, base, generations, 1.0, test_units, guard, log)
    arms["QF"] = run_arm(world, found, 1, float(generations), test_units / generations, guard, log)
    target = arms["F"]["cpu_seconds"]
    controls = {}
    for name, builder, gens, tu in (("B0", base, generations, test_units),
                                    ("QF", found, 1, test_units / generations)):
        run = arms[name]
        if abs(run["cpu_seconds"] - target) > BAND * target:
            if run["cpu_seconds"] < target:
                if log:
                    log(f"  CPU-matched control for {name} (CPU {run['cpu_seconds']:.1f} against F's {target:.1f}):")
                if name == "QF":
                    base_scale = float(generations)
                    m = {"run": run, "tried": [], "void": True}
                    scale = base_scale
                    for _ in range(MAX_STEPS):
                        scale = round(scale * 1.1, 6)
                        r = run_arm(world, found, 1, scale, tu, guard, log)
                        m["tried"].append({"scale": scale, "cpu_seconds": r["cpu_seconds"], "proved": r["test"]["proved"]})
                        m["run"] = r
                        if abs(r["cpu_seconds"] - target) <= BAND * target:
                            m["void"] = False
                            break
                        if r["cpu_seconds"] > target:
                            break
                    controls[name] = m
                else:
                    controls[name] = _matched(world, builder, gens, target, run, tu, guard, log)
            else:
                controls[name] = {"run": run, "tried": [], "void": False,
                                  "note": "the opponent used more CPU than F: F is the cheaper arm, compared as run"}
    compared = {name: (controls[name]["run"] if name in controls else arms[name]) for name in ("B0", "QF")}
    void = {name: bool(controls.get(name, {}).get("void")) for name in ("B0", "QF")}
    items = [x["label"] for x in arms["F"]["test"]["rows"]]
    solved = lambda run: [x["label"] for x in run["test"]["rows"] if x["proved"]]  # noqa: E731
    tests = {f"F_vs_{n}": mcnemar(solved(arms["F"]), solved(compared[n]), items) for n in ("B0", "QF")}
    adj = holm({k: v["p"] for k, v in tests.items()})
    need = math.ceil(0.01 * len(items))
    holds = (all(adj[k]["rejected"] and tests[k]["gained"] > tests[k]["lost"] for k in tests)
             and tests["F_vs_B0"]["difference"] >= need and not any(void.values()))
    return {"arms": {k: _slim(v) for k, v in arms.items()},
            "controls": {k: {kk: (_slim(vv) if kk == "run" else vv) for kk, vv in v.items()} for k, v in controls.items()},
            "tests": tests, "holm": adj, "need": need, "void": void, "holds": holds,
            "seconds": round(time.time() - t0, 1)}


def _slim(run: dict) -> dict:
    return run
