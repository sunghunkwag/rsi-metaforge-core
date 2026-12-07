"""Paired comparisons for the decision rules of 2026-12-07 (``RESEARCH_PLAN.md``, section 14).

Two arms that were measured on the same items (theorems; or seeds within categories) are compared
item by item, never by their totals alone.

* ``mcnemar(solved_a, solved_b)``: binary outcomes (proved or not). The exact McNemar test is the
  exact two-sided sign test on the discordant items: the items one arm solved and the other did not.
* ``sign_flip(differences_by_group)``: continuous paired differences (for example acquired score of
  a nominee minus that of an incumbent, run by run). A two-sided permutation test of the mean
  difference that flips the sign of every difference at random, which is exact in distribution
  under the null hypothesis that each difference is symmetric about zero. Groups (categories) are
  kept: a resample flips signs inside each group and the statistic is the mean of the group means.
* ``holm(pvalues)``: several comparisons that decide one claim together are corrected by Holm's
  step-down procedure.

Standard library only. ``mcnemar`` and ``holm`` are exact; ``sign_flip`` is a Monte Carlo
estimate with a fixed seed, so a reading repeats exactly.
"""
from __future__ import annotations

import math
import random


def sign_test_two_sided(k: int, n: int) -> float:
    """P-value of the exact two-sided sign test: ``k`` of ``n`` discordant items favour one arm,
    under the null hypothesis that each discordant item favours either arm with probability 1/2.
    The two tails are added (the usual doubling of the smaller tail), capped at 1."""
    if not (0 <= k <= n):
        raise ValueError(f"k must lie in [0, n]: k={k}, n={n}")
    if n == 0:
        return 1.0
    m = min(k, n - k)
    tail = sum(math.comb(n, i) for i in range(m + 1))
    return min(1.0, 2 * tail / 2 ** n)


def mcnemar(solved_a, solved_b, items=None) -> dict:
    """Arm A against arm B on the same items. ``solved_a`` and ``solved_b`` are the ids of the
    items each arm solved; ``items``, when given, is the set both were measured on, and an id
    outside it is an error. ``gained`` is what A solved and B did not, ``lost`` the reverse."""
    a, b = set(solved_a), set(solved_b)
    if items is not None:
        items = set(items)
        outside = (a | b) - items
        if outside:
            raise ValueError(f"solved items outside the measured set: {sorted(outside)[:5]}")
    gained, lost = len(a - b), len(b - a)
    return {"a": len(a), "b": len(b), "difference": len(a) - len(b), "gained": gained, "lost": lost,
            "p": sign_test_two_sided(gained, gained + lost)}


def sign_flip(differences_by_group: dict, resamples: int = 20000, seed: int = 20261207) -> dict:
    """Two-sided paired permutation test of the mean of the group means of paired differences.

    ``differences_by_group`` maps a group (a category) to the list of paired differences in it
    (one per seed). Returns the observed statistic and the share of resamples, the observed
    assignment counted among them, whose statistic is at least as far from zero."""
    groups = [list(map(float, v)) for _, v in sorted(differences_by_group.items()) if len(v) > 0]
    if not groups:
        raise ValueError("no differences")

    def stat(gs):
        return sum(sum(g) / len(g) for g in gs) / len(gs)

    observed = stat(groups)
    rng = random.Random(seed)
    at_least = 1                                   # the observed assignment is one of the resamples
    for _ in range(resamples):
        flipped = [[d if rng.random() < 0.5 else -d for d in g] for g in groups]
        if abs(stat(flipped)) >= abs(observed) - 1e-15:
            at_least += 1
    return {"mean": observed, "groups": len(groups), "n": sum(len(g) for g in groups),
            "p": at_least / (resamples + 1), "resamples": resamples, "seed": seed}


def holm(pvalues: dict, alpha: float = 0.05) -> dict:
    """Holm's step-down correction. ``pvalues`` maps a comparison's name to its p-value; the
    result maps each name to its p-value, its Holm-adjusted p-value and whether it is rejected at
    ``alpha`` (the family-wise error rate)."""
    order = sorted(pvalues, key=lambda name: (pvalues[name], name))
    m = len(order)
    out, running = {}, 0.0
    for i, name in enumerate(order):
        running = max(running, min(1.0, (m - i) * pvalues[name]))
        out[name] = {"p": pvalues[name], "adjusted": running, "rejected": running <= alpha}
    return out
