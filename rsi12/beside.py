"""Other systems on the same quantities, for scale; no gate rests on it.

* the minds that RSI-11 ended with (``self``, last day of the registered lives), which ask and spend units as this system does. They were made for laws of at most ten
  variables, so they get quantities of at most ten;
* Operon (Burlacu, Kronberger and Kommenda 2020, ``pip install pyoperon``), a fast genetic programming tool, on tables of 256 rows. It cannot ask, and gets some hundred times the computing time instead.
"""
from __future__ import annotations

import gzip
import json
import time
import warnings
from pathlib import Path

import numpy as np

from rsi12 import chain as C, world as W

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = dict(allowed_symbols="add,sub,mul,div,exp,log,sqrt,square,tanh,constant,variable", population_size=1000, pool_size=1000, max_evaluations=500_000, generations=10_000,
                max_length=60, optimizer_iterations=3, n_threads=1, random_state=1, max_time=120)


def infix(text: str) -> str:
    """A formula of the data files as Python reads it, variables x0, x1, .."""
    st = []
    for w in text.split():
        if w[0] == "#":
            st.append(f"({float(w[1:])!r})")
        elif w in "+-*/":
            b, a = st.pop(), st.pop()
            st.append(f"({a}{w}{b})")
        elif w == "^":
            b, a = st.pop(), st.pop()
            st.append(f"({a}**{b})")
        elif w[0].isdigit():
            st.append("x" + w)
        else:
            a = st.pop()
            st.append(f"(-{a})" if w == "neg" else f"{'log' if w == 'ln' else w}({a})")
    return st[0]


def choose(plan: dict, most: int, least: int = 2, largest: int = 300, seed: int = 11) -> list:
    """(pool, quantity) for an even sample of the panels."""
    from rsi12.run import panel
    parts = range(W.PARTS) if plan["pool"] == "sealed" else [0]
    every = [(panel(plan, p)[0], int(k)) for p in parts for k in panel(plan, p)[1]]
    fit = [(q, k) for q, k in every if least <= W.rows(q)[k]["d"] <= largest]
    return [fit[i] for i in sorted(np.random.default_rng(seed).permutation(len(fit))[:most])]


def _enter(q: str, k: int) -> str:
    """The quantity as RSI-11 holds a law."""
    from rsi11 import laws as L
    d, key = W.rows(q)[k]["d"], f"rsi12/{q}{k}"
    if key not in L._all():
        L._all()[key] = L.Law({"collection": "rsi12", "name": f"{q}{k}", "half": "open", "lines": ["y = " + infix(W.rows(q)[k]["text"])], "ranges": {f"x{j}": [0.5, 3.0] for j in range(d)}})
    return key


def _former(seed: int, items: list, units: int) -> dict:
    from rsi11 import laws as L, life as V, passive
    with gzip.open(ROOT / "rsi11" / "results" / "registered" / f"seed_{seed}" / "self.json.gz", "rt") as f:
        day = json.load(f)["days"][-1]
    tup = lambda x: tuple(tup(k) if isinstance(k, list) else k for k in x)
    mind = V.Mind(passive.load(day["mind"]), tup(day["mind"]["way"]))
    keys = {i: _enter(*i) for i in items}
    keys = {i: k for i, k in keys.items() if L._all()[k].table() is not None}
    t0, r = time.time(), {}
    for i, e in zip(keys, V.examine(mind, list(keys.values()), units, 77)):
        r[i] = None if e["units"] == float("inf") else int(e["units"])
    return {"exam": [(q, k, r.get((q, k))) for q, k in items], "seconds": round(time.time() - t0, 1)}


def _operon(job):
    from pyoperon.sklearn import SymbolicRegressor
    from rsi11 import life as V
    warnings.filterwarnings("ignore")
    q, k = job
    r, c0 = W.rows(q)[k], time.process_time()
    X = np.random.default_rng([19, k]).uniform(0.5, 3.0, (384, r["d"]))
    names = {f"x{j}": X[:, j] for j in range(r["d"])}
    with np.errstate(all="ignore"):
        y = np.broadcast_to(np.asarray(eval(infix(r["text"]), {"__builtins__": {}, "exp": np.exp, "log": np.log, "sqrt": np.sqrt, "sin": np.sin, "cos": np.cos, "tan": np.tan, "tanh": np.tanh, "abs": np.abs}, names), float), 384).copy()
    try:
        m = SymbolicRegressor(**SETTINGS)
        m.fit(X[:256], y[:256])
        v = np.asarray(m.predict(X[256:]), float).ravel()
    except Exception:
        v = np.full(128, np.nan)
    miss = float(np.sum((v - y[256:]) ** 2) / np.sum((y[256:] - y[256:].mean()) ** 2))
    return {"pool": q, "quantity": k, "variables": r["d"], "right": bool(V.right(v, y[256:])), "one_minus_r2": miss if np.isfinite(miss) else None, "cpu": round(time.process_time() - c0, 2)}


def main(plan: dict, out: Path) -> None:
    from rsi12.run import write
    b = plan["beside"]
    few, rows = choose(plan, b["former"], 2, 10), {}
    for i in few:                                                # before RSI-11 opens its processes
        _enter(*i)
    for s in b["seeds"]:
        rows[str(s)] = _former(s, few, b["units"])
    write(out / "former.json.gz", rows)
    print("RSI-11", {s: round(100 * float(np.mean([u is not None and u <= plan["purse"] for _, _, u in v["exam"]])), 1) for s, v in rows.items()}, "of", len(few), flush=True)
    if b.get("operon"):
        res = C.pmap(_operon, choose(plan, b["operon"], 2, 300, 13))
        write(out / "operon.json.gz", {"settings": SETTINGS, "quantities": res})
        print("Operon", sum(r["right"] for r in res), "of", len(res), "; seconds a quantity", round(float(np.mean([r["cpu"] for r in res])), 1))
