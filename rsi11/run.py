"""The runs: ``python -m rsi11.run lives --seed 1 --plan rsi11/runs/registered.json --out DIR`` lives the lives of all arms of one seed and gives them their
exams; ``python -m rsi11.run birth ...`` gives the mind of birth its exam with much larger purses.

The arms, all with the same laws around them and the same purse for every inquiry:

* ``self``    the tongue and the way improve, day after day, and what was learnt is used to learn;
* ``once``    at least as many units as ``self`` spent, but everything is found and tried with the mind of birth, and learnt once;
* ``tongue``  only the tongue improves; ``way``  only the way does;
* ``hand``    the way is one that the session wrote by hand from the same steps, and only the tongue improves;
* ``ready``   the way is written by hand around a step that the system does not have (``open``): the rule by which the parts of a law are put together again is
  the session's there, where the system has to find such rules by itself. Only the tongue improves.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import time
from pathlib import Path

from rsi11 import engine as E, inquiry as Q, laws as L, life as V, tongue as T

HAND = ((0, Q.HOLD, (), (), 10, 0, 1), (1, Q.HOLD, ("one", "two"), (), 13, 0, 9), (1, Q.HOLD, ("here", "there"), ("here",), 15, 0, 9), Q.BIRTH[0])
READY = ((1, Q.OPEN, (), (), 9, 0, 9), (0, Q.HOLD, (), (), 12, 0, 1), (1, Q.OPEN, (), (), 14, 0, 9), (2, Q.OPEN, (), (), 16, 0, 20), Q.BIRTH[0])
ARMS = ("self", "once", "tongue", "way", "hand", "ready")


def setting(plan: dict) -> V.Setting:
    return V.Setting(units=int(plan["units"]), steps=int(plan["steps"]), sample=tuple(plan["sample"]), follow=tuple(plan["follow"]), share=float(plan["share"]))


def exams(plan: dict, world: list | None) -> dict:
    """The laws of every exam. In development: open laws, for the rate laws those that the life did not have around it."""
    if plan["pool"] == "sealed":
        return {c: sorted(x.key for x in L.pool("sealed", c)) for c in plan["exams"]}
    return {c: sorted(x.key for x in L.pool("open", c) if world is None or x.key not in world) for c in plan["exams"]}


def record(mind: V.Mind) -> dict:
    t = mind.tongue
    return {"way": mind.way, "operations": [E.write(b) for b in t.bodies], "bodies": t.bodies, "cost": [[p, s, c, round(b, 4)] for (p, s), row in t.cost.items() for c, b in row.items()],
            "repeat": t.repeat, "word": sorted(([*k, round(v, 4)] for k, v in t.word.items()), key=str)}


def exam(mind: V.Mind, laws: dict, units: int, says: bool = False) -> dict:
    out = {}
    for name, keys in laws.items():
        t0, c0 = time.time(), V.spent_cpu()
        r = V.examine(mind, keys, units, 77)
        out[name] = {"units": [None if a["units"] == float("inf") else int(a["units"]) for a in r], "asked": [a["asked"] for a in r], "wrong": sum(a["wrong"] for a in r),
                     "cpu": round(V.spent_cpu() - c0, 2), "seconds": round(time.time() - t0, 2)}
        if says:
            out[name]["says"] = [a["says"] for a in r]
    return out


def machine() -> dict:
    cpu = next((line.split(":", 1)[1].strip() for line in open("/proc/cpuinfo") if line.startswith("model name")), "") if os.path.exists("/proc/cpuinfo") else ""
    return {"cpu": cpu, "python": platform.python_version(), "processes": int(os.environ.get("RSI11_PROCESSES", os.cpu_count() or 1))}


def lives(plan: dict, seed: int, out: Path):
    s, days = setting(plan), int(plan["days"])
    world = V.world_of(seed, s.share)
    laws, budget = exams(plan, set(world)), None
    out.mkdir(parents=True, exist_ok=True)
    (out / "laws.json").write_text(json.dumps(laws))
    for arm in plan["arms"]:
        t0, c0 = time.time(), V.spent_cpu()
        start = V.Mind(T.birth(), HAND if arm == "hand" else READY) if arm in ("hand", "ready") else None
        minds = V.live(seed, days, "tongue" if start else arm, s, say=lambda line: print(line[:400], flush=True), budget=budget, start=start)
        cpu = V.spent_cpu() - c0
        if arm == "self":
            budget = (sum(m["laws"] for m in minds), sum(m["ways"] for m in minds))
        rows = []
        for m in minds:
            last = m is minds[-1]
            row = {k: m[k] for k in ("day", "laws", "ways", "found", "known")}
            if last or arm == "self":
                row["exam"] = exam(m["mind"], laws, int(plan["purse"]), says=last)
            row["mind"] = record(m["mind"])
            rows.append(row)
        (out / f"{arm}.json").write_text(json.dumps({"seed": seed, "arm": arm, "plan": plan, "machine": machine(), "cpu_of_the_life": round(cpu, 1), "seconds": round(time.time() - t0, 1), "days": rows}))
        print(f"{arm} seed {seed}: life {cpu:.0f} s CPU;", {c: sum(u is not None for u in e["units"]) for c, e in rows[-1]["exam"].items()}, flush=True)


def birth(plan: dict, out: Path):
    """The mind of birth, with purses up to ``plan["birth"]``. Its way is one search of at most 2 ** 24 units; ``first_search`` and ``room`` let it take more."""
    out.mkdir(parents=True, exist_ok=True)
    laws = exams(plan, None)
    first = Q.BIRTH[0]
    mind, E.ROOM = V.Mind(T.birth(), ((*first[:4], int(plan.get("first_search", first[4])), *first[5:]),)), int(plan.get("room", E.ROOM))
    (out / "birth.json").write_text(json.dumps({"arm": "birth", "plan": plan, "machine": machine(), "laws": laws, "exam": exam(mind, laws, int(plan["birth"]))}))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("what", choices=("lives", "birth"))
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    plan = json.loads(a.plan.read_text())
    lives(plan, a.seed, a.out) if a.what == "lives" else birth(plan, a.out)


if __name__ == "__main__":
    main()
