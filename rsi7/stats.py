"""Paired tests for RSI-7, by the decision rules of ``rsi6/RESEARCH_PLAN.md``, section 14.

``sign_flip`` is the test of ``rsi6/experiments/paired.py`` (a two-sided permutation test of the
mean of the group means of paired differences, signs flipped inside every group) written with
NumPy, because one reading here has thousands of paired problems. ``holm`` is Holm's step-down
correction. Both are deterministic: the resampling seed is fixed.
"""
from __future__ import annotations

import numpy as np


def sign_flip(differences_by_group: dict, resamples: int = 20000, seed: int = 20261219,
              weights: dict | None = None) -> dict:
    """Two-sided. The statistic is the mean of the group means, or their weighted sum when
    ``weights`` gives every group a weight (for groups nested in kinds: 1 / (kinds * groups of the
    kind), so that every kind counts the same)."""
    names = [k for k, v in sorted(differences_by_group.items()) if len(v) > 0]
    groups = [np.asarray(differences_by_group[k], dtype=np.float64) for k in names]
    if not groups:
        raise ValueError("no differences")
    w = np.full(len(groups), 1.0 / len(groups)) if weights is None else np.array([weights[k] for k in names], dtype=np.float64)
    observed = float(sum(wi * g.mean() for wi, g in zip(w, groups)))
    rng = np.random.default_rng(seed)
    stat = np.zeros(resamples)
    for wi, g in zip(w, groups):
        chunk = max(1, 4_000_000 // max(1, g.shape[0]))
        for a in range(0, resamples, chunk):
            b = min(resamples, a + chunk)
            signs = rng.integers(0, 2, size=(b - a, g.shape[0]), dtype=np.int8) * 2 - 1
            stat[a:b] += wi * (signs * g[None, :]).mean(axis=1)
    at_least = 1 + int(np.sum(np.abs(stat) >= abs(observed) - 1e-15))
    return {"mean": observed, "groups": len(groups), "n": int(sum(g.shape[0] for g in groups)),
            "p": at_least / (resamples + 1), "resamples": resamples, "seed": seed}


def sign_flip_exact(differences) -> dict:
    """The exact two-sided sign-flip test of the mean of a few differences (every one of the
    2^n sign patterns), for readings whose units are whole loops."""
    d = np.asarray(list(differences), dtype=np.float64)
    n = d.shape[0]
    if n == 0 or n > 20:
        raise ValueError("between 1 and 20 differences")
    observed = float(d.mean())
    patterns = ((np.arange(2 ** n)[:, None] >> np.arange(n)[None, :]) & 1) * 2 - 1
    stat = (patterns * d[None, :]).mean(axis=1)
    p = float(np.mean(np.abs(stat) >= abs(observed) - 1e-15))
    return {"mean": observed, "n": int(n), "p": p, "positive": int(np.sum(d > 0)), "negative": int(np.sum(d < 0))}


def holm(pvalues: dict, alpha: float = 0.05) -> dict:
    names = sorted(pvalues, key=lambda k: pvalues[k])
    m = len(names)
    out, running, still = {}, 0.0, True
    for i, name in enumerate(names):
        adj = min(1.0, (m - i) * pvalues[name])
        running = max(running, adj)
        rejected = still and running <= alpha
        still = rejected
        out[name] = {"p": pvalues[name], "holm": running, "rejected": bool(rejected)}
    return out
