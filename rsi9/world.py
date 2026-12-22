"""The streams of the world: real data of fifty kinds, in three pools (``data/build.py``, ``data/SOURCES.md``)."""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np

from . import engine as E

PACK = Path(os.environ.get("RSI9_STREAMS", Path(__file__).resolve().parent / "data" / "streams.npz"))
_Z = None


def pack():
    global _Z
    if _Z is None:
        z = np.load(PACK)
        _Z = {k: z[k] for k in z.files}
    return _Z


def kinds(pool: str) -> list[str]:
    return [k for k in pack() if k.startswith(pool + "/")]


def stream(kind: str, instance: int, start: int = 0, length: int = 16384) -> np.ndarray:
    return np.ascontiguousarray(pack()[kind][instance][start:start + length])


LIFE_INSTANCES = (0, 1, 2)          # a life sees these instances of the train kinds, and its gate these of the gate kinds
DEV_INSTANCE = 3                    # the last instance of both pools is kept for exams during development


def batches(what: str, rng):
    """Fresh streams for a sleep, at random places of random instances: ``search`` 8 KB of every train
    kind; ``place`` 4 KB of every train kind; ``meaning`` 1 KB of every train kind; ``gate`` twice 8 KB
    of every train kind and of every gate kind."""
    pools, length = {"search": ([("train", 1)], 8192), "place": ([("train", 1)], 4096), "meaning": ([("train", 1)], 1024),
                     "gate": ([("train", 2), ("gate", 2)], 8192)}[what]
    streams, groups, g = [], [], 0
    for pool, n in pools:
        for k in kinds(pool):
            for i in rng.permutation(LIFE_INSTANCES)[:n]:
                streams.append(stream(k, int(i), int(rng.integers(0, 16384 - length + 1)), length))
                groups.append(g)
            g += 1
    S = E.Streams(streams, groups)
    S.train_kinds = len(kinds("train"))
    return S
