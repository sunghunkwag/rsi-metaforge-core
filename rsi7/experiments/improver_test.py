"""The process test: earlier and later rules compared *as improvers*, from identical starting
artifacts at a matched budget.

Every improver (a learned rule read from a loop record, or a hand-written rule) runs one meta-step
from the same artifact, on the same batch of problems, with the same search seed and the same
number of evaluations. The outcome is the successor against the artifact on fresh problems of the
objective's families (negative = the successor is better).

    python -m rsi7.experiments.improver_test --out FILE --artifacts artifacts.json \
        --improvers name=path.json:generation ... --hand sepcma snes hill \
        --objective train|sealed --seeds 1 2 3 4

``name=path.json:generation`` reads the rule a loop held after that generation (0 = its start).
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from .. import engine as E
from .. import loop as LP
from .run_loops import HAND


def rule_at(path: str, generation: int) -> np.ndarray:
    rec = json.loads(Path(path).read_text())
    if generation == 0:
        return np.array(rec["theta0"])
    return np.array(rec["records"][generation - 1]["theta"])


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--artifacts", required=True, help="JSON: {name: [theta...]}")
    ap.add_argument("--improvers", nargs="*", default=[])
    ap.add_argument("--hand", nargs="*", default=[])
    ap.add_argument("--objective", choices=("train", "sealed"), required=True)
    ap.add_argument("--seeds", type=int, nargs="+", required=True)
    ap.add_argument("--sigma0", type=float, default=LP.Config.sigma0)
    ap.add_argument("--n-meta", type=int, default=LP.Config.n_meta)
    ap.add_argument("--t-meta", type=int, default=LP.Config.t_meta)
    ap.add_argument("--batch", type=int, default=LP.Config.batch_per_family)
    ap.add_argument("--val", type=int, default=400)
    ap.add_argument("--elite", type=int, default=0)
    ap.add_argument("--products", default=None, help="also write the rules handed on, as loop-like records (RSI-8's audit)")
    a = ap.parse_args(argv)

    # the sealed objective leaves Weierstrass (23) out: twelve cosines a coordinate make it cost as
    # much as the other seven families together
    families = E.TRAIN_FAMILIES if a.objective == "train" else tuple(f for f in E.SEALED_ANALYTIC if f != 23)
    key = 71 if a.objective == "train" else 73
    scale = None
    if a.objective == "sealed":      # the calibration formula, from hand-written rules only
        scale = E.scale_from_hand_rules(E.draw_tasks(LP.stream(key, 0, 9), families, 400))
        E.FAMILY_SCALE.update(scale)
    artifacts = {k: np.array(v) for k, v in json.loads(Path(a.artifacts).read_text()).items()}
    improvers = {}
    for spec in a.improvers:
        name, rest = spec.split("=", 1)
        path, gen = rest.rsplit(":", 1)
        improvers[name] = E.Rule.learned(rule_at(path, int(gen)))
    for h in a.hand:
        improvers["hand:" + h] = HAND[h]()

    rows, products, t0 = [], {}, time.time()
    for art_name, art in artifacts.items():
        for seed in a.seeds:
            def batch(t, seed=seed):
                return E.draw_tasks(LP.stream(key, seed, 1, t), families, a.batch)
            val = E.draw_tasks(LP.stream(key, seed, 2), families, a.val)
            for imp_name, imp in improvers.items():
                c0 = time.process_time()
                select = E.draw_tasks(LP.stream(key, seed, 4), families, 16) if a.elite else None
                cand, trace = E.meta_step(imp, art, batch, a.n_meta, a.t_meta, a.sigma0, seed=LP.stream(key, seed, 3),
                                          elite=a.elite, select=select)
                cpu = time.process_time() - c0
                c = LP.compare(cand, art, val)
                products[f"{art_name}.{seed}.{imp_name}"] = {"theta0": art.tolist(), "records": [{"theta": cand.tolist()}]}
                rows.append({"artifact": art_name, "seed": seed, "improver": imp_name, "utility": c["utility"],
                             "p": c["p"], "score": c["score"], "cpu": cpu, "search_best": trace[-1][0],
                             "per_family": {k: v["utility"] for k, v in c["per_family"].items()}})
                print(f"{a.objective:6s} {art_name:8s} seed {seed} {imp_name:16s} utility {c['utility']:+.4f} "
                      f"score {c['score']:+.3f} cpu {cpu:.1f}", flush=True)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps({"objective": a.objective, "families": list(families), "scale": scale,
                                       "config": {"sigma0": a.sigma0, "n_meta": a.n_meta, "t_meta": a.t_meta,
                                                  "batch": a.batch, "val": a.val, "elite": a.elite},
                                       "rows": rows, "wall": time.time() - t0}))
    if a.products:
        Path(a.products).mkdir(parents=True, exist_ok=True)
        for name, rec in products.items():
            (Path(a.products) / (name.replace(":", "-") + ".json")).write_text(json.dumps(rec))
    print("wrote", a.out, flush=True)


if __name__ == "__main__":
    main()
