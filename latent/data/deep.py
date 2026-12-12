"""Deeper problems in ProsQA's format: larger graphs and a larger vocabulary (Track B, from L03).

``generator.py`` (frozen by L01 and L02) builds graphs of 30 nodes and 36 facts, which caps the depth at 12 (two chains
of ``d`` concepts, two persons and the equalizer pair need ``2 d + 4`` nodes), and draws symbols from ProsQA's 17 names
and 38 concept words. Every arm that can loop was at that ceiling in L01 and L02. This module makes the same kind of
problem deeper without changing that file:

* **the same construction**: ``generator._base``, ``_options`` and ``_apply`` build the graph (two mirrored chains, the
  equalizer pair, distractors added as mirror pairs or symmetric nodes), so every structural cue that does not use the
  person's identity is tied, as in ``generator.py``; ``verify`` checks every property ``generator.verify`` checks, for
  the given number of nodes and facts;
* **larger graphs**: ``n_nodes`` and ``n_edges`` are parameters (the panel of L03 uses ``2 D + 6`` nodes and ``2 D +
  12`` facts for its deepest depth ``D``, the slack of the 30 / 36 generator at depth 12);
* **a larger vocabulary**: ProsQA's names and words followed by invented ones in the same style (``NAMES`` and
  ``CONCEPTS`` here), so that a graph of up to 64 persons or 80 concepts can be written; a person's name starts with a
  capital, a concept's does not;
* **the encoding** of ``encode.py`` with this vocabulary (``encode``, ``batch``): one token per fact, plus START ->
  person and candidate -> QUERY; ``START`` and ``QUERY`` are the two ids after the vocabulary.

Training problems keep coming from ``generator.py`` (30 nodes, depths 3 to 6); a model of this vocabulary reads them
through ``encode`` here with a fresh permutation of all the ids per problem (``Stream``), so every symbol's embedding is
trained and none carries meaning.
"""
from __future__ import annotations

import random
import re
from collections import deque

import numpy as np

from latent.data import generator as G

_SYL_A = ["b", "d", "f", "g", "k", "l", "m", "n", "p", "r", "s", "t", "v", "z"]
_SYL_B = ["a", "e", "i", "o", "u"]


def _invented(n: int, capital: bool, avoid: set, suffix: str) -> list:
    """``n`` invented words, deterministic: consonant-vowel-consonant stems with a suffix, not in ``avoid``."""
    out = []
    for c1 in _SYL_A:
        for v in _SYL_B:
            for c2 in _SYL_A:
                w = c1 + v + c2 + suffix
                if capital:
                    w = w.capitalize()
                if w not in avoid and w.lower() not in avoid:
                    out.append(w)
                    avoid.add(w)
                if len(out) == n:
                    return out
    raise RuntimeError("not enough invented words")


_AVOID = set(G.NAMES) | set(G.CONCEPTS)
NAMES = G.NAMES + _invented(64 - len(G.NAMES), True, set(_AVOID), "ix")
CONCEPTS = G.CONCEPTS + _invented(80 - len(G.CONCEPTS), False, set(_AVOID) | {n.lower() for n in NAMES}, "pus")
VOCAB = NAMES + CONCEPTS
START, QUERY = len(VOCAB), len(VOCAB) + 1
N_SYMBOLS = len(VOCAB) + 2
KIND_FACT, KIND_START, KIND_CAND = 0, 1, 2
_ID = {w: i for i, w in enumerate(VOCAB)}
_Q = re.compile(r"Is (\w+) a (\w+) or (\w+)\?\s*$")


def size_for(max_depth: int) -> tuple:
    """Nodes and facts of a panel whose deepest depth is ``max_depth``: the slack of ``generator.py`` at its deepest
    depth (30 = 2 * 12 + 6 nodes, 36 = 30 + 6 facts)."""
    return 2 * max_depth + 6, 2 * max_depth + 12


# ---- generation --------------------------------------------------------------------------------------------------
def _to_prosqa(g, rng: random.Random) -> dict:
    """``generator._to_prosqa`` with this module's vocabulary."""
    G._check_mirror(g)
    order = list(range(g.n))
    rng.shuffle(order)
    idx = {v: i for i, v in enumerate(order)}
    ents = [v for v in range(g.n) if g.kind[v] == 'entity']
    cons = [v for v in range(g.n) if g.kind[v] == 'concept']
    if len(ents) > len(NAMES) or len(cons) > len(CONCEPTS):
        raise G._Retry()
    names = rng.sample(NAMES, len(ents))
    words = rng.sample(CONCEPTS, len(cons))
    word = {v: w for v, w in zip(ents, names)}
    word.update({v: w for v, w in zip(cons, words)})
    idx_to_symbol = [word[v] for v in order]
    edges = [[idx[a], idx[b]] for a, b in g.edges]
    rng.shuffle(edges)

    def sentence(a, b):
        if g.kind[a] == 'entity':
            return f"{word[a]} is a {word[b]}."
        return f"Every {word[a]} is a {word[b]}."

    facts = [sentence(order[a], order[b]) for a, b in edges]
    pair = [word[g.T], word[g.F]]
    rng.shuffle(pair)
    question = " ".join(facts) + f" Is {word[g.R]} a {pair[0]} or {pair[1]}?"
    chain = [g.R] + g.X
    steps = [sentence(chain[k], chain[k + 1]) for k in range(g.d)]
    return {"question": question, "answer": f"{word[g.R]} is a {word[g.T]}.", "steps": steps,
            "idx_to_symbol": idx_to_symbol, "edges": edges, "root": idx[g.R],
            "target": idx[g.T], "neg_target": idx[g.F], "depth": g.d}


def verify(problem: dict, depth: int, n_nodes: int, n_edges: int) -> None:
    """``generator.verify`` for a graph of ``n_nodes`` nodes and ``n_edges`` facts."""
    s = G.structure(problem)
    n, out_adj = s["n"], s["out_adj"]
    t, f = problem["target"], problem["neg_target"]
    assert n == n_nodes, n
    assert len(problem["edges"]) == n_edges, len(problem["edges"])
    assert len({tuple(e) for e in problem["edges"]}) == n_edges, "duplicate fact"
    indeg = list(s["indeg"])
    q = deque(v for v in range(n) if indeg[v] == 0)
    seen = 0
    while q:
        u = q.popleft()
        seen += 1
        for v in out_adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)
    assert seen == n, "cycle"
    assert not s["neg_reachable"], "the other candidate is reachable"
    assert s["depth"] == depth, (s["depth"], depth)
    assert s["du_target"] == s["du_neg"] == s["depth"], (s["du_target"], s["du_neg"], s["depth"])
    assert s["indeg"][t] == s["indeg"][f], "candidate in-degrees differ"
    assert not out_adj[t] and not out_adj[f], "a candidate is not a sink"
    sym = problem["idx_to_symbol"]
    for a, b in problem["edges"]:
        assert not sym[b][0].isupper(), "a person is the object of a fact"
    assert all(len(adj) or s["indeg"][v] for v, adj in enumerate(out_adj)), "isolated node"


def generate(depth: int, rng: random.Random, n_nodes: int, n_edges: int) -> dict:
    """One problem of the given depth on ``n_nodes`` nodes and ``n_edges`` facts (``generator.generate`` with this
    module's vocabulary and size)."""
    if depth < G.MIN_DEPTH or 2 * depth + 4 > n_nodes:
        raise ValueError(f"depth {depth} does not fit {n_nodes} nodes")
    for _ in range(10000):
        g = G._base(depth, rng)
        nodes_left, edges_left = n_nodes - g.n, n_edges - len(g.edges)
        try:
            while nodes_left > 0 or edges_left > 0:
                opts = G._options(g, nodes_left, edges_left, rng)
                if not opts:
                    raise G._Retry()
                move = rng.choice(opts)
                n0, e0 = g.n, len(g.edges)
                G._apply(g, move, rng)
                nodes_left -= g.n - n0
                edges_left -= len(g.edges) - e0
            problem = _to_prosqa(g, rng)
            verify(problem, depth, n_nodes, n_edges)
            return problem
        except (G._Retry, AssertionError):
            continue
    raise RuntimeError(f"no problem of depth {depth} on {n_nodes} nodes after 10000 attempts")


def generate_set(depths, per_depth: int, seed: int, n_nodes: int, n_edges: int) -> list:
    """``per_depth`` problems at each depth, from one seeded stream (deterministic)."""
    rng = random.Random(seed)
    return [generate(d, rng, n_nodes, n_edges) for d in depths for _ in range(per_depth)]


# ---- encoding ----------------------------------------------------------------------------------------------------
def candidates(problem: dict) -> tuple:
    m = _Q.search(problem["question"])
    sym = problem["idx_to_symbol"]
    if not m or sym[problem["root"]] != m.group(1):
        raise ValueError("question not in ProsQA's form")
    a, b = sym.index(m.group(2)), sym.index(m.group(3))
    if {a, b} != {problem["target"], problem["neg_target"]}:
        raise ValueError("the question's candidates are not the problem's")
    return a, b


def _reached_nodes(problem: dict) -> set:
    adj = {}
    for a, b in problem["edges"]:
        adj.setdefault(a, []).append(b)
    seen, stack = {problem["root"]}, [problem["root"]]
    while stack:
        for b in adj.get(stack.pop(), []):
            if b not in seen:
                seen.add(b)
                stack.append(b)
    return seen


def encode(problem: dict, perm=None) -> dict:
    """``encode.encode`` with this module's vocabulary: ``perm`` maps vocabulary ids to ids (or None)."""
    sym = problem["idx_to_symbol"]
    ids = [_ID[w] for w in sym]
    if perm is not None:
        ids = [int(perm[i]) for i in ids]
    heads = [ids[a] for a, _ in problem["edges"]]
    tails = [ids[b] for _, b in problem["edges"]]
    kinds = [KIND_FACT] * len(heads)
    heads.append(START); tails.append(ids[problem["root"]]); kinds.append(KIND_START)
    ca, cb = candidates(problem)
    for c in (ca, cb):
        heads.append(ids[c]); tails.append(QUERY); kinds.append(KIND_CAND)
    label = 0 if ca == problem["target"] else 1
    reached = _reached_nodes(problem)
    reach = [1 if a in reached else 0 for a, _ in problem["edges"]] + [1]
    reach += [1 if c == problem["target"] else 0 for c in (ca, cb)]
    return {"heads": np.array(heads, dtype=np.int64), "tails": np.array(tails, dtype=np.int64),
            "kinds": np.array(kinds, dtype=np.int64), "label": label,
            "reach": np.array(reach, dtype=np.float32), "n_tokens": len(heads)}


def batch(encs: list) -> dict:
    """``encode.batch`` with this module's ``QUERY`` as padding (padding is masked out of the graph)."""
    L = max(e["n_tokens"] for e in encs)
    B = len(encs)
    heads = np.full((B, L), QUERY, dtype=np.int64)
    tails = np.full((B, L), QUERY, dtype=np.int64)
    kinds = np.zeros((B, L), dtype=np.int64)
    mask = np.zeros((B, L), dtype=bool)
    cand = np.zeros((B, 2), dtype=np.int64)
    label = np.zeros(B, dtype=np.int64)
    reach = np.zeros((B, L), dtype=np.float32)
    for i, e in enumerate(encs):
        n = e["n_tokens"]
        heads[i, :n], tails[i, :n], kinds[i, :n] = e["heads"], e["tails"], e["kinds"]
        mask[i, :n] = True
        cand[i] = (n - 2, n - 1)
        label[i] = e["label"]
        reach[i, :n] = e["reach"]
    graph = (tails[:, None, :] == heads[:, :, None]) & mask[:, None, :] & mask[:, :, None]
    return {"heads": heads, "tails": tails, "kinds": kinds, "mask": mask, "cand": cand,
            "label": label, "reach": reach, "graph": graph}


class Stream:
    """Training problems as ``latent.train.Stream`` draws them (generator depths 3 to 6 on 30 nodes, in the same order
    for the same seed), encoded with this vocabulary under a fresh permutation of all its ids per problem."""

    TRAIN_DEPTHS = (3, 4, 5, 6)

    def __init__(self, seed: int):
        self.rng = random.Random(seed)
        self.np = np.random.default_rng(seed)
        self.count = 0

    def next(self) -> dict:
        d = self.TRAIN_DEPTHS[self.rng.randrange(len(self.TRAIN_DEPTHS))]
        p = G.generate(d, self.rng)
        perm = self.np.permutation(len(VOCAB))
        self.count += 1
        return encode(p, perm)

    def batch(self, size: int) -> list:
        return [self.next() for _ in range(size)]
