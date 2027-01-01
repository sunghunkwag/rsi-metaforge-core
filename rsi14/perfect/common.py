"""What the tests of perfect parts share: the open world of RSI-14, a chain that lives in it, and exams on open quantities only.

The world of life here is that of RSI-13 (5,173 quantities of curated models) and the levels at which their substances settle (rsi14/data/levels.py), by the same division of the models into life and screen. Nothing sealed is read.
"""
from __future__ import annotations

import functools
import gzip
import os
import pickle
import sys
import time
from pathlib import Path

os.environ.setdefault("RSI14_PERFECT", "1")                      # the core with the oracles

import ctypes

import numpy as np

from rsi14 import chain as C, engine as N, learn as L, world as W
from rsi14.data import levels

HERE = Path(__file__).resolve().parent
DEPTHS = range(1, 10)


@functools.lru_cache(None)
def world() -> dict:
    """Quantities and levels in one list (``rows``), and who belongs where: {"life" | "screen": {0: quantities, 1: levels of depth one, 2: ..}}."""
    base = W.rows("curated")
    part = {W.model_of("curated", int(k)): w for w in ("life", "screen") for k in W.curated()[w]}
    at = {w: {d: [] for d in range(len(DEPTHS) + 1)} for w in ("life", "screen")}
    for w in at:
        at[w][0] = [int(k) for k in W.curated()[w]]
    rows = list(base)
    for q in levels.load("levels.json.xz"):
        w = part.get(q["models"][0]) or ("screen" if W.W._lot("levels", q["models"][0]) % 4 == 0 else "life")     # a model that has levels and no quantity of its own among the curated ones: by lot
        at[w][q["depth"]].append(len(rows))
        rows.append({**q, "name": "level"})
    return {"rows": rows, **{w: {d: np.array(v, int) for d, v in x.items()} for w, x in at.items()}}


def enter() -> dict:
    """From now on the pool "curated" is the whole of it."""
    w, old = world(), W.rows
    W.rows = lambda name: w["rows"] if name == "curated" else old(name)
    return w


@functools.lru_cache(None)
def panels(direct: int = 800, deep: int = 800) -> dict:
    """The open exam: quantities, and levels of every depth, drawn once for all."""
    s, rng = world()["screen"], np.random.default_rng(1401)
    levels_ = np.concatenate([s[d] for d in DEPTHS])
    return {"direct": np.sort(rng.permutation(s[0])[:direct]), "levels": np.sort(rng.permutation(levels_)[:deep])}


def oracle(most: int = 0, after: float = 0, price: float = 0, way: int = 0) -> None:
    N.lib().perfect_set(ctypes.c_int(most), ctypes.c_double(after), ctypes.c_double(price), ctypes.c_int(way))


def census() -> np.ndarray:
    z = np.zeros(4 * N.NCLASS + 8)
    N.lib().perfect_census(z.ctypes.data_as(ctypes.c_void_p))
    return z


def found(e: np.ndarray) -> float:
    return 100 * float(np.mean(e[:, 0] == 1))


def keep(name: str, what) -> None:
    folder = Path(os.environ.get("RSI14_KEEP", HERE / "_kept"))
    folder.mkdir(parents=True, exist_ok=True)
    with gzip.open(folder / (name + ".pkl.gz"), "wb", compresslevel=1) as f:
        pickle.dump(what, f, protocol=5)


def kept(name: str):
    with gzip.open(Path(os.environ.get("RSI14_KEEP", HERE / "_kept")) / (name + ".pkl.gz"), "rb") as f:
        return pickle.load(f)
