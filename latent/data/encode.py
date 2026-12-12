"""ProsQA-format problems as token arrays for the models of ``latent/model``.

Every fact "<a> is a <b>" becomes one token with a head symbol and a tail symbol. The question
adds three tokens of the same shape: START -> <person> (the person is where the search starts)
and <candidate> -> QUERY for each of the two candidates, in the order the question names them.
With this encoding one rule covers every step of the search: a token is reached when its head is
START or is the tail of a reached token, and the answer is the candidate whose token is reached.
``reach`` labels every token reached or not: the full solution of the search, which the
backbone and the non-recurrent control are trained to output (as TRM is trained to output a whole
grid), and from which the answer is read at the two candidate tokens.
The tokens carry no position (the facts are a set), only a kind: fact, start or candidate.

Symbols are the 17 person names and 38 concept words of ProsQA; an optional permutation of their
ids (drawn per problem in training) keeps a model from attaching meaning to a word.
"""
from __future__ import annotations

import re

import numpy as np

from latent.data.generator import CONCEPTS, NAMES

VOCAB = NAMES + CONCEPTS
START, QUERY = len(VOCAB), len(VOCAB) + 1
N_SYMBOLS = len(VOCAB) + 2
KIND_FACT, KIND_START, KIND_CAND = 0, 1, 2
_ID = {w: i for i, w in enumerate(VOCAB)}
_Q = re.compile(r"Is (\w+) a (\w+) or (\w+)\?\s*$")


def candidates(problem: dict) -> tuple:
    """The two candidates' node indices, in the order the question names them."""
    m = _Q.search(problem["question"])
    sym = problem["idx_to_symbol"]
    if not m or sym[problem["root"]] != m.group(1):
        raise ValueError("question not in ProsQA's form")
    a, b = sym.index(m.group(2)), sym.index(m.group(3))
    if {a, b} != {problem["target"], problem["neg_target"]}:
        raise ValueError("the question's candidates are not the problem's")
    return a, b


def encode(problem: dict, perm=None) -> dict:
    """Token arrays of one problem; ``perm`` maps vocabulary ids to ids (or None)."""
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


def _reached_nodes(problem: dict) -> set:
    """Nodes reachable from the person along the facts (the person included)."""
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


def emission_order(enc: dict, rng) -> list:
    """One order in which an explicit search can emit the reached tokens: the start token is
    emitted first, then at each step any not yet emitted token whose head is already reached
    (chosen at random). Returns the token indices in order; the last emission leaves no token
    whose head is reached."""
    heads, tails = enc["heads"], enc["tails"]
    n = enc["n_tokens"]
    start = n - 3
    emitted = [start]
    done = np.zeros(n, dtype=bool)
    done[start] = True
    reached = {int(tails[start]), START}
    while True:
        valid = [t for t in range(n) if not done[t] and int(heads[t]) in reached]
        if not valid:
            return emitted
        t = valid[int(rng.integers(len(valid)))]
        emitted.append(t)
        done[t] = True
        reached.add(int(tails[t]))


def valid_next(enc: dict, emitted_mask: np.ndarray) -> np.ndarray:
    """Tokens that may be emitted next from a state (heads reached, not yet emitted)."""
    heads, tails = enc["heads"], enc["tails"]
    reached = set(int(x) for x in tails[emitted_mask]) | {START}
    return np.array([(not emitted_mask[t]) and int(heads[t]) in reached
                     for t in range(enc["n_tokens"])], dtype=bool)


def batch(encs: list) -> dict:
    """Pad a list of encodings to one length (padding is masked out)."""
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
    # graph[b, f, g] = 1 if token g's tail is token f's head (g precedes f in the search)
    graph = (tails[:, None, :] == heads[:, :, None]) & mask[:, None, :] & mask[:, :, None]
    return {"heads": heads, "tails": tails, "kinds": kinds, "mask": mask, "cand": cand,
            "label": label, "reach": reach, "graph": graph}
