"""The proof form's side of the countermodel filter (Track A, mechanism 2; instruction 34; development).

``countermodels.py`` finds interpretations of a library's constructors in which every statement of the library is
valid, and drops goals that are false in one of them; it names no domain. This module reads the proof form into it:

* **The signature**: every syntax axiom of the database read (a ``$a`` whose type is ``wff``, ``class`` or ``setvar``)
  is a constructor, its arguments typed by its floating hypotheses. ``wff`` and ``class`` get two values, ``setvar``
  one (a ``setvar`` argument is dropped), and ``wff`` is the type of assertions. Nothing about what a constructor means
  is given: ``->``, ``A.`` and ``=`` are names with argument types, like every other.
* **The statements**: every assertion about truth (``|-``) of a library, as a schema of its mandatory variables; its
  distinct-variable conditions are not used. A schema valid for every assignment is valid in particular at the
  assignments those conditions allow, so this only makes the interpretations it admits fewer.
* **The search** (``CMProver``): design x's typed search (``typed.TypedXProver``), unchanged except that a goal is
  dropped, before any candidate is tried on it, when an interpretation refutes it (``Context.refutes``) at an assignment
  of the theorem's variables where all of the theorem's hypotheses are true; and a candidate whose new subgoals include
  one an interpretation refutes is passed over after its unification is charged. The check costs no unit (it unifies
  nothing); its CPU is measured with the search's.

The interpretations are those of ``countermodels.find`` for the statements of the search's library; the theorem's own
hypotheses are used only through ``Context``.
"""
from __future__ import annotations

from rsi6.kernel.problem import BudgetExhausted, Meter
from rsi6.learner import countermodels as CM
from rsi6.learner.prover import _rename, _size, _unify, _walk
from rsi6.learner.typed import TypedXProver

SIZES = {"wff": 2, "class": 2, "setvar": 1}
TRUTH = "wff"


def signature(db) -> CM.Signature:
    """Every syntax axiom of ``db`` as a constructor (arguments typed by its floating hypotheses)."""
    cons = {}
    for label in db.order:
        a = db.assertions[label]
        if a.kind == "a" and a.typecode in SIZES:
            cons[label] = (tuple(tc for _, tc, _ in a.floats), a.typecode)
    return CM.Signature(cons, SIZES, TRUTH)


def statement(db, label):
    """The assertion ``label`` as a schema, or ``None`` if it is not one the filter can read."""
    a = db.assertions[label]
    if a.typecode != "|-" or any(tc not in SIZES for _, tc, _ in a.floats):
        return None
    try:
        concl = db.parse("wff", a.stmt[1:])
        hyps = tuple(db.parse("wff", st[1:]) for _, _, st in a.essentials)
    except Exception:
        return None
    return CM.Statement(label, {v: tc for _, tc, v in a.floats}, hyps, concl)


def statements(db, labels) -> list:
    out = []
    for label in labels:
        s = statement(db, label)
        if s is not None:
            out.append(s)
    return out


def _canon(t, S, types, ids, out_types):
    """``t`` with its bound variables resolved and its open ones numbered in order of first appearance."""
    t = _walk(t, S)
    if isinstance(t, int):
        if t not in ids:
            ids[t] = len(ids)
            out_types.append(types.get(t, "wff"))
        return -1 - ids[t]
    if isinstance(t, str):
        return t
    return (t[0],) + tuple(_canon(c, S, types, ids, out_types) for c in t[1:])


class CMProver(TypedXProver):
    """Design x's typed search with the countermodel filter. ``interps``: the interpretations (all of ``find``'s that
    the caller keeps); with none it is ``TypedXProver`` exactly, apart from the bookkeeping."""

    def __init__(self, db, library, model, interps=(), record: bool = True, max_open: int = 4, check_new: bool = True,
                 **kw):
        super().__init__(db, library, model, record=record, **kw)
        self.interps = list(interps)
        self.check_new = check_new
        self.max_open = max_open
        self.ctx = None
        self.cache = {}
        self.goals_dropped = self.cands_dropped = 0

    def prove(self, label: str, meter: Meter):
        db = self.db
        a = db.assertions[label]
        self.cache = {}
        self.ctx = None
        if self.interps:
            try:
                hyps = [db.parse("wff", st[1:]) for _, _, st in a.essentials]
                self.ctx = CM.Context(self.interps, {v: tc for _, tc, v in a.floats}, hyps, self.max_open)
            except Exception:
                self.ctx = None
        return super().prove(label, meter)

    def _refuted(self, g, state) -> bool:
        if self.ctx is None:
            return False
        ids, tys = {}, []
        key = _canon(g, state["S"], state["types"], ids, tys)
        hit = self.cache.get(key)
        if hit is None:
            opened = [-1 - i for i, ty in enumerate(tys) if SIZES.get(ty, 2) == 2]
            hit = self.cache[key] = self.ctx.refutes(key, opened)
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
                ren = self._rename_typed(e, state)
                if _unify(g, _rename(e.concl, ren), S, trail) and self._dv_ok(e, ren, S):
                    node[:] = ["app", e.label, ren, [], None]
                    yield from self._search(rest, hyps, state, meter)
                self._undo(state, mark)
            return
        if self._refuted(g, state):                        # the goal is false in an interpretation: drop it
            self.goals_dropped += 1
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
                new_goals = [_rename(ht, ren) for ht in e.hyps]
                if self.check_new and any(self._refuted(t, state) for t in new_goals):
                    self.cands_dropped += 1                # a new subgoal is false in an interpretation
                    self._undo(state, mark)
                    continue
                children = [[None, None, None, None, None] for _ in e.hyps]
                node[:] = ["app", e.label, ren, children, (codes, k) if codes is not None else None]
                place = min(len(e.hyps), 3)
                new = [(t, c, ((place, j), ctx[1] + 1)) for j, (t, c) in enumerate(zip(new_goals, children))]
                state["rem"] -= cost
                yield from self._search(rest + new, hyps, state, meter)
                state["rem"] += cost
            self._undo(state, mark)


# ---- the interpretations a library holds, kept valid as the library grows ---------------------------------------------
class Filter:
    """The interpretations a search uses, kept in step with its library: whenever a statement joins the library,
    every interpretation that covers its constructors must make it valid or is dropped, and one that lacks a constructor
    is extended by ``countermodels.extend`` (its first extension in that function's order) or dropped if it has none.
    ``validated=False`` (the random control) gives a missing constructor a random table and checks nothing."""

    def __init__(self, db, interps, validated: bool = True, seed: int = 0):
        self.db = db
        self.interps = list(interps)
        self.validated = validated
        self.seed = seed
        self.log = {"statements": 0, "checked": 0, "dropped": [], "extended": {}}

    def add(self, label: str) -> None:
        s = statement(self.db, label)
        if s is None or not s.constructors or not self.interps:
            return
        self.log["statements"] += 1
        keep = []
        for k, it in enumerate(self.interps):
            if not self.validated:
                keep.append(it if it.covers(s.constructors) else random_extension(it, s.constructors, self.seed))
                continue
            if it.covers(s.constructors):
                self.log["checked"] += 1
                if CM.valid(s, it):
                    keep.append(it)
                else:
                    self.log["dropped"].append({"statement": label, "interpretation": k})
                continue
            ext = CM.extend(it, [s], cap=1)
            if ext:
                new = sorted(set(ext[0].tables) - set(it.tables))
                for c in new:
                    self.log["extended"].setdefault(c, label)
                keep.append(ext[0])
            else:
                self.log["dropped"].append({"statement": label, "interpretation": k, "extension": "none"})
        self.interps = keep


def random_interps(sig: CM.Signature, constructors, count: int, seed: int) -> list:
    """``count`` interpretations of ``constructors`` whose tables are drawn uniformly at random (seeded per
    constructor), never checked against any statement: the control with as many interpretations, none of them valid."""
    out = []
    for k in range(count):
        out.append(random_extension(CM.Interpretation(sig, {}), constructors, seed * 1000 + k))
    return out


def random_extension(interp: CM.Interpretation, constructors, seed: int) -> CM.Interpretation:
    import hashlib
    import random
    sig = interp.sig
    tables = dict(interp.tables)
    for c in sorted(constructors):
        if c in tables:
            continue
        n_opt = sig.options(c)
        rng = random.Random(int(hashlib.sha256(f"{seed}:{c}".encode()).hexdigest(), 16))
        k = rng.randrange(n_opt)
        w = 1 << len(sig.binary_args(c))
        tables[c] = tuple((k >> b) & 1 for b in range(w)) if n_opt > 1 else ()
    return CM.Interpretation(sig, tables)


def load(sig: CM.Signature, state: dict) -> CM.Interpretation:
    return CM.Interpretation(sig, {c: tuple(int(ch) for ch in bits) for c, bits in state.items()})
