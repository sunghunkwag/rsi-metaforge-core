"""How much should one try spend, so that two improvers can be told apart? On the open world: at every level of a chain, tries of the new improver and of the one before it with a part of the
level's units. See results/development/README.md.

  python -m rsi12.chunks --seed 1 --plan rsi12/runs/chunks.json --case 0 --out DIR
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from rsi12 import chain as C, improver as I, stats as S, world as W
from rsi12.learn import Archive, learned


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--case", type=int, default=0)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    plan = json.loads(a.plan.read_text())
    th = {**plan["common"], **plan["cases"][a.case]}
    a.out.mkdir(parents=True, exist_ok=True)
    print(json.dumps(th), flush=True)
    seed, N, purse, birth = a.seed, th["tries"], th["purse"], {**I.BIRTH, **th.get("settings", {})}
    pool, rng, A, line, t0 = W.curated()["screen"], np.random.default_rng([seed, 5]), Archive(), [I.Improver(settings=birth)], time.time()
    for g, units in enumerate(th["units"]):
        me, before = line[-1], line[-2] if g else line[-1]
        screen = rng.choice(pool, th["screen"], replace=False)
        parent = C.exam(me.mind, "curated", screen, purse)
        pf, pa = parent[:, 0] == 1, C.area(C.took(parent), purse)
        out = {"level": g, "units": units, "parent": [round(100 * float(pf.mean()), 1), round(pa, 4)], "chunks": {}}
        for j, f in enumerate(th["chunks"] if g else []):
            tries = C.attempts({"new": me, "old": before}, A, [(w, seed * 10 ** 7 + g * 10 ** 5 + 10 ** 4 * (j + 1) + i + (5000 if w == "old" else 0), units * f) for i in range(N) for w in ("new", "old")], screen, purse, th["step"])
            r = {}
            for w in ("new", "old"):
                R = [t for t in tries if t["who"] == w]
                M = [S.mcnemar(t["exam"][:, 0] == 1, pf) for t in R]
                r[w] = {"mean": round(float(np.mean([t["area"] for t in R])), 4), "sd": round(float(np.std([t["area"] for t in R])), 4), "higher": sum(t["area"] > pa for t in R), "more": sum(m["points"] > 0 for m in M),
                        "strict": sum(m["p"] < 0.05 and m["points"] >= 1 for m in M), "area": [round(t["area"], 4) for t in R]}
            r["rank"] = round(S.rank(r["new"]["area"], r["old"]["area"])["chance"], 3)
            out["chunks"][str(f)] = r
        main_ = C.attempts({"new": me}, A, [("new", seed * 10 ** 7 + g * 10 ** 5 + i, units) for i in range(16)], screen, purse, th["step"])
        out["wall"] = round(time.time() - t0)
        print("CHUNK", json.dumps(out), flush=True)
        best, settings = I.keep(main_)
        A = A.plus(best["found"])
        line.append(I.Improver(learned(A, **I.use(best["settings"])[1]), settings))


if __name__ == "__main__":
    main()
