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
    "data": {"decay": 0.5, "passes": 1, "weight": "none"},
    "objective": {"fold_salt": "", "l2_grid": [0.25, 1.0, 4.0], "select_l2": 4.0},
    "observers": {"abstractions": [["depth", [0, 1, 2, 3, 3]]], "gain": 0.5, "max_order": 2, "max_specs": 40, "start": "guide"},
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


def _level_pairs(schema, specs, offs, pilot):
    """Pair levels with similar fitted effects across all settings of an observer's other axes."""
    left, right, strength = [], [], []
    for spec in specs:
        shape = tuple(schema.size[p] for p in spec)
        table = pilot[spec].reshape(shape)
        cells = np.arange(table.size, dtype=np.intp).reshape(shape) + offs[spec]
        for axis, levels in enumerate(shape):
            if not 3 <= levels <= 16:
                continue
            rows = np.moveaxis(table, axis, 0).reshape(levels, -1)
            idx = np.moveaxis(cells, axis, 0).reshape(levels, -1)
            # Similarity rewards agreement in both magnitude and direction. Unseen levels score zero.
            gram = rows.dot(rows.T)
            norm = np.diag(gram)
            similarity = 2.0 * gram / (norm[:, None] + norm[None, :] + 1e-12)
            np.fill_diagonal(similarity, 0.0)
            nearest = np.argmax(similarity, axis=1)
            for i, j in enumerate(nearest):
                if i < j and nearest[j] == i and similarity[i, j] > 0.0:
                    left.append(idx[i])
                    right.append(idx[j])
                    strength.append(np.full(idx.shape[1], 2.0 * similarity[i, j] / len(spec)))
    if not left:
        return None
    return np.concatenate(left), np.concatenate(right), np.concatenate(strength)


def fit(sub, specs, l2, offset=None, pilot=None):
    specs = [tuple(s) for s in specs]
    offs, idx, d = _flat(sub, specs)
    pairs = _level_pairs(sub.rec.schema, specs, offs, pilot) if pilot else None
    if pilot and pairs is None:
        return pilot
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
        loss = -ll + 0.5 * l2 * w.dot(w)
        grad = g + l2 * w
        if pairs is not None:
            a, b, strength = pairs
            delta = w[a] - w[b]
            pull = l2 * strength * delta
            loss += 0.5 * delta.dot(pull)
            grad += np.bincount(a, weights=pull, minlength=d) - np.bincount(b, weights=pull, minlength=d)
        return loss, grad

    w0 = np.concatenate([pilot[s] for s in specs]) if pilot else np.zeros(d)
    w = _lbfgs(f, w0) if d else w0
    return {spec: w[offs[spec]:offs[spec] + _width(sub.rec.schema, spec)].copy() for spec in specs}


def score_rows(sub, weights):
    s = np.zeros(len(sub.counts))
    for spec, w in weights.items():
        s += w[sub.value(spec)]
    return s


def _final_fit(rec, specs, grid, gain):
    """Compare the shared and plain fits at the best scalar penalty. Learn pairs inside each training fold."""
    trials = []
    folds = []
    for f in (0, 1):
        tr, te = rec.subset(rec.fold != f), rec.subset(rec.fold == f)
        if tr.n and te.n:
            folds.append((tr, te))
    for lam in grid:
        pilots = [fit(tr, specs, lam) for tr, te in folds]
        ll = sum(_loglik(te, score_rows(te, w))[0] for (tr, te), w in zip(folds, pilots))
        trials.append((ll, lam, pilots))
    base_ll, l2, pilots = max(trials, key=lambda trial: trial[0])
    shared_ll = 0.0
    for (tr, te), w in zip(folds, pilots):
        shared = fit(tr, specs, l2, pilot=w)
        shared_ll += _loglik(te, score_rows(te, shared))[0]
    full = rec.subset(np.ones(rec.n, dtype=bool))
    weights = fit(full, specs, l2)
    if folds and shared_ll - base_ll > gain:
        weights = fit(full, specs, l2, pilot=weights)
    return l2, weights


def select(rec, start=(), l2=1.0, gain=2.0, max_specs=40, max_order=2):
    specs = [tuple(s) for s in start]
    folds = [(rec.subset(rec.fold != f), rec.subset(rec.fold == f)) for f in (0, 1)]
    folds = [(tr, te) for tr, te in folds if tr.n and te.n]
    chosen = []
    if not folds:
        return specs, chosen

    def base():
        out = []
        for tr, te in folds:
            w = fit(tr, specs, l2) if specs else {}
            out.append((w, score_rows(tr, w), score_rows(te, w)))
        return out

    fitted = base()
    current = sum(_loglik(te, ste)[0] for (tr, te), (_, _, ste) in zip(folds, fitted))
    space = grammar(rec.schema, max_order)
    while len(specs) < max_specs:
        best, best_ll = None, current
        for spec in space:
            if spec in specs:
                continue
            ll = 0.0
            for (tr, te), (_, s_tr, s_te) in zip(folds, fitted):
                w = fit(tr, [spec], l2, offset=s_tr)[spec]
                ll += _loglik(te, s_te + w[te.value(spec)])[0]
            if ll > best_ll:
                best, best_ll = spec, ll
        if best is None or best_ll - current <= gain:
            break
        specs.append(best)
        fitted = base()
        new = sum(_loglik(te, ste)[0] for (tr, te), (_, _, ste) in zip(folds, fitted))
        chosen.append({"add": "|".join(best), "heldout_gain_scored": round(best_ll - current, 3),
                       "heldout_after_refit": round(new, 3)})
        current = new
    return specs, chosen


# ---- the builder ----------------------------------------------------------------------------------------------------
def _events_and_weights(history, g):
    """Which records become training data, and their weights: the last ``passes`` passes (0: all), oldest first, an
    event of a pass ``age`` passes old weighted ``decay ** age`` (times ``1 + log2(1 + bits)`` of its proof if
    ``weight`` is ``"bits"``)."""
    passes = list(history[-int(g["passes"]):]) if g["passes"] > 0 else list(history)
    events, weights = [], []
    n = len(passes)
    for j, ps in enumerate(passes):
        age = n - 1 - j
        bits = {r["label"]: r.get("bits") for r in ps["rows"]}
        for codes, k, key in ps["events"]:
            w = float(g["decay"]) ** age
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
    events, weights = _events_and_weights(history, g["data"])
    if not events or not schema.cand:
        return Model(schema, specs=start, eps=g["spending"]["eps"], floor=g["spending"]["floor"]).state()
    rec = Record(schema, events, salt=g["objective"]["fold_salt"], weights=weights)
    ob = g["observers"]
    specs, chosen = select(rec, start=start, l2=g["objective"]["select_l2"], gain=ob["gain"],
                           max_specs=ob["max_specs"], max_order=ob["max_order"])
    if not specs:
        return Model(schema, events=rec.n, chosen=chosen, eps=g["spending"]["eps"], floor=g["spending"]["floor"]).state()
    l2, w = _final_fit(rec, specs, g["objective"]["l2_grid"], ob["gain"])
    return Model(schema, specs=specs, weights=w, l2=l2, events=rec.n, chosen=chosen,
                 eps=g["spending"]["eps"], floor=g["spending"]["floor"]).state()
