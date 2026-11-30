"""Design x: observers the search chooses for itself, by what its own proofs make likely (development; 2026-11-29).

Design w (``rsi6/learner/design_w.py``) orders the candidates of a goal by six observers, each a
relation between the goal and a candidate, counted over the search's own accepted proofs; their
consensus is a product with a weight its designer set. Learned on one section, it carries to
sections with connectives it never saw. A second generation of it adds almost nothing: what the
six tables can hold is known after one pass (``rsi6/results/design_w_20261129/README.md``).

Design x changes what is learned and who decides its form.

**Primitives.** Relations between a goal and a candidate, never the name of an assertion, a
constructor or a section. Ten are properties of the candidate *relative to the goal or to the
other candidates*: how far its conclusion's shape agrees with the goal's (at two depths), how many
hypotheses it has, how many variables it leaves open, how recent it is among those on offer,
whether it contains the goal's rarest constructor, the size of its conclusion, that size against
the goal's, whether its hypotheses are smaller than its conclusion, whether one of them has its
conclusion's shape. Four describe the goal: its place in the proof, its depth, whether it has
open variables, its size.

**Observers.** An observer is one candidate primitive, or a pair: two candidate primitives, or a
candidate primitive and a goal primitive. That is the grammar: 10 + 45 + 40 = 95 observers.

**The model.** A conditional logit: a candidate's score is the sum, over the observers in the
model, of a weight for the value the observer sees on it; the probability of a candidate is its
softmax over the candidates of the goal. The weights maximise the likelihood of the choices the
accepted proofs made, with an L2 penalty. Names never enter it, so it applies to a section whose
connectives it never saw.

**Which observers (the step this design adds).** The model's form is chosen by the system from its
own record, not by its designer: starting from the observers it was handed, it adds, one at a
time, the observer of the grammar that most raises the likelihood of its own proofs *held out* (two
folds, by theorem), while that gain is above a threshold; then it chooses the strength of the
penalty the same way. More proofs, and proofs of harder theorems, can carry more observers; a
search that proves more can therefore choose a richer model, which is the route by which one
generation could be better at making the next.

**The search.** Design w's: a candidate costs its bits under the model, a proof may cost up to a
bound, the bound grows one bit at a time; candidates are tried cheapest first. A model with no
observers gives every candidate of a goal the same cost.

Units are the prover's: one for every attempt to unify a goal with a candidate. Every proof is
decided by the kernel's checker; the search and the model are not trusted.
"""
from __future__ import annotations

import hashlib
import math

import numpy as np

from rsi6.kernel.problem import BudgetExhausted, Meter
from rsi6.learner.design_w import (FIT_NONE, GuidedProver, _agree, _Block, _constructors, _shape_constructors,
                                   _variables, skeleton)
from rsi6.learner.prover import _rename, _size, _unify, _walk

# ---- primitives ------------------------------------------------------------------------------------------------
CAND = {"fit2": 6, "fit3": 8, "hyps": 4, "new": 3, "age": 7, "rare": 3, "csize": 7, "dsize": 7, "hsize": 4,
        "same": 2}
GOAL = {"slot": 14, "depth": 5, "gopen": 2, "gsize": 6}
SIZE = {**CAND, **GOAL}
FIT3_NONE = 7


def grammar() -> list:
    """Every observer the model may contain: one candidate primitive, two, or one with a goal primitive."""
    c, g = sorted(CAND), sorted(GOAL)
    out = [(a,) for a in c]
    out += [(a, b) for i, a in enumerate(c) for b in c[i + 1:]]
    out += [(a, b) for a in c for b in g]
    return out


def width(spec) -> int:
    n = 1
    for p in spec:
        n *= SIZE[p]
    return n


def _count(sk) -> int:
    """Constructors in a shape (``*`` and ``?`` are not)."""
    if isinstance(sk, tuple):
        return 1 + sum(_count(c) for c in sk[1:])
    return 0 if sk in ("*", "?") else 1


def _tree_size(t) -> int:
    if isinstance(t, tuple):
        return 1 + sum(_tree_size(c) for c in t[1:])
    return 0


def _has_open(sk) -> bool:
    if isinstance(sk, tuple):
        return any(_has_open(c) for c in sk[1:])
    return sk == "?"


def slot_code(ctx) -> int:
    """^h (the root of a theorem with hypotheses) 0, ^c (one without) 1, a hypothesis j of an assertion with
    ``place`` hypotheses (capped at 3) 2 + 3 * place + j."""
    s = ctx[0]
    if s == "^h":
        return 0
    if s == "^c":
        return 1
    place, j = s
    return 2 + 3 * min(place, 3) + min(j, 2) if place > 0 else 2


# ---- the model -------------------------------------------------------------------------------------------------
class XModel:
    """A conditional logit over the observers ``specs``; ``weights`` maps each observer to its vector."""

    def __init__(self, specs=(), weights=None, l2: float = 1.0, eps: float = 0.05, floor: float = 0.5,
                 events: int = 0, chosen=None):
        self.specs = [tuple(s) for s in specs]
        self.weights = {tuple(s): np.asarray(w, dtype=float) for s, w in (weights or {}).items()}
        for s in self.specs:
            self.weights.setdefault(s, np.zeros(width(s)))
        self.l2, self.eps, self.floor = float(l2), float(eps), float(floor)
        self.events = int(events)
        self.chosen = chosen or []          # what the selection did, in order (for the record)

    @property
    def use(self):
        return tuple(self.specs)

    def value(self, spec, codes, n):
        v = None
        for p in spec:
            x = codes[p]
            x = np.full(n, x, dtype=np.intp) if np.isscalar(x) else x
            v = x if v is None else v * SIZE[p] + x
        return v

    def scores(self, codes, n) -> np.ndarray:
        s = np.zeros(n)
        for spec in self.specs:
            s += self.weights[spec][self.value(spec, codes, n)]
        return s

    def costs(self, codes, ctx, n: int) -> np.ndarray:
        if not self.specs:
            return np.full(n, max(self.floor, math.log2(n)))
        x = self.scores(codes, n)
        x = np.exp(x - x.max())
        p = (1.0 - self.eps) * x / x.sum() + self.eps / n
        return np.maximum(self.floor, -np.log2(p))

    def state(self) -> dict:
        return {"specs": [list(s) for s in self.specs], "l2": self.l2, "eps": self.eps, "floor": self.floor,
                "events": self.events, "chosen": self.chosen,
                "weights": {"|".join(s): [round(float(x), 6) for x in self.weights[s]] for s in self.specs}}

    @classmethod
    def from_state(cls, st: dict) -> "XModel":
        w = {tuple(k.split("|")): v for k, v in st["weights"].items()}
        return cls(specs=[tuple(s) for s in st["specs"]], weights=w, l2=st["l2"], eps=st["eps"],
                   floor=st["floor"], events=st["events"], chosen=st.get("chosen", []))


# ---- the record a model is fitted on ---------------------------------------------------------------------------
class Record:
    """Events of accepted proofs, compressed: for every event the distinct value-rows of the candidate primitives
    on offer, how many candidates had each, which row the proof used, the goal primitives, and the theorem."""

    def __init__(self, events):
        """``events``: (codes, k, theorem) with ``codes`` the primitives of every candidate on offer."""
        cand = sorted(CAND)
        rows, counts, ev, chosen, goal, fold = [], [], [], [], [], []
        start = 0
        for e, (codes, k, theorem) in enumerate(events):
            mat = np.stack([np.asarray(codes[p], dtype=np.int64) for p in cand], axis=1)
            u, inv, cnt = np.unique(mat, axis=0, return_inverse=True, return_counts=True)
            inv = np.asarray(inv).reshape(-1)
            rows.append(u)
            counts.append(cnt)
            ev.append(np.full(len(u), e, dtype=np.intp))
            chosen.append(start + int(inv[k]))
            goal.append([int(codes[g]) for g in sorted(GOAL)])
            fold.append(int(hashlib.sha256(theorem.encode()).hexdigest(), 16) % 2)
            start += len(u)
        self.n = len(events)
        self.cand = {p: (np.concatenate([r[:, i] for r in rows]) if rows else np.zeros(0, dtype=np.int64))
                     for i, p in enumerate(cand)}
        self.counts = np.concatenate(counts).astype(float) if counts else np.zeros(0)
        self.ev = np.concatenate(ev) if ev else np.zeros(0, dtype=np.intp)
        self.chosen = np.array(chosen, dtype=np.intp)
        g = np.array(goal, dtype=np.int64).reshape(-1, len(GOAL))
        self.goal = {p: g[:, i] for i, p in enumerate(sorted(GOAL))}
        self.fold = np.array(fold, dtype=np.intp)
        self.starts = np.flatnonzero(np.r_[True, self.ev[1:] != self.ev[:-1]]) if len(self.ev) else np.zeros(0, np.intp)

    def value(self, spec) -> np.ndarray:
        v = None
        for p in spec:
            x = self.cand[p] if p in CAND else self.goal[p][self.ev]
            v = x if v is None else v * SIZE[p] + x
        return v

    def subset(self, events_mask) -> "Sub":
        return Sub(self, events_mask)


class Sub:
    """The events of a record selected by a mask, with their rows."""

    def __init__(self, rec: Record, mask):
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
        self.starts = np.flatnonzero(np.r_[True, self.ev[1:] != self.ev[:-1]]) if len(self.ev) else np.zeros(0, np.intp)
        self._val = {}

    def value(self, spec):
        v = self._val.get(spec)
        if v is None:
            v = self._val[spec] = self.rec.value(spec)[self.rows]
        return v


def _loglik(sub: Sub, s: np.ndarray):
    """Log-likelihood of the used rows under scores ``s`` (one per row), and each row's probability."""
    m = np.maximum.reduceat(s, sub.starts)
    z = np.add.reduceat(sub.counts * np.exp(s - m[sub.ev]), sub.starts)
    logz = m + np.log(z)
    p = sub.counts * np.exp(s - logz[sub.ev])
    return float(np.sum(s[sub.chosen] - logz)), p


def _flat(sub: Sub, specs):
    offs, idx, d = {}, [], 0
    for spec in specs:
        offs[spec] = d
        idx.append(sub.value(spec) + d)
        d += width(spec)
    return offs, (np.stack(idx, axis=1) if idx else np.zeros((len(sub.counts), 0), dtype=np.intp)), d


def _lbfgs(f, x0, iters: int = 200, m: int = 8, tol: float = 1e-6):
    """Minimise ``f`` (returns value, gradient) from ``x0``: limited-memory BFGS with a backtracking line search."""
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


def fit(sub: Sub, specs, l2: float, offset=None, init=None) -> dict:
    """Weights of ``specs`` maximising the likelihood of ``sub`` minus ``l2``/2 times their squared norm; ``offset``
    (one score per row) is held fixed."""
    specs = [tuple(s) for s in specs]
    offs, idx, d = _flat(sub, specs)
    base = np.zeros(len(sub.counts)) if offset is None else offset
    chosen_idx = idx[sub.chosen].ravel()
    k = idx.shape[1]

    def f(w):
        s = base + (w[idx].sum(axis=1) if k else 0.0)
        ll, p = _loglik(sub, s)
        g = np.bincount(idx.ravel(), weights=np.repeat(p, k), minlength=d) - np.bincount(chosen_idx, minlength=d)
        return -ll + 0.5 * l2 * w.dot(w), g + l2 * w

    w0 = np.zeros(d)
    if init:
        for spec in specs:
            if spec in init:
                w0[offs[spec]:offs[spec] + width(spec)] = init[spec]
    w = _lbfgs(f, w0) if d else w0
    return {spec: w[offs[spec]:offs[spec] + width(spec)].copy() for spec in specs}


def score_rows(sub: Sub, weights: dict) -> np.ndarray:
    s = np.zeros(len(sub.counts))
    for spec, w in weights.items():
        s += w[sub.value(spec)]
    return s


def heldout(rec: Record, specs, l2: float) -> float:
    """Log-likelihood of each fold under weights fitted on the other, summed."""
    total = 0.0
    for f in (0, 1):
        tr, te = rec.subset(rec.fold != f), rec.subset(rec.fold == f)
        if tr.n == 0 or te.n == 0:
            continue
        w = fit(tr, specs, l2)
        total += _loglik(te, score_rows(te, w))[0]
    return total


def select(rec: Record, start=(), l2: float = 1.0, gain: float = 2.0, max_specs: int = 40, log=None):
    """The observers of the grammar the record supports: from ``start``, add the one whose addition most raises
    the held-out log-likelihood, while the rise is above ``gain`` nats. Each addition is scored with the
    weights already chosen held fixed (fitted on the training fold), then all weights are fitted again."""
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
    while len(specs) < max_specs:
        best, best_ll = None, current
        for spec in grammar():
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
        if log:
            log(f"  + {'|'.join(best)}: held-out {current:.1f} -> {new:.1f} nats ({rec.n} events)")
        current = new
    return specs, chosen


def make(events, start=(), l2_grid=(0.25, 1.0, 4.0), gain: float = 2.0, log=None) -> XModel:
    """The improver of design x: a model made from ``events`` (codes, k, theorem) of accepted proofs."""
    if not events:
        return XModel(specs=list(start))
    rec = Record(events)
    specs, chosen = select(rec, start=start, l2=1.0, gain=gain, log=log)
    if not specs:
        return XModel(events=rec.n, chosen=chosen)
    l2 = max(l2_grid, key=lambda lam: heldout(rec, specs, lam))
    w = fit(rec.subset(np.ones(rec.n, dtype=bool)), specs, l2)
    return XModel(specs=specs, weights=w, l2=l2, events=rec.n, chosen=chosen)


# ---- the search ------------------------------------------------------------------------------------------------
class _XBlock(_Block):
    __slots__ = ("csize", "csize_raw", "hsize", "same", "shape3")

    def __init__(self, cands, model):
        super().__init__(cands, _Statics())
        n = len(cands)
        csize_raw, hsize, same, shape3 = np.zeros(n, dtype=np.intp), np.zeros(n, dtype=np.intp), np.zeros(n, dtype=np.intp), []
        for i, e in enumerate(cands):
            sk3 = skeleton(e.concl, {}, 3)
            shape3.append(sk3)
            csize_raw[i] = _count(sk3)
            cs = _tree_size(e.concl)
            if e.hyps:
                hs = max(_tree_size(h) for h in e.hyps)
                hsize[i] = 1 if hs < cs else (2 if hs == cs else 3)
                sk2 = skeleton(e.concl, {}, 2)
                same[i] = int(any(skeleton(h, {}, 2) == sk2 for h in e.hyps))
        self.csize_raw, self.csize = csize_raw, np.minimum(csize_raw, CAND["csize"] - 1)
        self.hsize, self.same, self.shape3 = hsize, same, shape3


class _Statics:
    """What design w's block needs from a model: an assertion's static description (no learning)."""
    _cache = {}

    def static(self, e):
        st = self._cache.get(e.label)
        if st is None:
            hv = set()
            for h in e.hyps:
                _variables(h, hv)
            st = self._cache[e.label] = (skeleton(e.concl, {}, 2), min(len(e.hyps), 3),
                                         min(len(hv - _variables(e.concl, set())), 2),
                                         frozenset(_constructors(e.concl, set())))
        return st


class XProver(GuidedProver):
    """The search of design w with the primitives of design x and a model of design x."""

    def __init__(self, db, library, model: XModel, step: float = 1.0, max_bits: float = 400.0, record: bool = True):
        super().__init__(db, library, model, step=step, max_bits=max_bits, record=record)
        self._statics = _Statics()

    def prove(self, label: str, meter: Meter):
        db = self.db
        a = db.assertions[label]
        try:
            goal = db.parse("wff", a.stmt[1:])
            hyps = [(h, db.parse("wff", st[1:])) for h, _, st in a.essentials]
        except Exception:
            return None
        filler = next((v for _, tc, v in a.floats if tc == "wff"), "ph")
        state = {"S": {}, "trail": [], "fresh": [0], "rem": 0.0}
        ctx = ("^h" if hyps else "^c", 0)
        self.events, self.bits = None, None
        bound = self.step
        while bound <= self.max_bits:
            root = [None, None, None, None, None]
            state["rem"] = bound
            try:
                for _ in self._search([(goal, root, ctx)], hyps, state, meter):
                    self.events, self.bits = self._events(root), bound - state["rem"]
                    return self._emit(root, state["S"], a, filler)
            except BudgetExhausted:
                return None
            bound += self.step
        return None

    def _rarest(self, gs):
        if self._freq is None:
            freq = self._freq = {}
            for e in self.library.entries.values():
                for c in self._statics.static(e)[3]:
                    freq[c] = freq.get(c, 0) + 1
        seen = _shape_constructors(gs, set())
        if len(seen) < 2:
            return None
        return min(sorted(seen), key=lambda c: self._freq.get(c, 0))

    def _ordered(self, g, S, ctx):
        gs3 = skeleton(g, S, 3)
        key = (gs3, ctx)
        hit = self._cache.get(key)
        if hit is None:
            head = g[0] if isinstance(g, tuple) else None
            block = self._blocks.get(head)
            if block is None:
                block = self._blocks[head] = _XBlock(self.library.candidates(head), None)
            n = len(block.cands)
            if n == 0:
                hit = self._cache[key] = (block.cands, [], [], None)
            elif not self.record and not self.model.specs:
                hit = self._cache[key] = (block.cands, [max(self.model.floor, math.log2(n))] * n, list(range(n)), None)
            else:
                gs2 = skeleton(g, S, 2)
                f2 = block.fit(gs2)
                f3 = np.full(n, FIT3_NONE, dtype=np.intp)
                ok = np.flatnonzero(f2 != FIT_NONE)
                for i in ok:
                    a3 = _agree(gs3, block.shape3[i]) if not block.bare[i] else 0
                    f3[i] = FIT3_NONE if a3 < 0 else min(a3, 6)
                graw = _count(gs3)
                rarest = self._rarest(gs2)
                codes = {"fit2": f2, "fit3": f3, "hyps": block.hyps, "new": block.new, "age": block.age,
                         "rare": np.zeros(n, dtype=np.intp) if rarest is None else block.has(rarest),
                         "csize": block.csize, "dsize": np.clip(block.csize_raw - graw, -3, 3) + 3,
                         "hsize": block.hsize, "same": block.same,
                         "slot": slot_code(ctx), "depth": min(ctx[1], GOAL["depth"] - 1),
                         "gopen": int(_has_open(gs2)), "gsize": min(graw, GOAL["gsize"] - 1)}
                cost = self.model.costs(codes, ctx, n)
                order = np.lexsort((np.arange(n), cost))
                hit = self._cache[key] = (block.cands, cost[order].tolist(), order.tolist(), codes)
        return hit

    def _search(self, goals, hyps, state, meter):
        if not goals:
            yield True
            return
        S, trail = state["S"], state["trail"]
        best, best_size = 0, -1
        for k, (g, _, _) in enumerate(goals):
            sz = _size(g, S)
            if sz > best_size:
                best, best_size = k, sz
        g, node, ctx = goals[best]
        rest = goals[:best] + goals[best + 1:]
        g = _walk(g, S)
        if isinstance(g, int):
            meter.charge(1)
            if hyps:
                mark = len(trail)
                if _unify(g, hyps[0][1], S, trail):
                    node[:] = ["hyp", hyps[0][0], None, None, None]
                    yield from self._search(rest, hyps, state, meter)
                self._undo(state, mark)
                return
            for e in self.library.closed[:1]:
                mark = len(trail)
                ren = {}
                for v in e.vars:
                    state["fresh"][0] += 1
                    ren[v] = state["fresh"][0]
                if _unify(g, _rename(e.concl, ren), S, trail):
                    node[:] = ["app", e.label, ren, [], None]
                    yield from self._search(rest, hyps, state, meter)
                self._undo(state, mark)
            return
        for h, ht in hyps:
            meter.charge(1)
            mark = len(trail)
            if _unify(g, ht, S, trail):
                node[:] = ["hyp", h, None, None, None]
                yield from self._search(rest, hyps, state, meter)
            self._undo(state, mark)
        cands, costs, order, codes = self._ordered(g, S, ctx)
        for cost, k in zip(costs, order):
            if cost > state["rem"]:
                break
            e = cands[k]
            meter.charge(1)
            mark = len(trail)
            ren = {}
            for v in e.vars:
                state["fresh"][0] += 1
                ren[v] = state["fresh"][0]
            if _unify(g, _rename(e.concl, ren), S, trail):
                children = [[None, None, None, None, None] for _ in e.hyps]
                node[:] = ["app", e.label, ren, children, (codes, k) if codes is not None else None]
                place = min(len(e.hyps), 3)
                new = [(_rename(ht, ren), c, ((place, j), ctx[1] + 1)) for j, (ht, c) in enumerate(zip(e.hyps, children))]
                state["rem"] -= cost
                yield from self._search(rest + new, hyps, state, meter)
                state["rem"] += cost
            self._undo(state, mark)
