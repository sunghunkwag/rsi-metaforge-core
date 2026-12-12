"""A depth-controlled generator of problems in ProsQA's format, with its shallow cues removed.

ProsQA (Hao et al., arXiv 2412.06769) asks "Is <person> a <A> or <B>?" over a list of facts
"<person> is a <x>." and "Every <x> is a <y>.": exactly one of A and B is reachable from the
person along the facts. Its graphs leave shallow cues: in the published test split the candidate
closer to the person when edge directions are ignored is the answer in 86.6% of problems, and
the candidate with the smaller in-degree in 66% (``runs/l01_trm_backbone/PROTOCOL.md``).

Here the depth ``d`` (the number of facts from the person to the answer) is set exactly, the
graph has the same number of nodes and facts at every depth, and every structural cue that does
not use the person's identity is tied by construction:

* two chains of the same length: person R -> x1 -> ... -> T (the answer) and a decoy person
  D -> y1 -> ... -> F (the other candidate); T and F are sinks;
* every distractor structure is added as a mirror pair (one copy on each chain, at the same
  position) or is itself symmetric (a common ancestor or common descendant of x_k and y_k), so
  the map that swaps the chains, R with D and T with F, is an automorphism of the graph;
* an "equalizer" pair (u -> x_i, u -> y_{i+2}; u' -> y_i, u' -> x_{i+2}) puts F at the same
  undirected distance d from R as T, so that the undirected distance, the in-degree and every
  other property that does not depend on which person is named are tied;
* F is not reachable from R, and the only directed path from R to T has length d.

Answering therefore requires following the facts from the named person. ``verify`` checks all of
this on every generated problem; ``generate`` retries until it holds.
"""
from __future__ import annotations

import random
from collections import deque

NAMES = ['Alex', 'Bob', 'Carol', 'Davis', 'Eva', 'Fae', 'Gabriel', 'Jack', 'Max', 'Oliver',
         'Polly', 'Rex', 'Sally', 'Sam', 'Stella', 'Tom', 'Wren']
CONCEPTS = ['bompus', 'boompus', 'brimpus', 'chorpus', 'dumpus', 'felpus', 'fompus', 'gerpus',
            'gorpus', 'grimpus', 'gwompus', 'hilpus', 'impus', 'jelpus', 'jompus', 'kerpus',
            'lempus', 'lorpus', 'numpus', 'quimpus', 'rempus', 'rompus', 'rorpus', 'scrompus',
            'shumpus', 'sterpus', 'storpus', 'terpus', 'timpus', 'tumpus', 'vumpus', 'worpus',
            'wumpus', 'yerpus', 'yimpus', 'yumpus', 'zhorpus', 'zumpus']

N_NODES = 30
N_EDGES = 36
MIN_DEPTH = 3
MAX_DEPTH = 12


class _Graph:
    """The graph under construction: node kinds, chain positions, mirror partners, edges."""

    def __init__(self, d: int):
        self.d = d
        self.kind = {}      # node -> 'entity' | 'concept'
        self.side = {}      # node -> 'x' | 'y' | 'both'
        self.pos = {}       # chain node -> position 1..d
        self.mirror = {}    # node -> its image under the swap (itself if symmetric)
        self.edges = []
        self.tree = {}      # distractor concept -> (side, anchor position) of the branch it hangs on
        self.n = 0

    def node(self, kind, side):
        v = self.n
        self.n += 1
        self.kind[v], self.side[v] = kind, side
        return v

    def edge(self, a, b):
        self.edges.append((a, b))


def _base(d: int, rng: random.Random) -> _Graph:
    g = _Graph(d)
    g.R, g.D = g.node('entity', 'x'), g.node('entity', 'y')
    g.mirror[g.R], g.mirror[g.D] = g.D, g.R
    g.X = [g.node('concept', 'x') for _ in range(d)]
    g.Y = [g.node('concept', 'y') for _ in range(d)]
    for k in range(d):
        g.pos[g.X[k]] = g.pos[g.Y[k]] = k + 1
        g.mirror[g.X[k]], g.mirror[g.Y[k]] = g.Y[k], g.X[k]
    g.edge(g.R, g.X[0])
    g.edge(g.D, g.Y[0])
    for k in range(d - 1):
        g.edge(g.X[k], g.X[k + 1])
        g.edge(g.Y[k], g.Y[k + 1])
    # The equalizer pair: F at undirected distance d from R, and the mirror image of it.
    i = rng.randint(1, d - 2)
    u, u2 = g.node('entity', 'x'), g.node('entity', 'y')
    g.mirror[u], g.mirror[u2] = u2, u
    g.edge(u, g.X[i - 1]); g.edge(u, g.Y[i + 1])
    g.edge(u2, g.Y[i - 1]); g.edge(u2, g.X[i + 1])
    g.T, g.F = g.X[-1], g.Y[-1]
    g.entity_pairs = []     # (a, a', k): mirrored distractor entities and where they point
    g.branch_pairs = []     # (w, w'): mirrored distractor concepts
    g.common_desc = []      # symmetric distractor concepts (children of x_k and y_k, and below)
    g.common_anc = []       # symmetric distractor entities (parents of x_k and y_k)
    g.direct_desc = []      # the common descendants whose parents are chain nodes
    return g


def _options(g: _Graph, nodes_left: int, edges_left: int, rng: random.Random):
    """The distractor moves that fit the remaining budget (nodes, edges) and keep it completable."""
    d = g.d
    out = []

    def ok(dn, de):
        n2, e2 = nodes_left - dn, edges_left - de
        if n2 < 0 or e2 < 0 or e2 < n2:
            return False
        return True

    if ok(2, 2):
        out += ['branch', 'entity']
        if g.branch_pairs:
            out.append('extend')
    if ok(1, 2):
        out += ['common_ancestor']
        if d >= 2:
            out.append('common_descendant')
    if ok(1, 1) and g.common_desc:
        out.append('cd_extend')
    if ok(0, 2):
        if any(len(_extra_targets(g, a, k)) for a, _, k in g.entity_pairs):
            out.append('entity_extra')
        if any(_window_options(g, c, parents=False) for c in g.common_anc):
            out.append('ca_extra')
        if any(_window_options(g, c, parents=True) for c in g.direct_desc):
            out.append('cd_extra')
        if any(len(_tree_edge_options(g, w)) for w, _ in g.branch_pairs):
            out.append('tree_edge')
    return out


def _extra_targets(g, a, k):
    """Further chain positions an entity may point to: all of its positions stay within a window
    of span 2, so that no two of them are joined through it by a path shorter than the chain's."""
    have = sorted(g.pos[b] for (x, b) in g.edges if x == a)
    lo, hi = have[0], have[-1]
    return [j for j in range(max(1, hi - 2), min(g.d, lo + 2) + 1) if j not in have]


def _window_options(g, c, parents: bool):
    """Further positions k for a symmetric node joined to x_k and y_k: all of its positions stay
    within a window of span 2 (see ``_extra_targets``); a common descendant keeps T and F sinks."""
    if parents:
        have = sorted(g.pos[a] for (a, b) in g.edges if b == c and a in g.pos)
        top = g.d - 1
    else:
        have = sorted(g.pos[b] for (a, b) in g.edges if a == c and b in g.pos)
        top = g.d
    lo, hi = have[0], have[-1]
    return [j for j in range(max(1, hi - 2), min(top, lo + 2) + 1) if j not in have]


def _descendants(g, v):
    adj = {}
    for a, b in g.edges:
        adj.setdefault(a, []).append(b)
    seen, stack = {v}, [v]
    while stack:
        for b in adj.get(stack.pop(), []):
            if b not in seen:
                seen.add(b)
                stack.append(b)
    return seen


def _tree_edge_options(g, w):
    """Edges w -> v inside the same branch tree (same side and anchor) that keep a DAG."""
    side_anchor = g.tree[w]
    have = {b for (x, b) in g.edges if x == w}
    out = []
    for v, sa in g.tree.items():
        if v == w or sa != side_anchor or v in have:
            continue
        if w in _descendants(g, v):
            continue
        out.append(v)
    return out


def _apply(g: _Graph, move: str, rng: random.Random):
    d = g.d
    if move == 'branch':
        k = rng.randint(1, d - 1)                       # T and F stay sinks
        w, w2 = g.node('concept', 'x'), g.node('concept', 'y')
        g.mirror[w], g.mirror[w2] = w2, w
        g.edge(g.X[k - 1], w); g.edge(g.Y[k - 1], w2)
        g.tree[w], g.tree[w2] = ('x', k), ('y', k)
        g.branch_pairs.append((w, w2))
    elif move == 'extend':
        w, w2 = rng.choice(g.branch_pairs)
        v, v2 = g.node('concept', 'x'), g.node('concept', 'y')
        g.mirror[v], g.mirror[v2] = v2, v
        g.edge(w, v); g.edge(w2, v2)
        g.tree[v], g.tree[v2] = g.tree[w], g.tree[w2]
        g.branch_pairs.append((v, v2))
    elif move == 'entity':
        k = rng.randint(1, d)
        a, a2 = g.node('entity', 'x'), g.node('entity', 'y')
        g.mirror[a], g.mirror[a2] = a2, a
        g.edge(a, g.X[k - 1]); g.edge(a2, g.Y[k - 1])
        g.entity_pairs.append((a, a2, k))
    elif move == 'entity_extra':
        cands = [(a, a2, k) for a, a2, k in g.entity_pairs if _extra_targets(g, a, k)]
        a, a2, k = rng.choice(cands)
        j = rng.choice(_extra_targets(g, a, k))
        g.edge(a, g.X[j - 1]); g.edge(a2, g.Y[j - 1])
    elif move == 'common_ancestor':
        k = rng.randint(1, d)
        c = g.node('entity', 'both')
        g.mirror[c] = c
        g.edge(c, g.X[k - 1]); g.edge(c, g.Y[k - 1])
        g.common_anc.append(c)
    elif move == 'ca_extra':
        c = rng.choice([c for c in g.common_anc if _window_options(g, c, parents=False)])
        j = rng.choice(_window_options(g, c, parents=False))
        g.edge(c, g.X[j - 1]); g.edge(c, g.Y[j - 1])
    elif move == 'cd_extra':
        c = rng.choice([c for c in g.direct_desc if _window_options(g, c, parents=True)])
        j = rng.choice(_window_options(g, c, parents=True))
        g.edge(g.X[j - 1], c); g.edge(g.Y[j - 1], c)
    elif move == 'common_descendant':
        k = rng.randint(1, d - 1)
        c = g.node('concept', 'both')
        g.mirror[c] = c
        g.edge(g.X[k - 1], c); g.edge(g.Y[k - 1], c)
        g.common_desc.append(c)
        g.direct_desc.append(c)
    elif move == 'cd_extend':
        c = rng.choice(g.common_desc)
        v = g.node('concept', 'both')
        g.mirror[v] = v
        g.edge(c, v)
        g.common_desc.append(v)
    elif move == 'tree_edge':
        cands = [(w, w2) for w, w2 in g.branch_pairs if _tree_edge_options(g, w)]
        w, w2 = rng.choice(cands)
        v = rng.choice(_tree_edge_options(g, w))
        g.edge(w, v); g.edge(w2, g.mirror[v])
    else:
        raise ValueError(move)


def _bfs(adj, s):
    dist = {s: 0}
    q = deque([s])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    return dist


def structure(problem: dict) -> dict:
    """Directed and undirected distances and degrees of a problem in ProsQA's format."""
    n = len(problem["idx_to_symbol"])
    out_adj = [[] for _ in range(n)]
    und = [[] for _ in range(n)]
    indeg = [0] * n
    for a, b in problem["edges"]:
        out_adj[a].append(b)
        und[a].append(b)
        und[b].append(a)
        indeg[b] += 1
    r, t, f = problem["root"], problem["target"], problem["neg_target"]
    dd = _bfs(out_adj, r)
    du = _bfs(und, r)
    return {"n": n, "out_adj": out_adj, "indeg": indeg, "directed": dd, "undirected": du,
            "depth": dd.get(t), "neg_reachable": f in dd,
            "du_target": du.get(t), "du_neg": du.get(f)}


def verify(problem: dict, depth: int | None = None) -> None:
    """Raise if a generated problem breaks any property the module docstring promises."""
    s = structure(problem)
    n, out_adj = s["n"], s["out_adj"]
    t, f = problem["target"], problem["neg_target"]
    assert n == N_NODES, n
    assert len(problem["edges"]) == N_EDGES, len(problem["edges"])
    assert len({tuple(e) for e in problem["edges"]}) == N_EDGES, "duplicate fact"
    # acyclic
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
    if depth is not None:
        assert s["depth"] == depth, (s["depth"], depth)
    assert s["du_target"] == s["du_neg"] == s["depth"], (s["du_target"], s["du_neg"], s["depth"])
    assert s["indeg"][t] == s["indeg"][f], "candidate in-degrees differ"
    assert not out_adj[t] and not out_adj[f], "a candidate is not a sink"
    sym = problem["idx_to_symbol"]
    for a, b in problem["edges"]:
        assert not sym[b][0].isupper(), "a person is the object of a fact"
    assert all(len(adj) or s["indeg"][v] for v, adj in enumerate(out_adj)), "isolated node"


def _check_mirror(g: _Graph) -> None:
    edges = set(g.edges)
    assert len(edges) == len(g.edges), "duplicate fact"
    assert {(g.mirror[a], g.mirror[b]) for a, b in edges} == edges, "the swap is not an automorphism"
    assert g.mirror[g.R] == g.D and g.mirror[g.T] == g.F


def _to_prosqa(g: _Graph, rng: random.Random) -> dict:
    _check_mirror(g)
    order = list(range(g.n))
    rng.shuffle(order)                       # node index in the output
    idx = {v: i for i, v in enumerate(order)}
    ents = [v for v in range(g.n) if g.kind[v] == 'entity']
    cons = [v for v in range(g.n) if g.kind[v] == 'concept']
    if len(ents) > len(NAMES) or len(cons) > len(CONCEPTS):
        raise _Retry()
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


class _Retry(Exception):
    pass


def generate(depth: int, rng: random.Random, n_nodes: int = N_NODES, n_edges: int = N_EDGES) -> dict:
    """One problem of the given depth, in ProsQA's format (plus a "depth" field)."""
    if not (MIN_DEPTH <= depth <= MAX_DEPTH):
        raise ValueError(f"depth must lie in [{MIN_DEPTH}, {MAX_DEPTH}]")
    for _ in range(10000):
        g = _base(depth, rng)
        nodes_left, edges_left = n_nodes - g.n, n_edges - len(g.edges)
        try:
            while nodes_left > 0 or edges_left > 0:
                opts = _options(g, nodes_left, edges_left, rng)
                if not opts:
                    raise _Retry()
                move = rng.choice(opts)
                n0, e0 = g.n, len(g.edges)
                _apply(g, move, rng)
                nodes_left -= g.n - n0
                edges_left -= len(g.edges) - e0
            problem = _to_prosqa(g, rng)
            verify(problem, depth)
            return problem
        except (_Retry, AssertionError):
            continue
    raise RuntimeError(f"no problem of depth {depth} after 10000 attempts")


def generate_set(depths, per_depth: int, seed: int) -> list:
    """``per_depth`` problems at each depth, from one seeded stream (deterministic)."""
    rng = random.Random(seed)
    out = []
    for d in depths:
        for _ in range(per_depth):
            out.append(generate(d, rng))
    return out


if __name__ == "__main__":
    import json, sys
    rng = random.Random(0)
    for d in range(MIN_DEPTH, MAX_DEPTH + 1):
        p = generate(d, rng)
        print(d, json.dumps(p)[:200])
