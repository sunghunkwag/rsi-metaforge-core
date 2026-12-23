"""The world: whole quantities of published models of living cells (rsi12/data/), and who may ask about which.

  life     quantities of curated models: what the system gathers its experience on
  screen   quantities of other curated models: on which the system itself chooses between the minds that it made
  sealed   quantities of models that are not curated, none of which is also in a curated model: the panels of the gates. Nobody had read them when the plan was committed. They
           come in ten parts, by model; every gate takes parts of its own
The parts are read only in a registered run (RSI12_REGISTERED=1).
"""
from __future__ import annotations

import functools
import hashlib
import os

import numpy as np

from rsi12.data import build
from rsi12.engine import Law

PARTS = 10


def _lot(*what) -> int:
    return int(hashlib.sha256(":".join(map(str, ("rsi12", *what))).encode()).hexdigest()[:12], 16)


@functools.lru_cache(None)
def rows(name: str) -> list:
    return build.load(name + ".json.xz")


@functools.lru_cache(None)
def law(pool: str, k: int) -> Law:
    q = rows(pool)[k]
    return Law(q["text"], q["d"])


@functools.lru_cache(None)
def _models(name: str) -> list:
    """The numbers of the quantities of every model, models in the order of a lot. A quantity that several models have is counted with the first of them (there is no quantity twice)."""
    out = {}
    for k, q in enumerate(rows(name)):
        out.setdefault(q["models"][0], []).append(k)
    return [out[m] for m in sorted(out, key=lambda m: _lot("model", m))]


@functools.lru_cache(None)
def curated() -> dict:
    """life and screen: three quarters and one quarter, by model."""
    life, screen = [], []
    for f in _models("curated"):
        (screen if 3 * len(screen) < len(life) else life).extend(f)
    return {"life": np.array(sorted(life)), "screen": np.array(sorted(screen))}


@functools.lru_cache(None)
def sealed(part: int) -> np.ndarray:
    if os.environ.get("RSI12_REGISTERED") != "1":
        raise PermissionError("the sealed parts are for a registered run")
    return _parts()[part]


@functools.lru_cache(None)
def _parts() -> list:
    """Ten parts of about the same size, by model, the largest models first."""
    out = [[] for _ in range(PARTS)]
    for f in sorted(_models("uncurated"), key=len, reverse=True):
        min(out, key=len).extend(f)
    return [np.array(sorted(p)) for p in out]


def model_of(pool: str, k: int) -> str:
    return rows(pool)[k]["models"][0]
