"""The search of the proof form in the typed language of ``set.mm`` (development; 2026-11-29, instruction 24).

The search of the proof form (``prover.py``) and design x's search with a model (``design_x.py``) read only
assertions about ``wff`` variables. Predicate calculus has variables of three types — ``wff``, ``setvar`` (the
individual variables x, y, ...) and ``class`` — and *distinct-variable conditions*: an assertion may require that
what replaces two of its variables share no variable, and a theorem may use such an assertion only where its own
scope declares those pairs distinct. This module extends the search to that language and changes nothing else:

* **Entries** keep the type of every variable and the assertion's distinct-variable pairs.
* **Unification** stays as it is: every place in a tree has the type its constructor gives it, so a renamed
  variable is only ever bound to a term of its own type (a ``setvar`` place holds only variables).
* **Distinct variables** are checked as soon as they can be: after an assertion is applied, a pair whose two
  sides already share a variable, or contain two fixed variables the theorem does not declare distinct, ends that
  branch. What still depends on open variables is left to the kernel.
* **Open variables** that nothing fixes are filled by type when the proof is written: a ``wff`` by the constant
  ``T.`` (it has no variables, so it meets every distinct-variable condition), a ``setvar`` by a variable of the
  theorem's scope that the proof does not otherwise use, a ``class`` by such a variable as a class.
* **The kernel decides.** A proof is returned only if the checker accepts it; if it does not (a distinct-variable
  condition on what was filled in), other fillings are tried, then the search goes on to its next proof.

Units are the prover's: one for every attempt to unify a goal with a candidate.
"""
from __future__ import annotations

import itertools
import math

from rsi6.kernel.metamath import Rejected
from rsi6.kernel.problem import BudgetExhausted, Meter
from rsi6.learner.design_x import XModel, XProver
from rsi6.learner.prover import Library, _rename, _size, _unify, _walk

TYPES = ("wff", "setvar", "class")
TRUE = ("wtru",)                       # the constant T.: a wff with no variables


class TEntry:
    """An assertion of the library as trees, with the types of its variables and its distinct-variable pairs."""
    __slots__ = ("label", "concl", "hyps", "vars", "types", "seq", "head", "index", "dvs")

    def __init__(self, db, label):
        a = db.assertions[label]
        if a.typecode != "|-" or any(tc not in TYPES for _, tc, _ in a.floats):
            raise ValueError(f"{label}: not an assertion of the typed language")
        self.label, self.index = label, a.index
        self.concl = db.parse("wff", a.stmt[1:])
        self.hyps = tuple(db.parse("wff", st[1:]) for _, _, st in a.essentials)
        self.vars = tuple(v for _, _, v in a.floats)
        self.types = {v: tc for _, tc, v in a.floats}
        seq, k = [], 0
        for h in a.hyps:
            kind, _, st = db.hyp[h]
            if kind == "f":
                seq.append(("f", st[1]))
            else:
                seq.append(("e", k))
                k += 1
        self.seq = tuple(seq)
        self.head = self.concl[0] if isinstance(self.concl, tuple) else None
        self.dvs = tuple(tuple(sorted(p)) for p in a.dvs)


def entry(db, label):
    """The entry of ``label``, or ``None`` if it is not an assertion the typed search can use."""
    try:
        return TEntry(db, label)
    except Exception:
        return None


def _vars(t, S, out: set) -> set:
    t = _walk(t, S)
    if isinstance(t, (str, int)):
        out.add(t)
    elif isinstance(t, tuple):
        for c in t[1:]:
            _vars(c, S, out)
    return out


def _fill(t, S, fill: dict):
    t = _walk(t, S)
    if isinstance(t, int):
        return fill[t]
    if isinstance(t, str):
        return t
    return (t[0],) + tuple(_fill(c, S, fill) for c in t[1:])


class TypedXProver(XProver):
    """Design x's search (its primitives and model) in the typed language, bounded by the cost of a proof."""

    CACHE_MAX = 1500                             # goal shapes whose ordered candidates are kept at once

    def __init__(self, db, library, model: XModel, step: float = 1.0, max_bits: float = 400.0, record: bool = True,
                 tries: int = 3):
        super().__init__(db, library, model, step=step, max_bits=max_bits, record=record)
        self.tries = tries
        self.rejected = 0                        # proofs the kernel refused before one was accepted

    def _ordered(self, g, S, ctx):
        # the order of a goal's candidates is a function of its shape and place; it is kept for at most CACHE_MAX
        # shapes at a time, so that a long search with a library as large as the pool's stays within memory. What
        # is computed does not depend on what is kept.
        if len(self._cache) > self.CACHE_MAX:
            self._cache.clear()
        return super()._ordered(g, S, ctx)

    def prove(self, label: str, meter: Meter):
        db = self.db
        a = db.assertions[label]
        try:
            goal = db.parse("wff", a.stmt[1:])
            hyps = [(h, db.parse("wff", st[1:])) for h, _, st in a.essentials]
        except Exception:
            return None
        self._theorem, self._adv = a, a.active_dvs
        state = {"S": {}, "trail": [], "fresh": [0], "rem": 0.0, "types": {}}
        ctx = ("^h" if hyps else "^c", 0)
        self.events, self.bits = None, None
        bound = self.step
        while bound <= self.max_bits:
            root = [None, None, None, None, None]
            state["rem"] = bound
            try:
                for _ in self._search([(goal, root, ctx)], hyps, state, meter):
                    proof = self._checked(root, state, a)
                    if proof is not None:
                        self.events, self.bits = self._events(root), bound - state["rem"]
                        return proof
            except BudgetExhausted:
                return None
            bound += self.step
        return None

    # ---- distinct variables ------------------------------------------------------------------------------------
    def _dv_ok(self, e, ren, S) -> bool:
        for x, y in e.dvs:
            vx, vy = _vars(ren[x], S, set()), _vars(ren[y], S, set())
            if vx & vy:
                return False
            for p in vx:
                if isinstance(p, str):
                    for q in vy:
                        if isinstance(q, str) and frozenset((p, q)) not in self._adv:
                            return False
        return True

    # ---- writing the proof -------------------------------------------------------------------------------------
    def _open(self, root, S):
        """The open variables the proof's terms still contain, and the fixed variables they use."""
        opened, fixed, stack = set(), set(), [root]
        while stack:
            kind, label, ren, children, _ = stack.pop()
            if kind != "app":
                continue
            for t in ren.values():
                for v in _vars(t, S, set()):
                    (opened if isinstance(v, int) else fixed).add(v)
            stack.extend(children)
        return opened, fixed

    def _fillings(self, opened, fixed, types, a):
        db = self.db
        vt = db.var_types()
        mandatory = {v for _, _, v in a.floats}
        spare = [v for v in sorted(a.active_floats) if vt.get(v) == "setvar" and v not in mandatory and v not in fixed]
        sets = sorted(i for i in opened if types.get(i) in ("setvar", "class"))
        base = {i: TRUE for i in opened if types.get(i, "wff") == "wff"}
        if not sets:
            yield base
            return
        if len(spare) < len(sets):
            return
        for k, choice in enumerate(itertools.permutations(spare, len(sets))):
            if k >= self.tries:
                return
            fill = dict(base)
            for i, v in zip(sets, choice):
                fill[i] = v if types[i] == "setvar" else ("cv", v)
            yield fill

    def _checked(self, root, state, a):
        S = state["S"]
        opened, fixed = self._open(root, S)
        for fill in self._fillings(opened, fixed, state["types"], a):
            proof = self._write(root, S, a, fill)
            try:
                if self.db.verify(a.label, proof):
                    return proof
            except Rejected:
                self.rejected += 1
        return None

    def _write(self, root, S, theorem, fill):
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
                    out.extend(db.syntax_proof(_fill(ren[x], S, fill), floats))
                else:
                    go(children[x])
            out.append(label)

        go(root)
        return out

    # ---- the search: design x's, with typed renaming and distinct variables -----------------------------------
    def _rename_typed(self, e, state):
        ren = {}
        for v in e.vars:
            state["fresh"][0] += 1
            ren[v] = state["fresh"][0]
            state["types"][ren[v]] = e.types[v]
        return ren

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
                ren = self._rename_typed(e, state)
                if _unify(g, _rename(e.concl, ren), S, trail) and self._dv_ok(e, ren, S):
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
            ren = self._rename_typed(e, state)
            if _unify(g, _rename(e.concl, ren), S, trail) and (not e.dvs or self._dv_ok(e, ren, S)):
                children = [[None, None, None, None, None] for _ in e.hyps]
                node[:] = ["app", e.label, ren, children, (codes, k) if codes is not None else None]
                place = min(len(e.hyps), 3)
                new = [(_rename(ht, ren), c, ((place, j), ctx[1] + 1)) for j, (ht, c) in enumerate(zip(e.hyps, children))]
                state["rem"] -= cost
                yield from self._search(rest + new, hyps, state, meter)
                state["rem"] += cost
            self._undo(state, mark)


def library_c(db, before: int, skip=()) -> Library:
    """Arm C's library in the typed language: every assertion earlier than index ``before`` that the typed search
    can use, except those whose index is in one of the ranges ``skip``."""
    lib = Library()
    for label in db.order[:before]:
        a = db.assertions[label]
        if a.typecode != "|-" or any(lo <= a.index < hi for lo, hi in skip):
            continue
        e = entry(db, label)
        if e is not None:
            lib.add(e)
    return lib
