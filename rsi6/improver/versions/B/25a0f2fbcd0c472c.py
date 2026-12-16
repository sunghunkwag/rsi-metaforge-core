"""Track R: a version of the builder B (the modifiable surface).

A builder is the whole procedure that turns the system's own record (its kernel-accepted proofs of train-part
theorems, and its failures) into the next generation's model and search. The fixed harness
(``rsi6/improver/chain.py``) calls four functions of a builder version and nothing else:

* ``curriculum(train, history, allowance)``: which train theorems the next generation attempts, in what order, with
  what budget: a list of ``(label, units)``; the harness cuts the list where the units would pass ``allowance``.
* ``search()``: how the search spends its units (``step`` and ``max_bits`` of design x's search).
* ``build(history, guide, schema)``: the next model's state, from the record of every earlier pass (``history``,
  oldest first; each pass has its ``events`` and its ``rows``) and the model that guided the latest pass. ``schema``
  names the primitives and their sizes; the same function builds the model that ranks the improver's candidate
  edits from the improver's archive (the self-application link of instruction 35).
* ``model(state, schema)``: the object the fixed search calls (``specs``, ``floor``, ``costs(codes, ctx, n)``).

``GENOME`` holds the choices the improver's internal edits change; the code below interprets it, and a
language-model edit may change the code itself. The default genome is design x's builder exactly
(``rsi6/learner/design_x.py``: ``make`` and its search), which ``rsi6/tests/test_improver.py`` checks.

A version may import only the standard library and NumPy; it may not read or write files, use the network, or touch
anything outside its own module (``rsi6/improver/sandbox.py``).
"""
import hashlib
import math

import numpy as np

API = 1

# ==== GENOME (the improver's internal edits rewrite this block only) ====
GENOME = {
    "curriculum": {"order": "database", "pool_share": 1.0, "retry_failed": 0.0, "units": 20000.0},
    "data": {"decay": 1.0, "passes": 0, "weight": "none"},
    "objective": {"fold_salt": "", "l2_grid": [0.25, 1.0, 4.0], "select_l2": 1.0},
    "observers": {"abstractions": [], "gain": 2.0, "max_order": 2, "max_specs": 40, "start": "guide"},
    "spending": {"eps": 0.05, "floor": 0.5, "max_bits": 400.0, "step": 1.0},
}
# ==== END GENOME ====


# ---- curriculum and spending ------------------------------------------------------------------------------------
def curriculum(train, history, allowance, genome=None):
    """``train``: the theorems a generation may attempt, in database order, each ``{"label", "index", "hyps", "size",
    "pool"}`` (``pool``: a theorem of the propositional pool rather than the train part). Returns ``{"attempts":
    [(label, units), ...], "retry_units": u}``: the attempts in order, then one more attempt of every theorem that
    failed, at ``u`` units, while the allowance lasts (``u`` 0: none)."""
    g = (genome or GENOME)["curriculum"]
    units = float(g["units"])
    items = [t for t in train if not t.get("pool")]
    pool = [t for t in train if t.get("pool")]
    if g["pool_share"] > 0 and pool:
        k = int(round(g["pool_share"] * len(items)))
        step = max(1, len(pool) // max(k, 1))
        items = sorted(items + pool[::step][:k], key=lambda t: t["index"])
    if g["order"] == "size":
        items = sorted(items, key=lambda t: (t["size"], t["index"]))
    elif g["order"] == "unproved_first" and history:
        done = {r["label"] for r in history[-1]["rows"] if r["proved"]}
        items = sorted(items, key=lambda t: (t["label"] in done, t["index"]))
    return {"attempts": [(t["label"], units) for t in items], "retry_units": float(g["retry_failed"])}


def search(genome=None):
    g = (genome or GENOME)["spending"]
    return {"step": float(g["step"]), "max_bits": float(g["max_bits"])}


# ---- the model ----------------------------------------------------------------------------------------------------
class Schema:
    """Primitives of the candidates (``cand``) and of the goal (``goal``), with their numbers of values."""

    def __init__(self, cand, goal, abstractions=()):
        self.cand, self.goal = dict(cand), dict(goal)
        self.size = {**self.cand, **self.goal}
        self.derived = {}
        for ab in abstractions:                       # ab = [base primitive, [value -> bucket]]
            base, table = ab[0], [int(x) for x in ab[1]]
            name = f"{base}~{'.'.join(map(str, table))}"
            if base in self.size and len(table) == self.size[base]:
                self.derived[name] = (base, np.asarray(table, dtype=np.intp))
                (self.cand if base in self.cand else self.goal)[name] = max(table) + 1
                self.size[name] = max(table) + 1

    def code(self, codes, p):
        if p in self.derived:
            base, table = self.derived[p]
            return table[codes[base]] if not np.isscalar(codes[base]) else int(table[codes[base]])
        return codes[p]


def grammar(schema, max_order=2):
    c, g = sorted(schema.cand), sorted(schema.goal)
    out = [(a,) for a in c]
    if max_order >= 2:
        out += [(a, b) for i, a in enumerate(c) for b in c[i + 1:]]
        out += [(a, b) for a in c for b in g]
    if max_order >= 3:
        out += [(a, b, d) for i, a in enumerate(c) for b in c[i + 1:] for d in g]
    return [s for s in out if _width(schema, s) <= 4096]


def _width(schema, spec):
    n = 1
    for p in spec:
        n *= schema.size[p]
    return n


class Model:
    """A conditional logit over observers: a candidate's score is the sum of each observer's weight for the value it
    sees; its cost is its bits under the softmax over the goal's candidates."""

    def __init__(self, schema, specs=(), weights=None, l2=1.0, eps=0.05, floor=0.5, events=0, chosen=None):
        self.schema = schema
        self.specs = [tuple(s) for s in specs]
        self.weights = {tuple(s): np.asarray(w, dtype=float) for s, w in (weights or {}).items()}
        for s in self.specs:
            self.weights.setdefault(s, np.zeros(_width(schema, s)))
        self.l2, self.eps, self.floor = float(l2), float(eps), float(floor)
        self.events = int(events)
        self.chosen = chosen or []

    def value(self, spec, codes, n):
        v = None
        for p in spec:
            x = self.schema.code(codes, p)
            x = np.full(n, x, dtype=np.intp) if np.isscalar(x) else x
            v = x if v is None else v * self.schema.size[p] + x
        return v

    def scores(self, codes, n):
        s = np.zeros(n)
        for spec in self.specs:
            s += self.weights[spec][self.value(spec, codes, n)]
        return s

    def costs(self, codes, ctx, n):
        if not self.specs:
            return np.full(n, max(self.floor, math.log2(n)))
        x = self.scores(codes, n)
        x = np.exp(x - x.max())
        p = (1.0 - self.eps) * x / x.sum() + self.eps / n
        return np.maximum(self.floor, -np.log2(p))

    def state(self):
        return {"specs": [list(s) for s in self.specs], "l2": self.l2, "eps": self.eps, "floor": self.floor,
                "events": self.events, "chosen": self.chosen,
                "weights": {"|".join(s): [round(float(x), 6) for x in self.weights[s]] for s in self.specs}}


def model(state, schema_spec, genome=None):
    """The search's model from a state (``schema_spec``: ``{"cand": {...}, "goal": {...}}``)."""
    g = genome or GENOME
    schema = Schema(schema_spec["cand"], schema_spec["goal"], g["observers"]["abstractions"])
    if not state:
        return Model(schema, eps=g["spending"]["eps"], floor=g["spending"]["floor"])
    w = {tuple(k.split("|")): v for k, v in state["weights"].items()}
    return Model(schema, specs=[tuple(s) for s in state["specs"]], weights=w, l2=state["l2"], eps=state["eps"],
                 floor=state["floor"], events=state["events"], chosen=state.get("chosen", []))


# ---- the record a model is fitted on --------------------------------------------------------------------------------
class Record:
    """Events, compressed: for each event the distinct value-rows of the candidate primitives on offer, how many
    candidates had each, which row was chosen, the goal primitives, the event's weight and its fold."""

    def __init__(self, schema, events, salt="", weights=None):
        cand = sorted(schema.cand)
        base = [p for p in cand if p not in schema.derived]
        rows, counts, ev, chosen, goal, fold = [], [], [], [], [], []
        start = 0
        for e, (codes, k, key) in enumerate(events):
            mat = np.stack([np.asarray(codes[p], dtype=np.int64) for p in base], axis=1)
            u, inv, cnt = np.unique(mat, axis=0, return_inverse=True, return_counts=True)
            inv = np.asarray(inv).reshape(-1)
            rows.append(u)
            counts.append(cnt)
            ev.append(np.full(len(u), e, dtype=np.intp))
            chosen.append(start + int(inv[k]))
            goal.append([int(codes[p]) for p in sorted(schema.goal) if p not in schema.derived])
            fold.append(int(hashlib.sha256((salt + key).encode()).hexdigest(), 16) % 2)
            start += len(u)
        self.schema = schema
        self.n = len(events)
        self.cand = {p: (np.concatenate([r[:, i] for r in rows]) if rows else np.zeros(0, dtype=np.int64))
                     for i, p in enumerate(base)}
        for name, (b, table) in schema.derived.items():
            if b in schema.cand:
                self.cand[name] = table[self.cand[b]]
        self.counts = np.concatenate(counts).astype(float) if counts else np.zeros(0)
        self.ev = np.concatenate(ev) if ev else np.zeros(0, dtype=np.intp)
        self.chosen = np.array(chosen, dtype=np.intp)
        gbase = [p for p in sorted(schema.goal) if p not in schema.derived]
        g = np.array(goal, dtype=np.int64).reshape(self.n, len(gbase))
        self.goal = {p: g[:, i] for i, p in enumerate(gbase)}
        for name, (b, table) in schema.derived.items():
            if b in schema.goal:
                self.goal[name] = table[self.goal[b]]
        self.fold = np.array(fold, dtype=np.intp)
        self.w = np.ones(self.n) if weights is None else np.asarray(weights, dtype=float)

    def value(self, spec):
        v = None
        for p in spec:
            x = self.cand[p] if p in self.schema.cand else self.goal[p][self.ev]
            v = x if v is None else v * self.schema.size[p] + x
        return v

    def subset(self, mask):
        return Sub(self, mask)


class Sub:
    def __init__(self, rec, mask):
        mask = np.asarray(mask, dtype=bool)
        keep = mask[rec.ev]
        self.rec, self.rows = rec, np.flatnonzero(keep)
        ev = rec.ev[self.rows]
        self.n = int(mask.sum())
        remap = np.cumsum(mask) - 1
        self.ev = remap[ev]
        self.counts = rec.counts[self.rows]
        pos = np.full(len(rec.ev), -1, dtype=np.intp)
        pos[self.rows] = np.arange(len(self.rows))
        self.chosen = pos[rec.chosen[mask]]
        self.w = rec.w[mask]
        self.unit = bool(np.all(self.w == 1.0))
        self.starts = np.flatnonzero(np.r_[True, self.ev[1:] != self.ev[:-1]]) if len(self.ev) else np.zeros(0, np.intp)
        self._val = {}

    def value(self, spec):
        v = self._val.get(spec)
        if v is None:
            v = self._val[spec] = self.rec.value(spec)[self.rows]
        return v


def _loglik(sub, s):
    m = np.maximum.reduceat(s, sub.starts)
    z = np.add.reduceat(sub.counts * np.exp(s - m[sub.ev]), sub.starts)
    logz = m + np.log(z)
    p = sub.counts * np.exp(s - logz[sub.ev])
    if sub.unit:
        return float(np.sum(s[sub.chosen] - logz)), p
    return float(np.sum(sub.w * (s[sub.chosen] - logz))), p * sub.w[sub.ev]


def _flat(sub, specs):
    schema = sub.rec.schema
    offs, idx, d = {}, [], 0
    for spec in specs:
        offs[spec] = d
        idx.append(sub.value(spec) + d)
        d += _width(schema, spec)
    return offs, (np.stack(idx, axis=1) if idx else np.zeros((len(sub.counts), 0), dtype=np.intp)), d


def _lbfgs(f, x0, iters=200, m=8, tol=1e-6):
    x = x0.copy()
    fx, g = f(x)
    S, Y = [], []
    for _ in range(iters):
        q = g.copy()
        al = []
        for s, y in reversed(list(zip(S, Y))):
            a = s.dot(q) / y.dot(s)
            al.append(a)
            q -= a * y
        if S:
            q *= S[-1].dot(Y[-1]) / Y[-1].dot(Y[-1])
        for (s, y), a in zip(zip(S, Y), reversed(al)):
            b = y.dot(q) / y.dot(s)
            q += (a - b) * s
        d = -q
        gd = g.dot(d)
        if gd >= 0:
            d, gd = -g, -g.dot(g)
        t = 1.0
        while True:
            xn = x + t * d
            fn, gn = f(xn)
            if fn <= fx + 1e-4 * t * gd or t < 1e-10:
                break
            t *= 0.5
        s, y = xn - x, gn - g
        if y.dot(s) > 1e-12:
            S.append(s)
            Y.append(y)
            if len(S) > m:
                S.pop(0)
                Y.pop(0)
        done = abs(fx - fn) <= tol * max(1.0, abs(fx))
        x, fx, g = xn, fn, gn
        if done:
            break
    return x


def _rare_levels(rec):
    """Give each choice set one vote, spread uniformly over its alternatives.

    Propose a single pair per primitive using exposure alone. No winner labels,
    category order or assumptions about a primitive's meaning enter the counts.
    """
    size = np.bincount(rec.ev, weights=rec.counts, minlength=rec.n)
    mass = rec.counts / size[rec.ev]
    pairs = {}
    for p, width in sorted(rec.schema.size.items()):
        if width < 3 or width > 4096 or p in rec.schema.derived:
            continue
        if p in rec.cand:
            exposure = np.bincount(rec.cand[p], weights=mass, minlength=width)
        else:
            exposure = np.bincount(rec.goal[p], minlength=width)
        seen = np.flatnonzero(exposure > 0)
        if len(seen) >= 3:
            a, b = sorted(seen, key=lambda i: (exposure[i], i))[:2]
            pairs[p] = (int(a), int(b))
    return pairs


def _tie(schema, spec, p, pair):
    """Redirect one level to its partner, keeping the other table axes intact."""
    a, b = pair
    stride = _width(schema, spec[spec.index(p) + 1:])
    index = np.arange(_width(schema, spec), dtype=np.intp)
    redirect = (index // stride) % schema.size[p] == a
    index[redirect] += (b - a) * stride
    return index


def fit(sub, specs, l2, offset=None, ties=None):
    specs = [tuple(s) for s in specs]
    offs, idx, d = _flat(sub, specs)
    # A tied cell has one free parameter and pays the penalty only once.
    # Expand it back into the original table for scoring and serialization.
    ties = ties or {}
    for j, spec in enumerate(specs):
        if spec in ties:
            idx[:, j] = offs[spec] + ties[spec][sub.value(spec)]
    base = np.zeros(len(sub.counts)) if offset is None else offset
    k = idx.shape[1]
    if sub.unit:
        chosen_w = np.bincount(idx[sub.chosen].ravel(), minlength=d)
    else:
        chosen_w = np.bincount(idx[sub.chosen].ravel(), weights=np.repeat(sub.w, k), minlength=d)

    def f(w):
        s = base + (w[idx].sum(axis=1) if k else 0.0)
        ll, p = _loglik(sub, s)
        g = np.bincount(idx.ravel(), weights=np.repeat(p, k), minlength=d) - chosen_w
        return -ll + 0.5 * l2 * w.dot(w), g + l2 * w

    w0 = np.zeros(d)
    w = _lbfgs(f, w0) if d else w0
    tables = {}
    for spec in specs:
        table = w[offs[spec]:offs[spec] + _width(sub.rec.schema, spec)]
        tables[spec] = table[ties[spec]] if spec in ties else table.copy()
    return tables


def score_rows(sub, weights):
    s = np.zeros(len(sub.counts))
    for spec, w in weights.items():
        s += w[sub.value(spec)]
    return s


def heldout(rec, specs, l2, ties=None):
    total = 0.0
    for f in (0, 1):
        tr, te = rec.subset(rec.fold != f), rec.subset(rec.fold == f)
        if tr.n == 0 or te.n == 0:
            continue
        w = fit(tr, specs, l2, ties=ties)
        total += _loglik(te, score_rows(te, w))[0]
    return total


def _context_split(rec, spec, route=None):
    """Split one goal level into two groups using only the availability of goals.

    Preserve the old table everywhere else. The child with the most support
    in its weakest branch across both folds is the sole proposal for this
    ordered pair of goal features. A missing split recovers the old table.
    """
    _, a, b = spec
    na, nb = rec.schema.size[a], rec.schema.size[b]
    key = rec.goal[a] * nb + rec.goal[b]
    support = []
    for f in (0, 1):
        count = np.bincount(key[rec.fold == f], minlength=na * nb).reshape(na, nb)
        support.append(np.minimum(count, count.sum(axis=1, keepdims=True) - count))
    balance = np.minimum(support[0], support[1]).ravel()
    cell = int(np.argmax(balance))
    index = np.arange(_width(rec.schema, spec), dtype=np.intp)
    parent = index // nb
    if route is not None:
        parent = route[parent]
    # Two slots per old cell suffice even if b has many levels.
    split = (index % (na * nb) == cell) & (balance[cell] > 0)
    return int(balance[cell]), parent * nb + split


def select(rec, start=(), l2=1.0, gain=2.0, max_specs=40, max_order=2):
    specs = [tuple(s) for s in start]
    folds = [(rec.subset(rec.fold != f), rec.subset(rec.fold == f)) for f in (0, 1)]
    folds = [(tr, te) for tr, te in folds if tr.n and te.n]
    chosen, ties = [], {}
    # The ordinary grammar never creates a table with two goal axes.
    # Rebuild its split on the current record when inherited from the guide.
    refined = [s for s in specs if len(s) == 3 and s[1] in rec.goal and s[2] in rec.goal]
    for spec in refined:
        ties[spec] = _context_split(rec, spec)[1]
    if not folds:
        return specs, chosen, ties
    pairs = _rare_levels(rec)

    def base():
        out = []
        for tr, te in folds:
            w = fit(tr, specs, l2, ties=ties) if specs else {}
            out.append((w, score_rows(tr, w), score_rows(te, w)))
        return out

    fitted = base()
    current = sum(_loglik(te, ste)[0] for (tr, te), (_, _, ste) in zip(folds, fitted))
    covered = {s[:2] for s in refined}
    space = [s for s in grammar(rec.schema, max_order) if s not in covered]
    def proposal(spec, tie=None):
        ll = 0.0
        for (tr, te), (_, s_tr, s_te) in zip(folds, fitted):
            w = fit(tr, [spec], l2, offset=s_tr, ties=tie)[spec]
            ll += _loglik(te, s_te + w[te.value(spec)])[0]
        return ll

    while len(specs) < max_specs:
        best, best_ll, best_tie = None, current, None
        shortlist = []
        for spec in space:
            if spec in specs:
                continue
            ll = proposal(spec)
            if any(p in pairs for p in spec):
                shortlist.append((ll, spec))
            if ll > best_ll:
                best, best_ll = spec, ll
        # At most four extra single-table fits per fold and selection round.
        # Give each shortlisted table a chance to pool one axis at a time.
        for _, spec in sorted(shortlist, key=lambda item: -item[0])[:2]:
            for p in [p for p in spec if p in pairs][:2]:
                route = _tie(rec.schema, spec, p, pairs[p])
                ll = proposal(spec, {spec: route})
                if ll > best_ll:
                    best, best_ll, best_tie = spec, ll, (p, route)
        if best is None or best_ll - current <= gain:
            break
        specs.append(best)
        if best_tie is not None:
            p, ties[best] = best_tie
        fitted = base()
        new = sum(_loglik(te, ste)[0] for (tr, te), (_, _, ste) in zip(folds, fitted))
        chosen.append({"add": "|".join(best), "heldout_gain_scored": round(best_ll - current, 3),
                       "heldout_after_refit": round(new, 3)})
        if best_tie is not None:
            chosen[-1]["pooled_levels"] = [p, list(pairs[p])]
        current = new

    # Refine at most one existing candidate-by-goal table. Limit screening
    # to eight conditional refits per fold and confirm just one joint refit.
    if not refined and max_order >= 2:
        schema = rec.schema
        parents = [s for s in specs if len(s) == 2 and s[0] in rec.cand and s[1] in rec.goal
                   and s[1] not in schema.derived and schema.size[s[1]] >= 2]
        goals = [p for p in sorted(rec.goal) if p not in schema.derived and schema.size[p] >= 2]
        best_ll, winner = current, None
        for old in parents[:8]:
            options = []
            for p in goals[:12]:
                spec = old + (p,)
                if p == old[1] or _width(schema, spec) > 4096:
                    continue
                support, route = _context_split(rec, spec, ties.get(old))
                if support >= 2:
                    options.append((support, spec, route))
            if not options:
                continue
            _, spec, route = max(options, key=lambda item: item[0])
            ll = 0.0
            for (tr, te), (w, s_tr, s_te) in zip(folds, fitted):
                offset = s_tr - w[old][tr.value(old)]
                table = fit(tr, [spec], l2, offset=offset, ties={spec: route})[spec]
                scores = s_te - w[old][te.value(old)] + table[te.value(spec)]
                ll += _loglik(te, scores)[0]
            if ll > best_ll:
                best_ll, winner = ll, (old, spec, route)
        if winner is not None and best_ll - current > gain:
            old, spec, route = winner
            trial = [spec if s == old else s for s in specs]
            routes = dict(ties)
            routes.pop(old, None)
            routes[spec] = route
            new = heldout(rec, trial, l2, routes)
            if new - current > gain:
                specs, ties = trial, routes
                chosen.append({"add": "|".join(spec), "replace": "|".join(old),
                               "heldout_gain_scored": round(best_ll - current, 3),
                               "heldout_after_refit": round(new, 3)})
    return specs, chosen, ties


# ---- the builder ----------------------------------------------------------------------------------------------------
def _events_and_weights(history, g, schema):
    """Keep the training window intact and replay missing choices from one earlier pass.

    Identify a choice by its theorem, goal and selected candidate's primitive values.
    Reordering the alternatives leaves this identity unchanged. Replay the original
    event with all its alternatives so the likelihood still uses a real choice set.
    """
    window = int(g["passes"])
    first = max(0, len(history) - window) if window > 0 else 0
    events, weights = [], []
    if first:
        cand = sorted(p for p in schema.cand if p not in schema.derived)
        goal = sorted(p for p in schema.goal if p not in schema.derived)

        def signature(codes, k, key):
            return (key, tuple(int(codes[p]) for p in goal), tuple(int(codes[p][k]) for p in cand))

        covered = {signature(codes, k, key) for ps in history[first:] for codes, k, key in ps["events"]}
        represented = {sig[0] for sig in covered}

    for j in range(max(0, first - 1), len(history)):
        ps = history[j]
        age = len(history) - 1 - j
        bits = {r["label"]: r.get("bits") for r in ps["rows"]}
        for codes, k, key in ps["events"]:
            w = float(g["decay"]) ** age
            if j < first:
                if w == 0.0:
                    continue
                sig = signature(codes, k, key)
                if sig in covered:
                    continue
                covered.add(sig)
                # Give an alternative to a current proof less weight than a lost proof.
                if key in represented:
                    w *= 0.5
            if g["weight"] == "bits" and bits.get(key):
                w *= 1.0 + math.log2(1.0 + float(bits[key]))
            events.append((codes, k, key))
            weights.append(w)
    return events, (None if all(w == 1.0 for w in weights) else weights)


def build(history, guide, schema_spec, genome=None):
    """The next model's state from the record (``history``: passes, oldest first) and the guide's state."""
    g = genome or GENOME
    schema = Schema(schema_spec["cand"], schema_spec["goal"], g["observers"]["abstractions"])
    start = [tuple(s) for s in (guide or {}).get("specs", [])] if g["observers"]["start"] == "guide" else []
    start = [s for s in start if all(p in schema.size for p in s)]
    events, weights = _events_and_weights(history, g["data"], schema)
    if not events or not schema.cand:
        return Model(schema, specs=start, eps=g["spending"]["eps"], floor=g["spending"]["floor"]).state()
    rec = Record(schema, events, salt=g["objective"]["fold_salt"], weights=weights)
    ob = g["observers"]
    specs, chosen, ties = select(rec, start=start, l2=g["objective"]["select_l2"], gain=ob["gain"],
                                 max_specs=ob["max_specs"], max_order=ob["max_order"])
    if not specs:
        return Model(schema, events=rec.n, chosen=chosen, eps=g["spending"]["eps"], floor=g["spending"]["floor"]).state()
    l2 = max(g["objective"]["l2_grid"], key=lambda lam: heldout(rec, specs, lam, ties))
    w = fit(rec.subset(np.ones(rec.n, dtype=bool)), specs, l2, ties=ties)
    return Model(schema, specs=specs, weights=w, l2=l2, events=rec.n, chosen=chosen,
                 eps=g["spending"]["eps"], floor=g["spending"]["floor"]).state()
