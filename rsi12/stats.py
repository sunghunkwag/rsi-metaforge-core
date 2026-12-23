"""The tests of the gates. All one-sided: a gate asks whether something is better."""
from __future__ import annotations

from math import comb, lgamma, exp

import numpy as np

from rsi7.stats import holm                                      # noqa: F401  (the repository's step-down correction)


def mcnemar(first, second) -> dict:
    """The paired exact test: ``first`` and ``second`` say for every item whether it was found out. p: the chance of at least so many more on the first side, if every item
    that only one side found out could as well have been the other side's."""
    a, b = np.asarray(first, bool), np.asarray(second, bool)
    more, less = int((a & ~b).sum()), int((~a & b).sum())
    n = more + less
    p = sum(comb(n, k) for k in range(more, n + 1)) / 2 ** n if n else 1.0
    return {"n": len(a), "first": float(a.mean()), "second": float(b.mean()), "only first": more, "only second": less, "points": 100 * float(a.mean() - b.mean()), "p": float(p)}


def better(first, second, points: float = 1.0, alpha: float = 0.05) -> bool:
    """The rule of the gates for one pair: at least a point more of the panel, and the paired exact test."""
    m = mcnemar(first, second)
    return m["points"] >= points and m["p"] < alpha


def fisher(hits: int, n: int, other_hits: int, m: int) -> float:
    """The chance of at least ``hits`` of the first ``n``, if hits fell on the n + m tries by lot."""
    k, total = hits + other_hits, n + m
    lc = lambda a, b: lgamma(a + 1) - lgamma(b + 1) - lgamma(a - b + 1)
    return min(1.0, sum(exp(lc(n, i) + lc(m, k - i) - lc(total, k)) for i in range(hits, min(n, k) + 1) if 0 <= k - i <= m))


def by_group(difference, group, flips: int = 100_000, seed: int = 20261223) -> dict:
    """Items of one group (the quantities of one model) are no independent witnesses: here whole groups flip their sign. p: the chance of so large a sum."""
    names = {g: i for i, g in enumerate(dict.fromkeys(group))}
    s = np.zeros(len(names))
    np.add.at(s, [names[g] for g in group], np.asarray(difference, float))
    s = s[s != 0]
    if not len(s):
        return {"groups": len(names), "p": 1.0}
    rng, seen, total, left = np.random.default_rng(seed), 0, s.sum(), flips
    while left:
        k = min(left, 20_000)
        seen += int(((rng.integers(0, 2, (k, len(s)), dtype=np.int8) * 2 - 1) @ s >= total - 1e-9).sum())
        left -= k
    return {"groups": len(names), "p": (1 + seen) / (flips + 1)}


def rank(first, second) -> dict:
    """The chance that a try of the first side is better than one of the second (ties count half), and the exact or normal test of it (Mann and Whitney)."""
    a, b = np.asarray(first, float), np.asarray(second, float)
    n, m = len(a), len(b)
    u = float((a[:, None] > b[None]).sum() + 0.5 * (a[:, None] == b[None]).sum())
    count = np.zeros(n * m + 1)                                  # how many orders give every sum, if there are no ties
    count[0] = 1.0
    table = [count.copy()] + [np.zeros(n * m + 1) for _ in range(n)]
    for j in range(1, n + m + 1):                                # put one more in the order: it is one of the first side, which beats the j - i of the second before it
        for i in range(min(j, n), 0, -1):
            s = j - i
            if s <= m:
                new = np.zeros(n * m + 1)
                new[s:] = table[i - 1][:n * m + 1 - s]
                table[i] = table[i] + new
    orders = table[n]
    return {"chance": u / (n * m), "p": float(orders[int(np.ceil(u - 1e-9)):].sum() / orders.sum())}
