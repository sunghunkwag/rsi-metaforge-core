"""The world of RSI-12 (rsi12/data/SOURCES.md): whole quantities of published models of living cells, and who may ask about which.

  life     quantities of curated models: what the system gathers its experience on; or a share of them, whole models: a smaller world
  screen   quantities of other curated models: on which the system itself chooses between the minds that it made
  sealed   quantities of models that are not curated, none of which is the same function as a curated one: the panels of the gates, in nine parts by model. They are read only in a registered run
           (RSI14_REGISTERED=1). The registered run of RSI-12 was the first to read them; what it reported about them are shares of all of them
  physics  the equations of physics and dynamics that RSI-11 used, each in its published ranges: another field, which no mind here meets while it learns
"""
from __future__ import annotations

import functools
import os

import numpy as np

from rsi12 import world as W
from rsi14.engine import Law

PARTS = W.PARTS
rows, model_of = W.rows, W.model_of


@functools.lru_cache(None)
def law(pool: str, k: int) -> Law:
    q = rows(pool)[k]
    return Law(q["text"], q["d"], q.get("low", 0.5), q.get("high", 3.0), q.get("solve", (-1, 0)))


@functools.lru_cache(None)
def curated() -> dict:
    """life and screen: three quarters and one quarter, by model, as in RSI-12."""
    return W.curated()


@functools.lru_cache(None)
def life(share: float = 1.0) -> np.ndarray:
    """The world of life, or this share of it: whole models, in the order of a lot."""
    all_ = curated()["life"]
    if share >= 1:
        return all_
    of = {}
    for k in all_:
        of.setdefault(model_of("curated", int(k)), []).append(int(k))
    out = []
    for m in sorted(of, key=lambda m: W._lot("small world", m)):
        if len(out) >= share * len(all_):
            break
        out += of[m]
    return np.array(sorted(out))


def sealed(part: int) -> np.ndarray:
    if os.environ.get("RSI14_REGISTERED") != "1":
        raise PermissionError("the sealed parts are for a registered run")
    return W._parts()[part]
