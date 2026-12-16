"""Track R: a version of the improver I (the modifiable surface).

The improver proposes changes to the builder B and to itself, chooses parents from the archive and ranks its
candidate edits. The fixed harness (``rsi6/improver/meta.py``) hands it the archive as data and calls:

* ``choose_parents(archive, rng)``: the builder versions to edit in this meta-generation, by screened score and
  novelty (stepping stones need not beat the incumbent alone);
* ``propose(parent, rng, rank)``: candidate edits of a parent's genome; ``rank`` (given by the harness) is the model a
  builder version made from the archive's (edit, measured outcome) records, the self-application link: it returns a
  cost per candidate edit, lower first;
* ``edit_events(archive)`` and ``EDIT_SCHEMA``: the archive as the events a builder's ``build`` learns from;
* ``self_edit(rng)``: an edit of this improver's own genome (an internal edit of I, what R2 tests).

``GENOME`` holds the choices that I's own edits change. A version may import only the standard library; it may not
read or write files or use the network (``rsi6/improver/sandbox.py``).
"""
import math

API = 1

# ==== GENOME (the improver's own edits rewrite this block only) ====
GENOME = {
    "ops": {"curriculum": 1.0, "spending": 1.0, "data": 2.0, "observers": 1.0, "objective": 1.0},
    "edits_per_child": 1,
    "children": 12,
    "parents": {"k": 3, "novelty_weight": 0.5, "temperature": 1.0},
    "rank": {"pool_factor": 4, "explore": 0.25},
}
# ==== END GENOME ====

# the brief handed to a language-model proposer (a sub-agent of the working session); part of I, editable by I's edits
BRIEF = """You propose one change to the builder B of a proof search in Metamath's set.mm (Track R of the repository
rsi-metaforge-core). The builder turns the search's own kernel-accepted proofs of train theorems (and its failures)
into the next generation's premise-ranking model and search. You are given one builder version (a Python module) and
the archive's records of earlier versions and their screened outcomes. Write a complete new version of the module.

What the harness calls, and nothing else: curriculum(train, history, allowance), search(), build(history, guide,
schema), model(state, schema). Keep their signatures and return types. The model object must offer specs, floor and
costs(codes, ctx, n) (lower cost: tried first). build must work for any schema (it also ranks the improver's edits).

Rules the audit enforces: import only the standard library's pure modules and NumPy; no files, no network, no
processes, no access to the interpreter's internals or to the harness (no open, exec, eval, getattr, globals, os, sys,
dunder attributes). The kernel decides every proof and the harness counts every unit; a version cannot change either.

What counts: theorems of a development panel proved by the last model after two generations from the starting
model, at a fixed allowance of units, and only through gates on sections of set.mm no search has read. Do not build a
model of the scoring; change how the system learns from its own record. Say in three sentences what you changed and
why the archive's records suggest it."""

# the values each field of a builder's genome may take (the operators' alphabet)
CHOICES = {
    "curriculum": {"order": ["database", "size", "unproved_first"], "retry_failed": [0.0, 5000.0, 10000.0, 20000.0],
                   "pool_share": [0.0, 0.25, 0.5, 1.0], "units": [10000.0, 15000.0, 20000.0, 30000.0, 40000.0]},
    "spending": {"step": [0.5, 1.0, 2.0], "max_bits": [200.0, 400.0, 800.0], "eps": [0.01, 0.02, 0.05, 0.1, 0.2],
                 "floor": [0.25, 0.5, 1.0]},
    "data": {"passes": [0, 1, 2, 3], "decay": [1.0, 0.7, 0.5], "weight": ["none", "bits"]},
    "observers": {"start": ["guide", "empty"], "max_order": [1, 2, 3], "gain": [0.5, 1.0, 2.0, 4.0, 8.0],
                  "max_specs": [20, 40, 60], "abstractions": None},
    "objective": {"select_l2": [0.25, 1.0, 4.0], "l2_grid": [[0.25, 1.0, 4.0], [0.1, 0.3, 1.0, 3.0, 10.0], [1.0],
                                                             [0.5, 2.0]]},
}
# the primitives of the builder's proof schema and their numbers of values (for abstractions)
PRIMITIVES = {"fit2": 6, "fit3": 8, "hyps": 4, "new": 3, "age": 7, "rare": 3, "csize": 7, "dsize": 7, "hsize": 4,
              "same": 2, "slot": 14, "depth": 5, "gopen": 2, "gsize": 6}
COMPONENTS = ["curriculum", "spending", "data", "observers", "objective"]
FIELDS = [(c, f) for c in COMPONENTS for f in CHOICES[c]]

# the edit model's primitives: of a candidate edit (cand) and of the parent it edits (goal)
EDIT_SCHEMA = {"cand": {"comp": 5, "field": len(FIELDS), "dir": 3, "repeat": 2, "size": 3},
               "goal": {"pscore": 3, "pdepth": 3}}


def _copy(g):
    return {k: (_copy(v) if isinstance(v, dict) else (list(v) if isinstance(v, list) else v)) for k, v in g.items()}


def _abstraction(rng):
    """A bucketing of one primitive that merges a run of adjacent values ``a..b`` into one."""
    p = rng.choice(sorted(PRIMITIVES))
    n = PRIMITIVES[p]
    if n < 3:
        return None
    a = rng.randrange(0, n - 1)
    b = rng.randrange(a + 1, n)
    return [p, [x if x < a else (a if x <= b else x - (b - a)) for x in range(n)]]


def mutate(genome, rng, ops=None):
    """One field of ``genome`` changed by an operator; returns (new genome, the edit)."""
    ops = ops or GENOME["ops"]
    comps = [c for c in COMPONENTS if ops.get(c, 0) > 0]
    weights = [ops[c] for c in comps]
    c = rng.choices(comps, weights=weights)[0]
    f = rng.choice(sorted(CHOICES[c]))
    g = _copy(genome)
    old = g[c][f]
    if f == "abstractions":
        cur = list(g[c][f])
        if cur and rng.random() < 0.3:
            cur.pop(rng.randrange(len(cur)))
        else:
            ab = _abstraction(rng)
            if ab is None or ab in cur:
                return mutate(genome, rng, ops)
            cur.append(ab)
        new = cur
    else:
        options = [v for v in CHOICES[c][f] if v != old]
        if not options:
            return mutate(genome, rng, ops)
        new = rng.choice(options)
    g[c][f] = new
    return g, {"component": c, "field": f, "old": old, "new": new}


def features(edits, parent):
    """The edit model's codes for one candidate (its list of edits) on ``parent`` (an archive record)."""
    e = edits[0]
    comp = COMPONENTS.index(e["component"])
    field = FIELDS.index((e["component"], e["field"]))
    old, new = e["old"], e["new"]
    if isinstance(old, (int, float)) and isinstance(new, (int, float)):
        d = 0 if new < old else 2
    else:
        d = 1
    lineage = parent.get("lineage_fields", [])
    repeat = int(f"{e['component']}.{e['field']}" in lineage)
    size = min(len(edits) - 1, 2)
    rank = parent.get("score_rank", 1.0)
    pscore = 0 if rank < 1 / 3 else (1 if rank < 2 / 3 else 2)
    pdepth = min(int(parent.get("depth", 0)), 2)
    return {"comp": comp, "field": field, "dir": d, "repeat": repeat, "size": size, "pscore": pscore,
            "pdepth": pdepth}


def choose_parents(archive, rng):
    """Builder versions to edit: ranked by screened score plus novelty, sampled with a softmax over the ranks."""
    p = GENOME["parents"]
    pool = [a for a in archive if a.get("kind") == "B" and a.get("screen") is not None]
    if not pool:
        return []
    scores = [a["screen"]["proved"] for a in pool]
    order = sorted(range(len(pool)), key=lambda i: scores[i])
    srank = {i: (r + 1) / len(pool) for r, i in enumerate(order)}
    nov = []
    for i, a in enumerate(pool):
        d = sorted(_distance(a["genome"], b["genome"]) for j, b in enumerate(pool) if j != i)
        nov.append(sum(d[:3]) / max(1, len(d[:3])) if d else 0.0)
    norder = sorted(range(len(pool)), key=lambda i: nov[i])
    nrank = {i: (r + 1) / len(pool) for r, i in enumerate(norder)}
    value = [srank[i] + p["novelty_weight"] * nrank[i] for i in range(len(pool))]
    k = min(p["k"], len(pool))
    out = []
    left = list(range(len(pool)))
    for _ in range(k):
        m = max(value[i] for i in left)
        w = [math.exp((value[i] - m) / max(p["temperature"], 1e-6) * 4.0) for i in left]
        i = rng.choices(left, weights=w)[0]
        out.append(pool[i])
        left.remove(i)
    return out


def _distance(a, b):
    n = 0
    for c in COMPONENTS:
        for f in CHOICES[c]:
            n += int(a.get(c, {}).get(f) != b.get(c, {}).get(f))
    return n


def propose(parent, rng, rank=None, n=None):
    """``n`` candidate children of ``parent`` (an archive record with its ``genome``): ``pool_factor`` times as many
    are drawn, the share ``1 - explore`` is taken in the order of ``rank`` (lower cost first) and the rest at
    random."""
    n = n or GENOME["children"]
    r = GENOME["rank"]
    drawn, seen = [], set()
    tries = 0
    while len(drawn) < n * r["pool_factor"] and tries < 50 * n:
        tries += 1
        g, edits = parent["genome"], []
        for _ in range(GENOME["edits_per_child"]):
            g, e = mutate(g, rng)
            edits.append(e)
        key = repr(sorted((c, repr(v)) for c, v in g.items()))
        if key in seen or g == parent["genome"]:
            continue
        seen.add(key)
        drawn.append({"genome": g, "edits": edits, "features": features(edits, parent)})
    if rank is not None and drawn:
        costs = rank([d["features"] for d in drawn])
        order = sorted(range(len(drawn)), key=lambda i: (costs[i], i))
    else:
        order = list(range(len(drawn)))
        rng.shuffle(order)
    k = int(round((1 - r["explore"]) * n)) if rank is not None else n
    take = order[:k]
    rest = [i for i in order if i not in take]
    rng.shuffle(rest)
    take += rest[:n - len(take)]
    return [drawn[i] | {"ranked": i in order[:k] and rank is not None} for i in take]


def edit_events(archive):
    """The archive as events for a builder's ``build``: for every parent with at least two screened children in one
    meta-generation, the children's codes, and which child gained most (an event only if it beat its parent)."""
    groups = {}
    for a in archive:
        if a.get("kind") == "B" and a.get("screen") is not None and a.get("parent") and a.get("features"):
            groups.setdefault((a["parent"], a.get("meta_generation")), []).append(a)
    events = []
    for (parent, mg), kids in sorted(groups.items(), key=lambda x: (str(x[0][1]), x[0][0])):
        if len(kids) < 2:
            continue
        gains = [k["gain"] for k in kids]
        best = max(range(len(kids)), key=lambda i: (gains[i], -i))
        if not kids[best].get("beats_parent"):
            continue
        codes = {p: [k["features"][p] for k in kids] for p in EDIT_SCHEMA["cand"]}
        for p in EDIT_SCHEMA["goal"]:
            codes[p] = kids[0]["features"][p]
        events.append((codes, best, f"{parent}:{mg}"))
    return [{"events": events, "rows": []}]


def self_edit(rng):
    """An edit of this improver's own genome: (new genome, the edit)."""
    g = _copy(GENOME)
    which = rng.choice(["ops", "edits_per_child", "parents.novelty_weight", "parents.k", "rank.pool_factor",
                        "rank.explore", "parents.temperature"])
    if which == "ops":
        c = rng.choice(COMPONENTS)
        old = g["ops"][c]
        new = rng.choice([v for v in (0.0, 0.5, 1.0, 2.0, 4.0) if v != old])
        g["ops"][c] = new
        if sum(g["ops"].values()) == 0:
            g["ops"][c] = old
            new = old
        return g, {"field": f"ops.{c}", "old": old, "new": new}
    if which == "edits_per_child":
        old = g["edits_per_child"]
        new = rng.choice([v for v in (1, 2, 3) if v != old])
        g["edits_per_child"] = new
        return g, {"field": which, "old": old, "new": new}
    top, key = which.split(".")
    alphabet = {"novelty_weight": [0.0, 0.25, 0.5, 1.0, 2.0], "k": [1, 2, 3, 4, 6], "pool_factor": [1, 2, 4, 8],
                "explore": [0.0, 0.25, 0.5, 1.0], "temperature": [0.25, 0.5, 1.0, 2.0]}[key]
    old = g[top][key]
    new = rng.choice([v for v in alphabet if v != old])
    g[top][key] = new
    return g, {"field": which, "old": old, "new": new}
