"""What ``README.md`` tells beside the readings of the plan; none of it decides anything. ``python -m rsi11.beside DIR NEWBORN`` (DIR: what the jobs of a run left
behind; NEWBORN: what the additional exam of the newborn mind left, plan ``runs/newborn.json``).

What the newborn mind finds when it can spend 100,000,000 units; the shares by the number of variables in a law; the laws of physics and dynamics that no life found; how often a mind said that it knew a law and did not;
what the lives made; and how they join the parts of a law, seen on open rate laws.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

from rsi11 import engine as E, laws as L, life as V, passive, read

SIZES = ((2, 3), (4, 5), (6, 7), (8, 10))
FULL = 1e6


def units_of(exam: dict, fields) -> dict:
    return {k: float("inf") if u is None else u for f in fields for k, u in zip(exam["laws"][f], exam["exam"][f]["units"])}


def newborn(run: read.Run, exam: dict) -> dict:
    rates, others = units_of(exam, read.RATES), units_of(exam, read.OTHERS)
    grown = [read.share(run.units(s, "self", read.RATES), 1e5) for s in run.seeds]
    return {"units a law": exam["plan"]["birth"], "cpu a law": round(sum(exam["exam"][f]["cpu"] for f in read.RATES) / len(rates), 2),
            "rate laws": {f"{p:.0e}": round(read.share(rates, p), 2) for p in (1e6, 1e7, 1e8)}, "physics and dynamics": {f"{p:.0e}": round(read.share(others, p), 2) for p in (1e6, 1e7, 1e8)},
            "rate laws that the grown minds find with 100,000": [round(g, 1) for g in grown], "lives that find more": sum(g > read.share(rates, 1e8) for g in grown)}


def by_size(run: read.Run, exam: dict) -> dict:
    born, more, laws, out = run.born(read.RATES), units_of(exam, read.RATES), L._all(), {}
    for lo, hi in SIZES:
        keys = [k for k in born if lo <= laws[k].d <= hi]
        part = lambda u, p: 100 * float(np.mean([u[k] <= p for k in keys]))
        out[f"{lo} to {hi} variables"] = {"laws": len(keys), "birth": round(part(born, FULL), 1), "birth, 100 times the units": round(part(more, 100 * FULL), 1),
                                          **{a: round(float(np.mean([part(run.units(s, a, read.RATES), FULL) for s in run.seeds])), 1) for a in run.arms}}
    return out


def never(run: read.Run) -> dict:
    lives = [run.units(s, "self", read.OTHERS) for s in run.seeds]
    n = {k: sum(u[k] <= FULL for u in lives) for k in lives[0]}
    return {"in all lives": sum(v == len(lives) for v in n.values()), "in some": sum(0 < v < len(lives) for v in n.values()), "in none": {k: L._all()[k].text for k, v in n.items() if v == 0}}


def claims(run: read.Run) -> dict:
    exams = [run.lives[(s, "self")]["days"][-1]["exam"] for s in run.seeds]
    fields = read.RATES + read.OTHERS
    rows = [float(np.median([a for a, u in zip(e["physics"]["asked"], e["physics"]["units"]) if u is not None])) for e in exams]
    return {"right": sum(u is not None and u <= FULL for e in exams for f in fields for u in e[f]["units"]), "wrong": sum(e[f]["wrong"] for e in exams for f in fields),
            "rows asked for a law of physics": float(np.median(rows))}


def words(tree) -> set:
    return {tree[1]} if tree[0] == "w" else set().union(set(), *(words(k) for k in tree[1:] if isinstance(k, tuple)))


def line_through(tree) -> bool:
    """Is a difference of two parts in it: one known value taken from another?"""
    return isinstance(tree, tuple) and ((tree[0] == E.SUB and all(k[0] == "w" for k in tree[1:]) and tree[1] != tree[2]) or any(line_through(k) for k in tree[1:]))


def made(run: read.Run, n: int = 300) -> dict:
    """Of every life: its way, its operations; and of the sentences with which it answers for ``n`` open rate laws: how many name parts, how many join two."""
    tup = lambda x: tuple(tup(k) if isinstance(k, list) else k for k in x)
    keys, out, all_ = [x.key for x in L.pool("open", "biology")][:n], {}, Counter()
    for s in run.seeds:
        m = run.lives[(s, "self")]["days"][-1]["mind"]
        said = [t for r in V.inquire(V.Mind(passive.load(m), tup(m["way"])), keys, 300_000, 2) if r[1] is not None for t, _, _ in r[4]]
        joined = [t for t in said if len(words(t)) > 1]
        lines = Counter(re.sub(r"(?<=[xw])\d+", "", re.sub(r"(?<![\w.])\d+(\.\d+)?(?![\w.])", "#", E.write(t))) for t in joined if line_through(t))
        all_.update(m["operations"])
        out[f"seed {s}"] = {"way": m["way"], "operations": m["operations"], "sentences": len(said), "with parts": sum(bool(words(t)) for t in said), "with two parts or more": len(joined),
                            "with one part taken from another": sum(lines.values()), "most often": lines.most_common(1)}
    return {"lives": out, "operations in how many lives": all_.most_common()}


if __name__ == "__main__":
    r, n = read.Run(Path(sys.argv[1])), read.text(read.files(Path(sys.argv[2]), "birth")[0])
    print(json.dumps({"the newborn mind": newborn(r, n), "rate laws by size": by_size(r, n), "physics and dynamics found": never(r), "claims": claims(r), "made": made(r)}, indent=1))
