"""Countermodels: finite interpretations a system invents for its own library, and the filter they make (Track A,
mechanism 2; instruction 34; development).

Domain-independent: nothing here names a domain. The proof form's side is ``countermodels_mm.py``.

**The objects.** A *signature* is a set of constructors, each with the types of its arguments and of its result, and a
size (1 or 2) for every type. A *statement* is a schema: typed variables, hypotheses and a conclusion, all trees over the
constructors (a tree is a variable, or ``(constructor, child, ...)``); one type is the type of *assertions*. A system
that derives statements by instantiating schemas of its library (every variable replaced by a tree of its type, the
instantiated hypotheses derived first) is the kind of system this module serves.

**An interpretation** gives every constructor a table: a value of its result type for every combination of values of
its arguments, over domains of the given sizes (an argument of a type of size 1 has one value and is dropped). An
assertion is *true* when it has the value 1. A statement is *valid* in an interpretation when, for every assignment of
values to its variables, the conclusion is true wherever all hypotheses are. If every statement of a library is valid
in an interpretation, then so is everything derived from the library: an instance of a valid schema is valid (its
value is the schema's value at the values of the substituted trees), and a step from true hypotheses gives a true
conclusion, assignment by assignment. So a goal that is *false* in such an interpretation, at some assignment where the
hypotheses of the theorem being proved are true, cannot be derived: a search may drop it. Nobody gives the system its
interpretations: ``find`` searches the tables of every constructor, constructor by constructor, keeping a combination
only while every statement of the library whose constructors all have tables is valid in it.

**Open variables.** A goal may still contain variables that a later step will fix (a ``?`` of the search). It may be
dropped only if, at some assignment where the theorem's hypotheses are true, it is false for *every* value of its open
variables (``refutes``); an open variable could be replaced by any tree, whose value is not known in advance.

**Evaluation.** Values are computed for all assignments at once: a variable of a type of size 2 is one dimension, and
the value of a tree is an integer whose bit ``i`` is its value at assignment ``i``.
"""
from __future__ import annotations

import itertools


class Signature:
    """``constructors``: name -> (argument types, result type); ``sizes``: type -> 1 or 2; ``truth``: the type of
    assertions (its value 1 is *true*)."""

    def __init__(self, constructors: dict, sizes: dict, truth: str):
        self.constructors = {c: (tuple(a), r) for c, (a, r) in constructors.items()}
        self.sizes = dict(sizes)
        self.truth = truth
        for c, (args, res) in self.constructors.items():
            for t in args + (res,):
                if self.sizes.get(t) not in (1, 2):
                    raise ValueError(f"{c}: type {t} needs a size of 1 or 2")
        if self.sizes[truth] != 2:
            raise ValueError("the type of assertions needs two values")

    def binary_args(self, c) -> tuple:
        """The positions of ``c``'s arguments whose type has two values (the others have one and are dropped)."""
        return tuple(i for i, t in enumerate(self.constructors[c][0]) if self.sizes[t] == 2)

    def options(self, c) -> int:
        """How many tables ``c`` has."""
        if self.sizes[self.constructors[c][1]] == 1:
            return 1
        return 1 << (1 << len(self.binary_args(c)))


class Statement:
    """A schema: ``variables`` (name -> type), ``hyps`` and ``concl`` (trees). ``name`` is for the record only."""
    __slots__ = ("name", "variables", "hyps", "concl", "constructors")

    def __init__(self, name, variables: dict, hyps, concl):
        self.name, self.variables, self.hyps, self.concl = name, dict(variables), tuple(hyps), concl
        out = set()
        for t in self.hyps + (self.concl,):
            _constructors(t, out)
        self.constructors = frozenset(out)


def _constructors(t, out: set) -> set:
    if isinstance(t, tuple):
        out.add(t[0])
        for c in t[1:]:
            _constructors(c, out)
    return out


# ---- evaluation over all assignments at once --------------------------------------------------------------------
_PATTERNS = {}


def pattern(n: int, j: int) -> int:
    """The bits ``i < 2 ** n`` with bit ``j`` of ``i`` set: dimension ``j``'s value at every assignment."""
    key = (n, j)
    p = _PATTERNS.get(key)
    if p is None:
        p = 0
        for i in range(1 << n):
            if (i >> j) & 1:
                p |= 1 << i
        _PATTERNS[key] = p
    return p


class Interpretation:
    """A table for every constructor of ``signature`` it covers: ``tables[c]`` is the tuple of result bits, indexed by
    the combination of ``c``'s two-valued arguments (bit ``j`` of the index is argument ``j``'s value)."""

    def __init__(self, signature: Signature, tables: dict):
        self.sig = signature
        self.tables = dict(tables)
        self._minterms = {c: tuple(k for k, v in enumerate(t) if v) for c, t in self.tables.items()}

    def covers(self, constructors) -> bool:
        return all(c in self.tables for c in constructors)

    def key(self) -> tuple:
        return tuple(sorted((c, tuple(t)) for c, t in self.tables.items()))

    def apply(self, c, args, full: int) -> int:
        sig = self.sig
        if sig.sizes[sig.constructors[c][1]] == 1:
            return 0
        pos = sig.binary_args(c)
        ms = [args[i] for i in pos]
        out = 0
        for k in self._minterms[c]:
            v = full
            for j, m in enumerate(ms):
                v &= m if (k >> j) & 1 else ~m
            out |= v
        return out & full

    def value(self, t, env: dict, full: int, walk=None) -> int:
        """The value of tree ``t`` at every assignment: ``env`` maps a variable to its bits (a variable of a type of
        size 1, or one ``env`` lacks, has the value 0). ``walk`` resolves bound variables first (a search's ``?``)."""
        if walk is not None:
            t = walk(t)
        if isinstance(t, tuple):
            return self.apply(t[0], [self.value(c, env, full, walk) for c in t[1:]], full)
        return env.get(t, 0)

    def state(self) -> dict:
        return {c: "".join(str(int(v)) for v in t) for c, t in sorted(self.tables.items())}


def valid(statement: Statement, interp: Interpretation) -> bool:
    """Whether ``statement`` is valid in ``interp``: its conclusion true wherever all its hypotheses are, at every
    assignment of its variables."""
    sig = interp.sig
    dims = sorted(v for v, t in statement.variables.items() if sig.sizes[t] == 2)
    n = len(dims)
    full = (1 << (1 << n)) - 1
    env = {v: pattern(n, j) for j, v in enumerate(dims)}
    h = full
    for t in statement.hyps:
        h &= interp.value(t, env, full)
        if not h:
            return True
    return (h & ~interp.value(statement.concl, env, full) & full) == 0


# ---- finding interpretations ------------------------------------------------------------------------------------
def find(signature: Signature, statements, cap: int = 64, order=None) -> tuple:
    """Every interpretation of the constructors that ``statements`` use, up to ``cap`` of them, in which every statement
    is valid; and the number of combinations tried. Constructors are given tables in the order they first appear
    (``order`` to override), tables in increasing order of their index; a statement is checked as soon as all its
    constructors have tables. Deterministic."""
    statements = list(statements)
    if order is None:
        order, seen = [], set()
        for s in statements:
            for t in s.hyps + (s.concl,):
                for c in _preorder(t):
                    if c not in seen:
                        seen.add(c)
                        order.append(c)
    pos = {c: i for i, c in enumerate(order)}
    due = [[] for _ in order]
    for s in statements:
        if not s.constructors:
            continue
        due[max(pos[c] for c in s.constructors)].append(s)
    found, tried = [], [0]
    tables = {}

    def width(c):
        return 1 << len(signature.binary_args(c))

    def go(i):
        if len(found) >= cap:
            return
        if i == len(order):
            found.append(Interpretation(signature, tables))
            return
        c = order[i]
        n_opt = signature.options(c)
        for k in range(n_opt):
            tried[0] += 1
            tables[c] = tuple((k >> b) & 1 for b in range(width(c))) if n_opt > 1 else ()
            interp = Interpretation(signature, tables)
            if all(valid(s, interp) for s in due[i]):
                go(i + 1)
                if len(found) >= cap:
                    break
        del tables[c]

    go(0)
    return found, tried[0]


def _preorder(t):
    if isinstance(t, tuple):
        yield t[0]
        for c in t[1:]:
            yield from _preorder(c)


def extend(interp: Interpretation, statements, cap: int = 64) -> list:
    """The interpretations that agree with ``interp`` on its tables, give a table to every constructor of
    ``statements`` it lacks, and make every one of ``statements`` valid (``find`` with ``interp``'s tables fixed)."""
    sig = interp.sig
    missing, seen = [], set(interp.tables)
    for s in statements:
        for t in s.hyps + (s.concl,):
            for c in _preorder(t):
                if c not in seen:
                    seen.add(c)
                    missing.append(c)
    if not missing:
        return [interp] if all(valid(s, interp) for s in statements) else []
    fixed = Signature({c: sig.constructors[c] for c in sig.constructors}, sig.sizes, sig.truth)
    out = []
    for combo in itertools.product(*[range(fixed.options(c)) for c in missing]):
        tables = dict(interp.tables)
        for c, k in zip(missing, combo):
            w = 1 << len(fixed.binary_args(c))
            tables[c] = tuple((k >> b) & 1 for b in range(w)) if fixed.options(c) > 1 else ()
        cand = Interpretation(fixed, tables)
        if all(valid(s, cand) for s in statements):
            out.append(cand)
            if len(out) >= cap:
                break
    return out


# ---- the filter -----------------------------------------------------------------------------------------------------
class Context:
    """What a filter needs from the theorem being proved: its variables of two-valued types (one dimension each) and,
    for every interpretation, the assignments at which all its hypotheses are true."""

    def __init__(self, interps, variables: dict, hyps, max_open: int = 4):
        self.interps = list(interps)
        sig = self.interps[0].sig if self.interps else None
        self.dims = sorted(v for v, t in variables.items() if sig is not None and sig.sizes[t] == 2)
        self.k = len(self.dims)
        self.max_open = max_open
        self.full_k = (1 << (1 << self.k)) - 1
        self.hyp_ok = []
        for it in self.interps:
            env = {v: pattern(self.k, j) for j, v in enumerate(self.dims)}
            h = self.full_k
            for t in hyps:
                h &= it.value(t, env, self.full_k)
            self.hyp_ok.append(h)
        self.checked = self.refuted = self.skipped = 0

    def refutes(self, goal, open_vars, walk=None) -> bool:
        """Whether some interpretation shows ``goal`` underivable: at an assignment where the theorem's hypotheses are
        true, false for every value of its open variables ``open_vars`` (the two-valued ones, in a fixed order). A
        goal with more than ``max_open`` of them is not checked."""
        m = len(open_vars)
        if m > self.max_open or not self.interps:
            self.skipped += 1
            return False
        self.checked += 1
        n = self.k + m
        full = (1 << (1 << n)) - 1
        env = {v: pattern(n, j) for j, v in enumerate(self.dims)}
        for j, v in enumerate(open_vars):
            env[v] = pattern(n, self.k + j)
        block = 1 << self.k
        for it, ok in zip(self.interps, self.hyp_ok):
            if not ok:
                continue
            g = it.value(goal, env, full, walk)
            ex = 0
            for b in range(1 << m):
                ex |= (g >> (b * block)) & self.full_k
            if ok & ~ex & self.full_k:
                self.refuted += 1
                return True
        return False
