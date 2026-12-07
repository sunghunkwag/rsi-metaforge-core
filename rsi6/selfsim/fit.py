"""Fit the self-model on the records of the two single-field scans (``S0``).

    python -m rsi6.selfsim.fit --out rsi6/selfsim/s0.json

The scans are the artifacts of ``results/dev_landscape_20261122`` (``landscape.tar.gz``: every
single-field change of ``d0``; ``landscape_g1.tar.gz``: every single-field change of ``d1``), read
from the archives as they are committed. Only the seven categories in the assignment form are used;
changes of ``predict.*`` (no effect on an assignment run), of ``transfer.*`` (no memory is handed on
in a scan) and the extra version ``adopted:c1`` are left out. A row is one change on one category:
the mean over the scan's seeds of the acquired score of the change minus that of the base on the
same seed, with the number of seeds as its weight.

The sizes of the categories' training problems are read from ``shapes_pool.json`` (written by
``--shapes`` from the published data, which the hosted runners cannot all fetch), so the fit can be
repeated from the repository alone.
"""
from __future__ import annotations

import argparse
import json
import os
import tarfile

import numpy as np

from rsi6.learner import plug
from rsi6.selfsim import model

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ARTIFACTS = os.path.join(ROOT, "rsi6", "results", "dev_landscape_20261122", "artifacts")
SCANS = {"d0": "landscape.tar.gz", "d1": "landscape_g1.tar.gz"}
ASSIGN = ("binpacking", "jobshop", "knapsack", "partitioning", "pmedian", "quadassign", "setcover")
SHAPES = os.path.join(HERE, "shapes_pool.json")
PENALTY_MECHANISM, PENALTY_SETTING = 10.0, 100.0
CPU_PENALTY_MECHANISM, CPU_PENALTY_SETTING = 10.0, 100.0


def scan_rows(path: str) -> list:
    """The rows of every ``landscape_<category>_<seed>.json`` in one archive."""
    out = []
    with tarfile.open(path) as archive:
        for member in archive.getmembers():
            name = os.path.basename(member.name)
            if member.isfile() and name.startswith("landscape_") and name.endswith(".json"):
                data = json.load(archive.extractfile(member))
                for row in data["rows"]:
                    out.append(dict(row, category=data["category"]))
    return out


def changes(rows: list, base: dict) -> list:
    """One entry per (category, field, value): the version, the mean paired change of the acquired score,
    the log of the median ratio of CPU-seconds to the base's on the same seed, and the number of seeds."""
    from rsi6.experiments import alternating
    versions = {(f, json.dumps(v)): ver for f, v, ver in alternating.neighbours(base)}
    by_base = {(r["category"], r["seed"]): r for r in rows if r["field"] == ""}
    cells = {}
    for r in rows:
        f = r["field"]
        if f == "" or f.startswith("predict.") or f.startswith("transfer.") or f.startswith("adopted") \
                or r["category"] not in ASSIGN or (r["category"], r["seed"]) not in by_base:
            continue
        b = by_base[(r["category"], r["seed"])]
        key = (r["category"], f, json.dumps(r["value"]))
        cells.setdefault(key, []).append((r["acquired"] - b["acquired"], r["cpu"] / max(b["cpu"], 1e-9)))
    return [{"category": c, "field": f, "value": v, "version": versions[(f, v)],
             "change": float(np.mean([x for x, _ in d])), "cpu": float(np.log(np.median([y for _, y in d]))), "n": len(d)}
            for (c, f, v), d in sorted(cells.items())]


def table(shapes: dict) -> list:
    """Rows of both scans with their features."""
    out = []
    for key, archive in SCANS.items():
        base = plug.incumbent(key)
        sims = {c: {} for c in ASSIGN}
        for cell in changes(scan_rows(os.path.join(ARTIFACTS, archive)), base):
            out.append(dict(cell, scan=key,
                            features=model.features(base, cell["version"], shapes[cell["category"]], sims[cell["category"]]),
                            cpu_features=model.cpu_features(base, cell["version"], shapes[cell["category"]],
                                                            sims[cell["category"]])))
    return out


def fit(rows: list, meta: dict | None = None, weight_of=None) -> model.SelfModel:
    """Both parts of the self-model on these rows (``weight_of(row)``: the weight of a row; its count of
    seeds by default)."""
    weight_of = weight_of or (lambda r: r["n"])
    effect = model.Model(penalty_mechanism=PENALTY_MECHANISM, penalty_setting=PENALTY_SETTING).fit(
        [r["features"] for r in rows], [r["change"] for r in rows], [weight_of(r) for r in rows])
    cpu = model.Model(penalty_mechanism=CPU_PENALTY_MECHANISM, penalty_setting=CPU_PENALTY_SETTING,
                      mechanism=model.CPU_MECHANISM).fit(
        [r["cpu_features"] for r in rows], [r["cpu"] for r in rows], [weight_of(r) for r in rows])
    return model.SelfModel(effect, cpu, meta)


def write_shapes(path: str) -> dict:
    """The training-problem shapes of the seven categories, from the published data."""
    from rsi6 import environments
    from rsi6.kernel.environment import split
    from rsi6.kernel.problem import Meter
    from rsi6.selfsim import simulate
    out = {}
    for c in ASSIGN:
        env = environments.load(c)
        train_ids, _ = split(env, 16, 24)
        out[c] = [list(simulate.shape_of(env.problem(i, Meter(0.0), 0, True)[0])) for i in train_ids]
    with open(path, "w") as handle:
        json.dump(out, handle, indent=0)
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", required=True)
    parser.add_argument("--shapes", action="store_true", help="write shapes_pool.json from the published data first")
    args = parser.parse_args(argv)
    shapes = write_shapes(SHAPES) if args.shapes else json.load(open(SHAPES))
    rows = table(shapes)
    m = fit(rows, meta={"what": "S0: the self-model fitted on both single-field scans", "rows": len(rows),
                        "scans": SCANS, "categories": list(ASSIGN)})
    data = m.to_json()
    with open(args.out, "w") as handle:
        json.dump(data, handle, indent=1)
    print(f"{len(rows)} rows, {len(m.effect.names)} + {len(m.cpu.names)} features, written to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
