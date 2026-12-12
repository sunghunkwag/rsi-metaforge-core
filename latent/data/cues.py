"""Shallow cues: answers to a ProsQA-format problem that use no learning and no full search.

Each cue scores the two candidates; the higher score is the answer, a tie counts as half right
(a fair coin). They measure how far a problem can be answered without following the facts from
the named person to the end: ``undirected`` (the candidate nearer to the person when the
direction of the facts is ignored; 86.6% on ProsQA's test split), ``indegree`` (the candidate
named as the object of fewer facts), ``ancestors`` (fewer nodes from which the candidate is
reachable), ``pagerank`` (a personalized PageRank from the person on the undirected graph), and
``two_hop`` (the candidate reachable within two facts of the person, which is what a search of
depth two can see).
"""
from __future__ import annotations

from collections import deque

from latent.data.generator import structure

CUES = ("undirected", "indegree", "ancestors", "pagerank", "two_hop")


def _ancestors(problem, v):
    n = len(problem["idx_to_symbol"])
    radj = [[] for _ in range(n)]
    for a, b in problem["edges"]:
        radj[b].append(a)
    seen, q = {v}, deque([v])
    while q:
        u = q.popleft()
        for w in radj[u]:
            if w not in seen:
                seen.add(w)
                q.append(w)
    return len(seen) - 1


def _pagerank(problem, alpha=0.15, iters=60):
    n = len(problem["idx_to_symbol"])
    und = [[] for _ in range(n)]
    for a, b in problem["edges"]:
        und[a].append(b)
        und[b].append(a)
    r = problem["root"]
    p = [0.0] * n
    p[r] = 1.0
    for _ in range(iters):
        q = [0.0] * n
        q[r] += alpha
        for u in range(n):
            if p[u] and und[u]:
                share = (1 - alpha) * p[u] / len(und[u])
                for w in und[u]:
                    q[w] += share
        p = q
    return p


def scores(problem: dict) -> dict:
    """For each cue, (score of target, score of the other candidate)."""
    s = structure(problem)
    t, f = problem["target"], problem["neg_target"]
    inf = 10 ** 6
    du = s["undirected"]
    dd = s["directed"]
    pr = _pagerank(problem)
    return {
        "undirected": (-du.get(t, inf), -du.get(f, inf)),
        "indegree": (-s["indeg"][t], -s["indeg"][f]),
        "ancestors": (-_ancestors(problem, t), -_ancestors(problem, f)),
        "pagerank": (pr[t], pr[f]),
        "two_hop": (1 if dd.get(t, inf) <= 2 else 0, 1 if dd.get(f, inf) <= 2 else 0),
    }


def credit(problem: dict, cue: str) -> float:
    """1 if the cue picks the answer, 0 if it picks the other candidate, 0.5 on a tie."""
    a, b = scores(problem)[cue]
    if abs(a - b) < 1e-12:
        return 0.5
    return 1.0 if a > b else 0.0
