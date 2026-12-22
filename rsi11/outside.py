"""An outside tool on the same sealed laws: Operon (Burlacu, Kronberger and Kommenda 2020, ``pip install pyoperon``), a fast implementation of genetic
programming with constants fitted by least squares, one of the best tools for finding formulas in tables.

    python -m rsi11.outside --plan rsi11/runs/registered.json --out DIR

It gets the 256 rows of the law's table and is judged on the same 128 rows kept back by the same rule (``life.right``). It cannot ask for other rows, which
is a difference that favours the system of this package; it gets some hundred times the computing time instead.
"""
from __future__ import annotations

import argparse
import json
import time
import warnings
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from rsi11 import laws as L, life as V

SETTINGS = dict(allowed_symbols="add,sub,mul,div,exp,log,sin,cos,sqrt,square,tanh,constant,variable", population_size=1000, pool_size=1000, max_evaluations=500_000,
                generations=10_000, max_length=50, optimizer_iterations=3, n_threads=1, random_state=1, max_time=120)


def one(key: str) -> dict:
    from pyoperon.sklearn import SymbolicRegressor
    warnings.filterwarnings("ignore")
    X, y = L._all()[key].table()
    n, c0 = L.OBSERVED, time.process_time()
    try:
        m = SymbolicRegressor(**SETTINGS)
        m.fit(X[:n], y[:n])
        v = np.asarray(m.predict(X[n:]), dtype=float).ravel()
        says = m.get_model_string(m.model_, 6)
    except Exception as e:
        v, says = np.full(len(y) - n, np.nan), f"{type(e).__name__}: {e}"
    t = y[n:]
    miss = float(np.sum((v - t) ** 2) / np.sum((t - t.mean()) ** 2))
    return {"law": key, "right": V.right(v, t), "one_minus_r2": miss if np.isfinite(miss) else None, "cpu": round(time.process_time() - c0, 2), "says": says[:2000]}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    plan = json.loads(a.plan.read_text())
    half = "sealed" if plan["pool"] == "sealed" else "open"
    keys = []
    for c, most in plan["outside"].items():
        names = sorted(x.key for x in L.pool(half, c))
        keys += names if len(names) <= most else [names[i] for i in sorted(np.random.default_rng(11).permutation(len(names))[:most])]
    a.out.mkdir(parents=True, exist_ok=True)
    with Pool() as pool:
        rows = pool.map(one, keys, chunksize=1)
    (a.out / "outside.json").write_text(json.dumps({"settings": SETTINGS, "laws": rows}))
    print("right", sum(r["right"] for r in rows), "of", len(rows), "; CPU a law", np.mean([r["cpu"] for r in rows]).round(1), "s")


if __name__ == "__main__":
    main()
