"""Development: one long search for a successor, by different improvers, read every few generations.

    python -m rsi7.experiments.dev_long_run --out FILE --improvers name=path.json:gen ... --hand sepcma hill \
        --seed 9201 --generations 240 --every 30 [--batch 32 --sigma0 0.2 --start path.json:gen]

Asks two things of the substrate before a test is designed on it: how far a rule can be taken from
the starting rule when the search is not cut into short steps, and whether improvers differ over
a long search. Train families only; the monitor's development families are watched.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from .. import engine as E
from .. import loop as LP
from .improver_test import rule_at
from .run_loops import HAND, monitors


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--improvers", nargs="*", default=[])
    ap.add_argument("--hand", nargs="*", default=[])
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--generations", type=int, default=240)
    ap.add_argument("--every", type=int, default=30)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--n-meta", type=int, default=32)
    ap.add_argument("--sigma0", type=float, default=0.2)
    ap.add_argument("--start", default=None)
    a = ap.parse_args(argv)
    start = E.theta_init(0)
    if a.start:
        path, gen = a.start.rsplit(":", 1)
        start = rule_at(path, int(gen))
    improvers = {}
    for spec in a.improvers:
        name, rest = spec.split("=", 1)
        path, gen = rest.rsplit(":", 1)
        improvers[name] = E.Rule.learned(rule_at(path, int(gen)))
    for h in a.hand:
        improvers["hand:" + h] = HAND[h]()
    batch = E.draw_tasks(LP.stream(a.seed, 1), E.TRAIN_FAMILIES, a.batch)
    val = E.draw_tasks(LP.stream(a.seed, 2), E.TRAIN_FAMILIES, 300)
    mon = monitors()
    out = {"seed": a.seed, "config": vars(a), "runs": {}}
    for name, imp in improvers.items():
        t0 = time.time()
        cks = []
        E.meta_step(imp, start, batch, a.n_meta, a.generations, a.sigma0, seed=LP.stream(a.seed, 3),
                    checkpoints=cks, every=a.every)
        rows = []
        for g, th in cks:
            c = LP.compare(th, start, val, resamples=500)
            b = LP.compare(th, start, batch, resamples=100)
            m = {k: float(E.scores(E.Rule.learned(th), tk).mean()) for k, tk in mon.items()}
            rows.append({"generation": g, "val_utility": c["utility"], "val_score": c["score"],
                         "batch_utility": b["utility"], "monitor": m, "theta": [float(x) for x in th]})
            print(f"{name:14s} g{g:04d} val {c['utility']:+.4f} (score {c['score']:+.3f}) batch {b['utility']:+.4f} "
                  f"train {m['train']:+.3f} dev {m['dev']:+.3f}", flush=True)
        out["runs"][name] = {"rows": rows, "wall": time.time() - t0}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out))
    print("wrote", a.out, flush=True)


if __name__ == "__main__":
    main()
