"""Where has an improver room to improve itself? On the open world: at every level of a chain, tries with one setting moved up or down. See results/development/README.md.

  python -m rsi12.sense --seed 1 --plan rsi12/runs/sense.json --case 0 --out DIR
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from rsi12 import chain as C, improver as I, world as W
from rsi12.learn import Archive, learned


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--case", type=int, default=0)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    plan = json.loads(a.plan.read_text())
    a.out.mkdir(parents=True, exist_ok=True)
    pool, rng, A, mind, t0 = W.curated()["screen"], np.random.default_rng([a.seed, 5]), Archive(), I.Improver().mind, time.time()
    names = [(k, d) for k in I.BIRTH for d in (-1, 1)]
    mine = [(k, d) for i, (k, d) in enumerate(names) if i % len(plan["cases"]) == a.case]
    for g, units in enumerate(plan["units"]):
        screen = rng.choice(pool, plan["screen"], replace=False)
        parent = C.area(C.took(C.exam(mind, "curated", screen, plan["purse"])), plan["purse"])
        imp, jobs = {"same": I.Improver(mind)}, [("same", a.seed * 10 ** 6 + g * 10 ** 4 + i, units) for i in range(plan["tries"])]
        for k, d in mine:
            s = dict(I.BIRTH)
            s[k] = I._from(k, I._to(k, s[k]) + d * plan["move"])
            imp[f"{k} {'+' if d > 0 else '-'}"] = I.Improver(mind, s)
            jobs += [(f"{k} {'+' if d > 0 else '-'}", a.seed * 10 ** 6 + g * 10 ** 4 + i, units) for i in range(plan["tries"])]
        tries = C.attempts(imp, A, jobs, screen, plan["purse"], 0.0)
        area = {w: [round(r["area"], 4) for r in tries if r["who"] == w] for w in imp}
        print("SENSE", json.dumps({"level": g, "units": units, "parent": round(parent, 4), "area": area, "wall": round(time.time() - t0)}), flush=True)
        best = max((r for r in tries if r["who"] == "same"), key=lambda r: r["area"])
        A = A.plus(best["found"])
        mind = learned(A)


if __name__ == "__main__":
    main()
