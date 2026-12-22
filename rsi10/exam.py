"""RSI-9, exams: what an improver makes of a stream it has never seen.

``acquire``: a learner is given the first half of a stream and an amount of computing to rewrite a
copy of itself for it; what counts is the code length of the second half, read after the first.
Exchanging only the improver gives a swap test; exchanging the learner, the improver and the record
together compares systems.
"""
from __future__ import annotations

import time

import numpy as np

from . import engine as E
from .life import Improver, Record, Wake, wake


def second_half(lines, x, half: int) -> float:
    """Bits a byte of ``x[half:]`` for a learner that has read ``x[:half]``."""
    d = np.asarray(x, dtype=np.uint8).tobytes()
    learner = E.Learner(lines, capacity=len(d) + 8)
    learner.read(d[:half])
    return learner.read(d[half:]) / (len(d) - half)


def acquire(improver: Improver, record: Record, learner, x, seed: int, cfg: Wake = Wake(), half: int | None = None) -> dict:
    half = len(x) // 2 if half is None else half
    c, w = time.process_time(), E.METER.ns
    copy, kept, _, course = wake(improver, record, learner, x[:half], np.random.default_rng([20261222, 11, seed]), cfg)
    c, w = time.process_time() - c, E.METER.ns - w
    return {"before": second_half(learner, x, half), "after": second_half(copy, x, half), "tries": course[-1][1], "kept": kept,
            "learner": list(copy), "course": course, "cpu": c, "work": w}
