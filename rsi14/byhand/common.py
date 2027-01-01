"""What the programs of the step by hand share. The chains are those that came to rest in rsi14/perfect/ (grow.py); nothing sealed is read.

The wider world (rsi14/data/vessel.py) is added to the one of rsi14/perfect/common.py: {"life" | "screen": {0: quantities, 1 .. 9: levels of published net rates, "level", "course", "total", "dose": about one process in a vessel}}, by the same division of the models.
"""
from __future__ import annotations

import functools
import json
import lzma
import sys
from pathlib import Path

from rsi14.perfect import common as P                             # first: it asks for the core with the oracles
from rsi14.perfect.common import C, DEPTHS, L, N, W, found, keep, kept, np, oracle
from rsi14.perfect.key import mind_of
from rsi14.data import levels

RESULTS = Path(__file__).resolve().parent / "results"
RESTED = ("lab_1", "lab_2")                                      # with the acts that the lab had added: relations between terms, whose sets the chain makes itself, and relations between questions
USUAL, MANY = 1e5, 1e7                                           # units for one question; a kind is shut if none of it is found with a hundred times the units
ASKS = ("level", "course", "total")
DOSE = ("dose",)                                                 # a second widening: the course after a dose, under an inflow that fades; the chains have not lived on these
ORDER = ["line", "quadratic", "power", "sum", "logs", "root", "odd root", "curve", "area"]      # byhand/vessel_kinds.py; from "root" on the old symbols cannot say it


@functools.lru_cache(None)
def world() -> dict:
    w = P.world()
    part = {W.model_of("curated", int(k)): p for p in ("life", "screen") for k in W.curated()[p]}
    rows, at = list(w["rows"]), {p: {a: [] for a in ASKS + DOSE} for p in ("life", "screen")}
    for q in levels.load("vessel.json.xz") + levels.load("dose.json.xz"):
        p = part.get(q["models"][0]) or ("screen" if W.W._lot("levels", q["models"][0]) % 4 == 0 else "life")
        at[p][q["ask"]].append(len(rows))
        rows.append({**q, "name": q["ask"]})
    return {"rows": rows, "vessel": len(w["rows"]), **{p: {**w[p], **{a: np.array(v, int) for a, v in at[p].items()}} for p in at}}


def enter() -> dict:
    """From now on the pool "curated" is the whole of it."""
    w, old = world(), W.rows
    W.rows = lambda name: w["rows"] if name == "curated" else old(name)
    return w


@functools.lru_cache(None)
def panels(count: int = 600) -> dict:
    """The open exam: quantities, levels of published net rates, and questions about one process in a vessel, drawn once for all."""
    s, rng = world()["screen"], np.random.default_rng(1401)
    return {"direct": np.sort(rng.permutation(s[0])[:count]), "levels": np.sort(rng.permutation(np.concatenate([s[d] for d in DEPTHS]))[:count]), "vessel": np.sort(rng.permutation(np.concatenate([s[a] for a in ASKS]))[:count])}


def load(f):
    """A .json or .json.xz file."""
    return json.loads((lzma.open if str(f).endswith(".xz") else open)(f, "rb").read())


def one_of(pair, order=ORDER) -> str:
    """Of two draws: what both say; if one failed, the other; if they differ, the harder one."""
    good = [v for v in pair if v in order]
    return max(good, key=order.index) if good else "unsorted"


def say(**row) -> None:
    print(json.dumps(row), flush=True)
