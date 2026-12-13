"""Design x with one more candidate primitive: whether the candidate is a step the system invented (Track A, attempt 4;
development; instruction 34).

Design x (``rsi6/learner/design_x.py``) orders a goal's candidates by observers, each a relation between the goal and a
candidate. No primitive sees where a candidate came from, so a lemma the system invented from its own proofs is, to
the model, one more statement of the library: the proofs that cite one cannot teach the next model to use invented
lemmas as such. In attempt 3 (``rsi6/results/lemma_invention_3_20261212/``) the model made from the generation with
lemmas cited them on the panel no more than the incumbent's model given the same lemmas (15 proofs against 16), and
the lemma choices of its record moved the weights of its other observers instead (it gained 9 panel theorems and lost
9 against the incumbent's model with the same lemmas).

This design adds one candidate primitive, ``inv``: 1 when the candidate is in the set of invented steps the search is
handed, 0 otherwise. It describes the candidate's provenance (made by the system from its own verified solutions, or
given), never its name, section or form, so it means the same in any form whose library can hold invented steps.
Everything else is design x's: the other primitives, the grammar's rule (one candidate primitive, two, or one with a
goal primitive: 11 + 55 + 44 = 110 observers), the improver (observers added one at a time while the held-out
likelihood of the system's own proofs rises by more than 2 nats, then the penalty), the model and the search. When no
event of a record has an invented candidate on offer, ``make`` is design x's ``make`` itself, so a chain without
invented steps is design x's chain exactly.
"""
from __future__ import annotations

import hashlib
import math

import numpy as np

from rsi6.learner import design_x as X
from rsi6.learner.design_w import FIT_NONE, _agree, skeleton
from rsi6.learner.typed import TypedXProver

CAND = {**X.CAND, "inv": 2}
GOAL = dict(X.GOAL)
SIZE = {**CAND, **GOAL}
INV = "inv"


def grammar() -> list:
    """Design x's rule over the eleven candidate primitives: one, two, or one with a goal primitive."""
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


def has_inv(spec) -> bool:
    return INV in spec


class XIModel(X.XModel):
    """Design x's conditional logit over observers that may hold ``inv``."""

    def __init__(self, specs=(), weights=None, l2: float = 1.0, eps: float = 0.05, floor: float = 0.5,
                 events: int = 0, chosen=None):
        self.specs = [tuple(s) for s in specs]
        self.weights = {tuple(s): np.asarray(w, dtype=float) for s, w in (weights or {}).items()}
        for s in self.specs:
            self.weights.setdefault(s, np.zeros(width(s)))
        self.l2, self.eps, self.floor = float(l2), float(eps), float(floor)
        self.events = int(events)
        self.chosen = chosen or []

    def value(self, spec, codes, n):
        v = None
        for p in spec:
            x = codes[p]
            x = np.full(n, x, dtype=np.intp) if np.isscalar(x) else x
            v = x if v is None else v * SIZE[p] + x
        return v

    def state(self) -> dict:
        st = super().state()
        st["primitives"] = "xi"
        return st


def load_model(st: dict) -> X.XModel:
    """A model from its state: design xi's if it was made with the primitive, design x's otherwise."""
    return (XIModel if st.get("primitives") == "xi" else X.XModel).from_state(st)


# ---- the record and the improver (design x's, over the eleven candidate primitives) -------------------------------
class Record(X.Record):
    def __init__(self, events):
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


def _flat(sub, specs):
    offs, idx, d = {}, [], 0
    for spec in specs:
        offs[spec] = d
        idx.append(sub.value(spec) + d)
        d += width(spec)
    return offs, (np.stack(idx, axis=1) if idx else np.zeros((len(sub.counts), 0), dtype=np.intp)), d


def fit(sub, specs, l2: float, offset=None, init=None) -> dict:
    """Design x's ``fit`` with this grammar's widths."""
    specs = [tuple(s) for s in specs]
    offs, idx, d = _flat(sub, specs)
    base = np.zeros(len(sub.counts)) if offset is None else offset
    chosen_idx = idx[sub.chosen].ravel()
    k = idx.shape[1]

    def f(w):
        s = base + (w[idx].sum(axis=1) if k else 0.0)
        ll, p = X._loglik(sub, s)
        g = np.bincount(idx.ravel(), weights=np.repeat(p, k), minlength=d) - np.bincount(chosen_idx, minlength=d)
        return -ll + 0.5 * l2 * w.dot(w), g + l2 * w

    w0 = np.zeros(d)
    if init:
        for spec in specs:
            if spec in init:
                w0[offs[spec]:offs[spec] + width(spec)] = init[spec]
    w = X._lbfgs(f, w0) if d else w0
    return {spec: w[offs[spec]:offs[spec] + width(spec)].copy() for spec in specs}


def heldout(rec: Record, specs, l2: float) -> float:
    total = 0.0
    for f in (0, 1):
        tr, te = rec.subset(rec.fold != f), rec.subset(rec.fold == f)
        if tr.n == 0 or te.n == 0:
            continue
        w = fit(tr, specs, l2)
        total += X._loglik(te, X.score_rows(te, w))[0]
    return total


def select(rec: Record, start=(), l2: float = 1.0, gain: float = 2.0, max_specs: int = 40, log=None):
    """Design x's ``select`` over this grammar."""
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
            out.append((w, X.score_rows(tr, w), X.score_rows(te, w)))
        return out

    fitted = base()
    current = sum(X._loglik(te, ste)[0] for (tr, te), (_, _, ste) in zip(folds, fitted))
    while len(specs) < max_specs:
        best, best_ll = None, current
        for spec in grammar():
            if spec in specs:
                continue
            ll = 0.0
            for (tr, te), (_, s_tr, s_te) in zip(folds, fitted):
                w = fit(tr, [spec], l2, offset=s_tr)[spec]
                ll += X._loglik(te, s_te + w[te.value(spec)])[0]
            if ll > best_ll:
                best, best_ll = spec, ll
        if best is None or best_ll - current <= gain:
            break
        specs.append(best)
        fitted = base()
        new = sum(X._loglik(te, ste)[0] for (tr, te), (_, _, ste) in zip(folds, fitted))
        chosen.append({"add": "|".join(best), "heldout_gain_scored": round(best_ll - current, 3),
                       "heldout_after_refit": round(new, 3)})
        if log:
            log(f"  + {'|'.join(best)}: held-out {current:.1f} -> {new:.1f} nats ({rec.n} events)")
        current = new
    return specs, chosen


def offers_invented(events) -> bool:
    """Whether any event of the record had an invented candidate on offer."""
    return any(INV in codes and np.any(np.asarray(codes[INV]) > 0) for codes, _, _ in events)


def make(events, start=(), l2_grid=(0.25, 1.0, 4.0), gain: float = 2.0, log=None) -> X.XModel:
    """The improver of design x over this grammar. A record in which no invented candidate was ever on offer gets
    design x's ``make`` itself (and so design x's model, byte for byte)."""
    if not events or not offers_invented(events):
        stripped = [({p: v for p, v in codes.items() if p != INV}, k, th) for codes, k, th in events]
        return X.make(stripped, start=start, l2_grid=l2_grid, gain=gain, log=log)
    rec = Record(events)
    specs, chosen = select(rec, start=start, l2=1.0, gain=gain, log=log)
    if not specs:
        return XIModel(events=rec.n, chosen=chosen)
    l2 = max(l2_grid, key=lambda lam: heldout(rec, specs, lam))
    w = fit(rec.subset(np.ones(rec.n, dtype=bool)), specs, l2)
    return XIModel(specs=specs, weights=w, l2=l2, events=rec.n, chosen=chosen)


# ---- the search ------------------------------------------------------------------------------------------------
class TypedXIProver(TypedXProver):
    """Design x's typed search with the primitive ``inv`` in every candidate's codes (1 for a member of ``invented``).
    With a model that holds no observer of ``inv`` it orders and spends exactly as design x's search does."""

    def __init__(self, db, library, model, invented=frozenset(), **kw):
        super().__init__(db, library, model, **kw)
        self.invented = frozenset(invented)
        self._inv = {}

    def _inv_codes(self, head, block) -> np.ndarray:
        v = self._inv.get(head)
        if v is None:
            v = self._inv[head] = np.array([1 if e.label in self.invented else 0 for e in block.cands], dtype=np.intp)
        return v

    def _ordered(self, g, S, ctx):
        # TypedXProver's bound on the cache, then XProver._ordered with ``inv`` added to the codes
        if len(self._cache) > self.CACHE_MAX:
            self._cache.clear()
        gs3 = skeleton(g, S, 3)
        key = (gs3, ctx)
        hit = self._cache.get(key)
        if hit is None:
            head = g[0] if isinstance(g, tuple) else None
            block = self._blocks.get(head)
            if block is None:
                block = self._blocks[head] = X._XBlock(self.library.candidates(head), None)
            n = len(block.cands)
            if n == 0:
                hit = self._cache[key] = (block.cands, [], [], None)
            elif not self.record and not self.model.specs:
                hit = self._cache[key] = (block.cands, [max(self.model.floor, math.log2(n))] * n, list(range(n)), None)
            else:
                gs2 = skeleton(g, S, 2)
                f2 = block.fit(gs2)
                f3 = np.full(n, X.FIT3_NONE, dtype=np.intp)
                ok = np.flatnonzero(f2 != FIT_NONE)
                for i in ok:
                    a3 = _agree(gs3, block.shape3[i]) if not block.bare[i] else 0
                    f3[i] = X.FIT3_NONE if a3 < 0 else min(a3, 6)
                graw = X._count(gs3)
                rarest = self._rarest(gs2)
                codes = {"fit2": f2, "fit3": f3, "hyps": block.hyps, "new": block.new, "age": block.age,
                         "rare": np.zeros(n, dtype=np.intp) if rarest is None else block.has(rarest),
                         "csize": block.csize, "dsize": np.clip(block.csize_raw - graw, -3, 3) + 3,
                         "hsize": block.hsize, "same": block.same, INV: self._inv_codes(head, block),
                         "slot": X.slot_code(ctx), "depth": min(ctx[1], GOAL["depth"] - 1),
                         "gopen": int(X._has_open(gs2)), "gsize": min(graw, GOAL["gsize"] - 1)}
                cost = self.model.costs(codes, ctx, n)
                order = np.lexsort((np.arange(n), cost))
                hit = self._cache[key] = (block.cands, cost[order].tolist(), order.tolist(), codes)
        return hit
