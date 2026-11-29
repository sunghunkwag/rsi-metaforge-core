"""Design w: observers of the search's own proofs, and a search bounded by what they expect (development; 2026-11-29).

The search of the proof form (``rsi6/learner/prover.py``) tries the candidates of a goal in a fixed
order, written by its designer, and is bounded by the depth of a proof. Design w changes both, and
what replaces the fixed order is learned by the search from its own accepted proofs.

**Observers.** Every time an accepted proof closes a goal with an assertion of the library, that is
one *event*: the goal, its place in the proof, every candidate that was on offer, and the one the
proof used. An observer sees one relation between the goal and a candidate, never the name of an
assertion or of a section, and keeps two counts for every value of its relation: how often a
candidate with that value was offered, and how often it was the one used.

* ``fit``: how far the shape of the candidate's conclusion agrees with the shape of the goal.
* ``hyps``: how many hypotheses the candidate has.
* ``new``: how many variables of its hypotheses are not in its conclusion (what it leaves open).
* ``age``: how recent the candidate is among those on offer.
* ``slot``: its number of hypotheses, given the goal's place in the proof (the root, or which
  hypothesis of an assertion with how many hypotheses).
* ``rare``: whether its conclusion contains the constructor of the goal that fewest conclusions of
  the library contain.

**Consensus.** Each observer gives a likelihood ratio, used against offered; their weighted product
is a distribution over the candidates of the goal, mixed with the uniform one. Nothing is fitted:
the model is the counts, and it is updated after every accepted proof.

**The search.** A candidate costs the bits the consensus gives it (``-log2`` of its probability); a
proof may cost up to a bound, the sum over everything it applies; the bound grows by one bit at a
time until the meter ends. Candidates are tried cheapest first. A model that has seen nothing gives
every candidate of a goal the same cost: that is the control, the same search with nothing learned.

Units are the prover's: one for every attempt to unify a goal with a candidate. Every proof is
decided by the kernel's checker; the search and the model are not trusted.
"""
from __future__ import annotations

import ast
import math

import numpy as np

from rsi6.kernel.problem import BudgetExhausted, Meter
from rsi6.learner.prover import Prover, _rename, _resolve, _size, _unify, _walk

OBSERVERS = ("fit", "hyps", "new", "age", "slot", "rare")
SIZES = {"fit": 6, "hyps": 4, "new": 3, "age": 7, "slot": 4, "rare": 3}
FIT_NONE = 5                                   # the shapes cannot agree


def skeleton(t, S, depth: int):
    """The shape of a tree to ``depth``: constructor labels; ``*`` a variable of the statement, ``?`` an open one."""
    t = _walk(t, S)
    if isinstance(t, int):
        return "?"
    if isinstance(t, str):
        return "*"
    if depth == 0:
        return t[0]
    return (t[0],) + tuple(skeleton(c, S, depth - 1) for c in t[1:])


def fit(gs, cs) -> int:
    """How far the shape ``cs`` of a candidate's conclusion agrees with the shape ``gs`` of a goal: the number
    of constructors that agree, capped at 4 (0 for a conclusion that is a bare variable), or ``FIT_NONE`` when a
    constructor differs or a variable of the theorem would have to be replaced by a constructor."""
    n = _agree(gs, cs)
    return FIT_NONE if n < 0 else min(n, 4)


def _constructors(t, out: set) -> set:
    if isinstance(t, tuple):
        out.add(t[0])
        for c in t[1:]:
            _constructors(c, out)
    return out


def _variables(t, out: set) -> set:
    if isinstance(t, str):
        out.add(t)
    elif isinstance(t, tuple):
        for c in t[1:]:
            _variables(c, out)
    return out


def _shape_constructors(gs, out: set) -> set:
    if isinstance(gs, tuple):
        out.add(gs[0])
        for c in gs[1:]:
            _shape_constructors(c, out)
    elif gs not in ("*", "?"):
        out.add(gs)
    return out


class Model:
    """The observers' counts and their consensus. ``use`` names the observers that take part in the consensus;
    all of them count. ``weight`` scales every observer's ratio in the product, ``prior`` is the strength of
    the offered frequencies as a prior for the used ones, ``eps`` the share of the uniform distribution, and
    ``floor`` the least a candidate can cost, in bits."""

    def __init__(self, use=OBSERVERS, weight: float = 0.5, prior: float = 2.0, eps: float = 0.05,
                 floor: float = 0.5):
        self.use = tuple(use)
        self.weight, self.prior, self.eps, self.floor = float(weight), float(prior), float(eps), float(floor)
        self.used = {o: np.zeros(SIZES[o]) for o in OBSERVERS if o != "slot"}
        self.offered = {o: np.zeros(SIZES[o]) for o in OBSERVERS if o != "slot"}
        self.slot_used, self.slot_offered = {}, {}
        self.events = 0
        self._ratio = {}
        self._static = {}

    # ---- what the observers see ------------------------------------------------------------------------------
    def static(self, e):
        """Of an assertion: the shape of its conclusion, its hypotheses (capped at 3), the variables it leaves
        open (capped at 2), the constructors of its conclusion."""
        st = self._static.get(e.label)
        if st is None:
            hv = set()
            for h in e.hyps:
                _variables(h, hv)
            st = self._static[e.label] = (skeleton(e.concl, {}, 2), min(len(e.hyps), 3),
                                          min(len(hv - _variables(e.concl, set())), 2),
                                          frozenset(_constructors(e.concl, set())))
        return st

    # ---- learning --------------------------------------------------------------------------------------------
    def learn(self, events) -> None:
        """``events``: (codes, context, k) for every library assertion an accepted proof applied: the value each
        observer saw on every candidate on offer, the goal's place in the proof, and which candidate was used."""
        for codes, ctx, k in events:
            for o, c in codes.items():
                if o == "slot":
                    off = self.slot_offered.setdefault(ctx, np.zeros(SIZES["slot"]))
                    use = self.slot_used.setdefault(ctx, np.zeros(SIZES["slot"]))
                else:
                    off, use = self.offered[o], self.used[o]
                off += np.bincount(c, minlength=len(off))
                use[c[k]] += 1
            self.events += 1
        self._ratio = {}

    def ratio(self, o, ctx=None) -> np.ndarray:
        """For every value of observer ``o``: the log of how much more often it is on the candidate a proof used
        than on a candidate offered."""
        key = (o, ctx) if o == "slot" else o
        r = self._ratio.get(key)
        if r is None:
            if o == "slot":
                off, use = self.slot_offered.get(ctx), self.slot_used.get(ctx)
                if off is None:
                    off = use = np.zeros(SIZES["slot"])
            else:
                off, use = self.offered[o], self.used[o]
            q = (off + 1.0) / (off.sum() + len(off))
            p = (use + self.prior * q) / (use.sum() + self.prior)
            r = self._ratio[key] = np.log(p / q)
        return r

    def costs(self, codes, ctx, n: int) -> np.ndarray:
        """Bits each of the ``n`` candidates costs under the consensus."""
        if self.events == 0 or not self.use:
            return np.full(n, max(self.floor, math.log2(n)))
        x = np.zeros(n)
        for o in self.use:
            x += self.weight * self.ratio(o, ctx)[codes[o]]
        x = np.exp(x - x.max())
        p = (1.0 - self.eps) * x / x.sum() + self.eps / n
        return np.maximum(self.floor, -np.log2(p))

    # ---- handing a model on ----------------------------------------------------------------------------------
    def state(self) -> dict:
        return {"use": list(self.use), "weight": self.weight, "prior": self.prior, "eps": self.eps,
                "floor": self.floor, "events": self.events,
                "used": {o: v.tolist() for o, v in self.used.items()},
                "offered": {o: v.tolist() for o, v in self.offered.items()},
                "slot_used": {repr(k): v.tolist() for k, v in sorted(self.slot_used.items(), key=repr)},
                "slot_offered": {repr(k): v.tolist() for k, v in sorted(self.slot_offered.items(), key=repr)}}

    @classmethod
    def from_state(cls, st: dict) -> "Model":
        m = cls(use=st["use"], weight=st["weight"], prior=st["prior"], eps=st["eps"], floor=st["floor"])
        m.events = int(st["events"])
        m.used = {o: np.array(v, dtype=float) for o, v in st["used"].items()}
        m.offered = {o: np.array(v, dtype=float) for o, v in st["offered"].items()}
        m.slot_used = {ast.literal_eval(k): np.array(v, dtype=float) for k, v in st["slot_used"].items()}
        m.slot_offered = {ast.literal_eval(k): np.array(v, dtype=float) for k, v in st["slot_offered"].items()}
        return m


def _agree(g, c) -> int:
    """One position of ``fit``: constructors that agree between a part ``g`` of a goal's shape and the part ``c``
    of a conclusion's shape at the same place; negative when they cannot agree."""
    if c == "*" or g == "?":
        return 0
    if g == "*":
        return -100
    if (g[0] if isinstance(g, tuple) else g) != (c[0] if isinstance(c, tuple) else c):
        return -100
    n = 1
    if isinstance(g, tuple) and isinstance(c, tuple):
        for x, y in zip(g[1:], c[1:]):
            n += _agree(x, y)
    return n


class _Block:
    """The candidates for one head, with what does not depend on the goal. The shape of a conclusion is kept
    by position (the parts under its head), so that ``fit`` is computed once per distinct part, not per candidate."""
    __slots__ = ("cands", "bare", "parts", "part_of", "hyps", "new", "age", "cons", "_has")

    def __init__(self, cands, model: Model):
        self.cands = cands
        n = len(cands)
        bare = np.zeros(n, dtype=bool)                 # the conclusion is a bare variable: it fits any goal
        parts, part_of, index = [], [], []
        hyps, new, cons = [], [], []
        for i, e in enumerate(cands):
            cs, nh, nv, cc = model.static(e)
            hyps.append(nh)
            new.append(nv)
            cons.append(cc)
            if not isinstance(cs, tuple):
                bare[i] = True
                continue
            for j, part in enumerate(cs[1:]):
                while len(parts) <= j:
                    parts.append([])
                    index.append({})
                    part_of.append(np.zeros(n, dtype=np.intp))
                k = index[j].get(part)
                if k is None:
                    k = index[j][part] = len(parts[j])
                    parts[j].append(part)
                part_of[j][i] = k
        self.bare, self.parts, self.part_of = bare, parts, part_of
        self.hyps = np.array(hyps, dtype=np.intp)
        self.new = np.array(new, dtype=np.intp)
        age = np.zeros(n, dtype=np.intp)
        for r, i in enumerate(sorted(range(n), key=lambda i: -cands[i].index)):
            age[i] = min(int(math.log2(r + 1)), SIZES["age"] - 1)
        self.age = age
        self.cons, self._has = cons, {}

    def fit(self, gs) -> np.ndarray:
        """``fit(gs, shape of the conclusion)`` for every candidate (the candidates with a head share the goal's)."""
        total = np.ones(len(self.cands), dtype=np.intp)
        if isinstance(gs, tuple):
            for j, g in enumerate(gs[1:]):
                if j < len(self.parts):
                    total += np.array([_agree(g, c) for c in self.parts[j]], dtype=np.intp)[self.part_of[j]]
        out = np.where(total < 0, FIT_NONE, np.minimum(total, 4))
        out[self.bare] = 0
        return out

    def has(self, c) -> np.ndarray:
        h = self._has.get(c)
        if h is None:
            h = self._has[c] = np.array([1 + (c in cc) for cc in self.cons], dtype=np.intp)
        return h


class GuidedProver(Prover):
    """The search of the proof form, bounded by the cost of a proof under ``model`` instead of by its depth."""

    def __init__(self, db, library, model: Model, step: float = 1.0, max_bits: float = 400.0,
                 record: bool = True):
        super().__init__(db, library)
        self.model, self.step, self.max_bits = model, float(step), float(max_bits)
        self.record = record                    # keep what the observers would learn from a proof
        self.events, self.bits = None, None
        self._blocks, self._cache, self._freq = {}, {}, None

    def prove(self, label: str, meter: Meter):
        """A proof of ``label`` (labels, normal format) or ``None``. After a proof, ``self.events`` holds what the
        observers learn from it and ``self.bits`` what it cost under the model."""
        db = self.db
        a = db.assertions[label]
        try:
            goal = db.parse("wff", a.stmt[1:])
            hyps = [(h, db.parse("wff", st[1:])) for h, _, st in a.essentials]
        except Exception:
            return None
        filler = next((v for _, tc, v in a.floats if tc == "wff"), "ph")
        state = {"S": {}, "trail": [], "fresh": [0], "rem": 0.0}
        ctx = "^h" if hyps else "^c"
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

    # ---- the candidates of a goal, cheapest first ------------------------------------------------------------
    def _rarest(self, gs):
        if self._freq is None:
            freq = self._freq = {}
            for e in self.library.entries.values():
                for c in self.model.static(e)[3]:
                    freq[c] = freq.get(c, 0) + 1
        seen = _shape_constructors(gs, set())
        if len(seen) < 2:
            return None
        return min(sorted(seen), key=lambda c: self._freq.get(c, 0))

    def _ordered(self, g, S, ctx):
        gs = skeleton(g, S, 2)
        key = (gs, ctx)
        hit = self._cache.get(key)
        if hit is None:
            head = g[0] if isinstance(g, tuple) else None
            block = self._blocks.get(head)
            if block is None:
                block = self._blocks[head] = _Block(self.library.candidates(head), self.model)
            n = len(block.cands)
            if n == 0:
                hit = self._cache[key] = (block.cands, [], [], None)
            elif not self.record and (self.model.events == 0 or not self.model.use):
                # nothing learned and nothing to record: every candidate costs the same, in the library's order
                hit = self._cache[key] = (block.cands, [max(self.model.floor, math.log2(n))] * n, list(range(n)), None)
            else:
                rarest = self._rarest(gs)
                codes = {"fit": block.fit(gs), "hyps": block.hyps, "new": block.new, "age": block.age,
                         "slot": block.hyps,
                         "rare": np.zeros(n, dtype=np.intp) if rarest is None else block.has(rarest)}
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
            # nothing fixes it: closed as in the prover, by the first hypothesis or the first closed assertion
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
                node[:] = ["app", e.label, ren, children, (codes, ctx, k) if codes is not None else None]
                place = min(len(e.hyps), 3)
                new = [(_rename(ht, ren), c, (place, j)) for j, (ht, c) in enumerate(zip(e.hyps, children))]
                state["rem"] -= cost
                yield from self._search(rest + new, hyps, state, meter)
                state["rem"] += cost
            self._undo(state, mark)

    def _events(self, root) -> list:
        out, stack = [], [root]
        while stack:
            kind, _, _, children, info = stack.pop()
            if kind != "app":
                continue
            if info is not None:
                out.append(info)
            stack.extend(children)
        return out

    def _emit(self, root, S, theorem, filler):
        db = self.db
        floats = theorem.active_floats
        out = []

        def go(node):
            kind, label, ren, children, _ = node
            if kind == "hyp":
                out.append(label)
                return
            e = self.library.entries[label]
            for part, x in e.seq:
                if part == "f":
                    out.extend(db.syntax_proof(_resolve(ren[x], S, filler), floats))
                else:
                    go(children[x])
            out.append(label)

        go(root)
        return out
