"""The registered claims once more, without the reader and without the package's own arithmetic: ``RSI11_REGISTERED=1 python -m rsi11.recheck DIR``.

1. A1, A2 and B1 are counted again from the raw files.
2. The minds of the last day of ``self`` are read back from what the run recorded of them and examined again: do they find the same laws with the same number of units?
3. What they say is taken as plain text, evaluated at 400 new random points in the published ranges, and compared with the published text.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

from rsi11 import engine as E, laws as L, life as V, passive, read

FIELDS = read.RATES + read.OTHERS


def count(run: read.Run) -> dict:
    exam = lambda s, arm: run.lives[(s, arm)]["days"][-1]["exam"]
    found = lambda e, fields: [u is not None and u <= 1e6 for f in fields for u in e[f]["units"]]
    out = {}
    for name, fields, other in (("A1", read.RATES, None), ("A2", read.OTHERS, None), ("B1", read.RATES, "once")):
        a = [100 * float(np.mean(found(exam(s, "self"), fields))) for s in run.seeds]
        b = [100 * float(np.mean(found(exam(s, other) if other else run.birth["exam"], fields))) for s in run.seeds]
        out[name] = {"first": round(float(np.mean(a)), 2), "second": round(float(np.mean(b)), 2), "lives ahead": sum(x > y for x, y in zip(a, b))}
    return out


def as_text(key: str, said: str, rng) -> bool:
    """Does the text of what was said give the values of the published text at new points?"""
    law = L._all()[key]
    order = np.random.default_rng(int.from_bytes(hashlib.sha256(f"{key}/0".encode()).digest()[:8], "little")).permutation(law.d)      # as in laws.py: the system's order of the variables
    X = rng.uniform(law.ranges[:, 0], law.ranges[:, 1], (400, law.d))
    with np.errstate(all="ignore"):
        y = law(X)
        v = np.broadcast_to(eval(said.replace("^", "**"), {"__builtins__": {}, **L.NAMES}, {f"x{i + 1}": X[:, j] for i, j in enumerate(order)}), y.shape)
        ok = np.isfinite(y); size = np.abs(y[ok])
        off = np.abs(v[ok] - y[ok]) / np.maximum(size, np.median(size) or size.mean())      # one law is 0 at more than half of the points
    off = np.where(np.isfinite(off), off, np.inf)                # numbers are printed with six digits, so the last ones may be missing
    return bool(np.median(off) < 2e-5 and np.quantile(off, 0.98) < 2e-3)


def main():
    run, rng = read.Run(Path(sys.argv[1])), np.random.default_rng(12345)
    out, tup = {"counted again": count(run), "examined again": {}}, lambda x: tuple(tup(k) if isinstance(k, list) else k for k in x)
    print(json.dumps(out["counted again"]), flush=True)
    for s in run.seeds:
        day, laws = run.lives[(s, "self")]["days"][-1], run.laws[f"seed_{s}"]
        mind, row = V.Mind(passive.load(day["mind"]), tup(day["mind"]["way"])), {"laws found": 0, "the same units": 0, "of": 0, "text confirmed": 0, "not confirmed": []}
        for f in FIELDS:
            for a, u in zip(V.examine(mind, laws[f], 1_000_000, 77), day["exam"][f]["units"]):
                row["of"] += 1
                row["the same units"] += (None if a["units"] == float("inf") else int(a["units"])) == u
                if a["says"]:
                    row["laws found"] += 1
                    good = as_text(a["law"], a["says"], rng)
                    row["text confirmed"] += good
                    if not good:
                        row["not confirmed"].append([a["law"], L._all()[a["law"]].text, a["says"]])
        out["examined again"][f"seed {s}"] = row
        print(f"seed {s}", {k: v if k != "not confirmed" else len(v) for k, v in row.items()}, flush=True)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
