"""The reading's statistics: the reasoning horizon and the paired tests.

The horizon is read at chance-corrected accuracy 0.5: a question offers two candidates, so raw
accuracy 0.5 is what a coin gets, and "solved at 50%" is read as half of the way from chance to
perfect, raw accuracy 0.75 (``runs/l01_trm_backbone/PROTOCOL.md``). The paired tests are those of
``rsi6/experiments/paired.py`` (exact McNemar, Holm), imported, not copied.
"""
from __future__ import annotations

from rsi6.experiments.paired import holm, mcnemar  # noqa: F401  (standard library only)

THRESHOLD = 0.75


def horizon(acc_by_depth: dict, threshold: float = THRESHOLD) -> int:
    """The deepest depth d such that every tested depth from the shallowest up to d is solved
    at raw accuracy >= threshold; one less than the shallowest depth if that one is not."""
    depths = sorted(acc_by_depth)
    h = depths[0] - 1
    for d in depths:
        if acc_by_depth[d] >= threshold:
            h = d
        else:
            break
    return h


def mcnemar_items(correct_a, correct_b) -> dict:
    """Exact McNemar test of two arms' 0/1 outcomes on the same items (in the same order)."""
    if len(correct_a) != len(correct_b):
        raise ValueError("the arms were not measured on the same items")
    a = [i for i, c in enumerate(correct_a) if c]
    b = [i for i, c in enumerate(correct_b) if c]
    return mcnemar(a, b, items=range(len(correct_a)))
