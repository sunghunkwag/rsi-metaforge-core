"""Rehearsals on the open world: levels of a chain with the next improver and the one before it side by side. Nothing here is a result; see results/development/README.md.

  python -m rsi12.lab --seed 1 --plan rsi12/runs/lab.json --case 0 --out DIR
"""
from __future__ import annotations

import argparse
import json
import pickle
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
    purse, N, seed = th["purse"], th["tries"], a.seed
    pool = W.curated()["screen"]
    exam = np.random.default_rng(12).choice(pool, 800, replace=False)
    rest, rng = np.setdiff1d(pool, exam), np.random.default_rng([seed, 5])
    birth = {**I.BIRTH, **th.get("settings", {})}
    A, line, t0, log, last = Archive(), [I.Improver(settings=birth)], time.time(), [], None
    for g, units in enumerate(th["units"]):
        me, before = line[-1], line[-2] if g else line[-1]
        full = {str(int(q)): C.exam(me.mind, "curated", exam, q) for q in th["exam"]}
        now = full[str(int(purse))][:, 0] == 1
        row = {"level": g, "units": units, "archive": int(A.units), "exam": {q: [round(100 * float((e[:, 0] == 1).mean()), 2), round(C.area(C.took(e), float(q)), 4), round(float(e[:, 4].sum() / 1e9), 2)] for q, e in full.items()},
               "wrong": int((full[str(int(purse))][:, 0] == -1).sum())}
        if last is not None:
            m = S.mcnemar(now, last)
            row["R1"] = [round(m["points"], 2), m["only first"], m["only second"], float("%.2g" % m["p"])]
        last = now
        screen = rng.choice(rest, th["screen"], replace=False)
        parent = C.exam(me.mind, "curated", screen, purse)
        pf, pa = parent[:, 0] == 1, C.area(C.took(parent), purse)
        who = ["new", "old"] if g else ["new"]
        tries = C.attempts({"new": me, "old": before}, A, [(w, seed * 10 ** 6 + g * 10_000 + i + (5000 if w == "old" else 0), units) for i in range(N) for w in who], screen, purse, th["step"])
        for w in who:
            R = [r for r in tries if r["who"] == w]
            M = [S.mcnemar(r["exam"][:, 0] == 1, pf) for r in R]
            row[w] = {"area": [round(r["area"], 4) for r in R], "points": [round(m["points"], 2) for m in M], "strict": sum(m["p"] < 0.05 and m["points"] >= 1 for m in M), "more": sum(m["points"] > 0 for m in M),
                      "higher": sum(r["area"] > pa for r in R), "answered": int(np.mean([r["answered"] for r in R])), "cpu": np.mean([r["cpu"] for r in R], 0).round(1).tolist()}
        row["parent"] = [round(100 * float(pf.mean()), 2), round(pa, 4)]
        if g:
            n, o = row["new"], row["old"]
            row["R2"] = {**{k: [n[k], o[k], float("%.2g" % S.fisher(n[k], N, o[k], N))] for k in ("strict", "more", "higher")}, "rank": [round(x, 4) for x in S.rank(n["area"], o["area"]).values()]}
        best, settings = I.keep([r for r in tries if r["who"] == "new"])
        A = A.plus(best["found"])
        line.append(I.Improver(learned(A, **I.use(best["settings"])[1]), settings))
        row["settings"], row["wall"] = {k: float("%.3g" % v) for k, v in settings.items()}, round(time.time() - t0)
        log.append(row)
        print(json.dumps(row), flush=True)
        (a.out / f"lab_{a.case}_{seed}.json").write_text(json.dumps({"plan": th, "seed": seed, "levels": log}))
    full = C.exam(line[-1].mind, "curated", exam, purse)
    m = S.mcnemar(full[:, 0] == 1, last)
    log.append({"level": len(log), "exam": {str(int(purse)): [round(100 * float((full[:, 0] == 1).mean()), 2), round(C.area(C.took(full), purse), 4)]}, "R1": [round(m["points"], 2), m["only first"], m["only second"], float("%.2g" % m["p"])]})
    print(json.dumps(log[-1]))
    (a.out / f"lab_{a.case}_{seed}.json").write_text(json.dumps({"plan": th, "seed": seed, "levels": log}))
    pickle.dump((line, A), open(a.out / f"minds_{a.case}_{seed}.pkl", "wb"))


if __name__ == "__main__":
    main()
