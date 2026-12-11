"""Lemma invention from verified solutions (Track A; instruction 34, 2026-12-11).

Domain-independent. Nothing here names a domain: the proof form's side is ``invention_mm.py``.

**What a solution is.** A verified solution is a tree of reusable steps. A ``Step`` applies an operation (``op``,
the name of a reusable step) with parameters (one term for each of the operation's own parameters, in its order)
to the sub-solutions of the operation's premises, and establishes a term (``result``). A ``Given`` is a premise
handed over with the problem. A term is a variable (a ``str``) or a tuple ``(constructor, arg, ...)``. What an
operation means is the domain's: ``Domain.instantiate(op, params)`` gives the terms of its premises and of what it
establishes, and the domain gives the sort of every variable and of every argument place of a constructor.

**The invention step.**

1. *Fragments.* Every connected piece of a solution tree with 2 to ``max_steps`` steps, rooted at a step and
   reaching down into some of its sub-solutions; a premise the piece does not include is a *hole*. A ``Given`` is
   always a hole.
2. *Recurrence.* Fragments are grouped by their *shape* (the operations in order, holes marked); the *support* of
   a shape is the number of distinct solutions it occurs in.
3. *Generalization.* The instances of a shape are anti-unified place by place with one shared store (the most
   specific generalization): a place where every instance has the same term keeps it; places that differ get a
   new variable of the place's sort, the same variable wherever the instances differ in the same way. Variables
   are then renamed canonically, by sort, in order of first occurrence.
4. *The lemma.* Its premises are the terms of the holes, its conclusion the root's term, and its proof is the
   fragment with the generalized parameters. Generalizing every parameter with one store keeps the fragment a
   proof: a child's term equalled its parent's premise in every instance, so their generalizations are equal
   (checked again here, and the domain checks the lemma itself).
5. *Selection* (greedy, as compression). Admissible shapes have support of at least ``min_support``, at most
   ``max_holes`` holes, a conclusion that is not one of its premises, and a statement not already in the library
   and not already chosen. The next lemma is the admissible shape with the largest *fresh utility*: the number of
   solutions in which it has an instance not wholly made of steps that earlier lemmas' instances cover, times
   ``steps - 1`` (the steps it would save, each solution counted once); ties go to fewer holes, then to the
   shape's text. A shape whose fresh support falls below 2 is not taken. Up to ``count`` lemmas.

**The control of random fragments** (``random_fragments``): the same number of lemmas, each one fragment of the
same size as a chosen lemma, drawn at random from all fragment instances of the solutions (recurring or not, of
shapes not chosen), generalized the same way (one instance: its variables renamed canonically), with the same
filters.
"""
from __future__ import annotations

import itertools
import random

HOLE = "_"


class Step:
    __slots__ = ("op", "params", "kids", "result")

    def __init__(self, op, params, kids, result):
        self.op, self.params, self.kids, self.result = op, tuple(params), tuple(kids), result


class Given:
    __slots__ = ("name", "result")

    def __init__(self, name, result):
        self.name, self.result = name, result


class Domain:
    """What the invention step needs from a form. Subclasses implement every method."""

    def param_sorts(self, op) -> tuple:
        raise NotImplementedError

    def arg_sorts(self, ctor) -> tuple:
        raise NotImplementedError

    def instantiate(self, op, params) -> tuple:
        """``(premises, result)``: the terms of ``op``'s premises, in order, and of what it establishes."""
        raise NotImplementedError

    def var_sort(self, v) -> str:
        raise NotImplementedError

    def var_names(self, sort) -> list:
        """The names a lemma may give its variables of ``sort``, in order."""
        raise NotImplementedError


# ---- fragments -------------------------------------------------------------------------------------------------
class Frag:
    """A fragment: a step and, for each of its premises, a sub-fragment or ``None`` (a hole)."""
    __slots__ = ("node", "kids", "size")

    def __init__(self, node, kids):
        self.node, self.kids = node, tuple(kids)
        self.size = 1 + sum(k.size for k in self.kids if k is not None)

    def shape(self):
        return (self.node.op, tuple(HOLE if k is None else k.shape() for k in self.kids))

    def steps(self):
        """The steps of the fragment, in pre-order."""
        out = [self.node]
        for k in self.kids:
            if k is not None:
                out.extend(k.steps())
        return out

    def holes(self):
        """``(step, premise index)`` of every hole, in pre-order."""
        out = []
        for j, k in enumerate(self.kids):
            if k is None:
                out.append((self.node, j))
            else:
                out.extend(k.holes())
        return out


def shape_text(shape) -> str:
    op, kids = shape
    if not kids:
        return op
    return op + "(" + ",".join(HOLE if k == HOLE else shape_text(k) for k in kids) + ")"


def shape_size(shape) -> int:
    return 1 + sum(shape_size(k) for k in shape[1] if k != HOLE)


def enumerate_frags(node, budget: int) -> list:
    """Every fragment rooted at the step ``node`` with at most ``budget`` steps."""
    if budget < 1:
        return []
    options = []
    for kid in node.kids:
        opts = [None]
        if isinstance(kid, Step) and budget > 1:
            opts += enumerate_frags(kid, budget - 1)
        options.append(opts)
    out = []
    for combo in itertools.product(*options):
        if 1 + sum(k.size for k in combo if k is not None) <= budget:
            out.append(Frag(node, combo))
    return out


def all_steps(root) -> list:
    out, stack = [], [root]
    while stack:
        n = stack.pop()
        if isinstance(n, Step):
            out.append(n)
            stack.extend(reversed(n.kids))
    return out


def instances(solutions: dict, max_steps: int) -> dict:
    """``shape -> [(solution name, fragment), ...]`` over every step of every solution, fragments of 2 or more
    steps. ``solutions`` maps a name to the root of its tree; names are visited in sorted order."""
    out = {}
    for name in sorted(solutions):
        for n in all_steps(solutions[name]):
            for f in enumerate_frags(n, max_steps):
                if f.size >= 2:
                    out.setdefault(f.shape(), []).append((name, f))
    return out


# ---- generalization --------------------------------------------------------------------------------------------
class _Var(str):
    """A variable made by anti-unification (its sort travels with it until it is renamed)."""
    __slots__ = ("sort",)


def antiunify(frags, domain: Domain):
    """The most specific generalization of fragments of one shape: the generalized parameters of every step (in
    pre-order) and the sort of every new variable. ``None`` if the shapes do not line up."""
    store, sorts = {}, {}

    def au(ts, sort):
        first = ts[0]
        if all(t == first for t in ts[1:]):
            return first
        if (all(isinstance(t, tuple) for t in ts) and len({t[0] for t in ts}) == 1
                and len({len(t) for t in ts}) == 1):
            asorts = domain.arg_sorts(first[0])
            return (first[0],) + tuple(au(tuple(t[i + 1] for t in ts), asorts[i]) for i in range(len(first) - 1))
        key = (sort, ts)
        v = store.get(key)
        if v is None:
            v = _Var(f"?{len(store)}")
            v.sort = sort
            store[key] = v
            sorts[str(v)] = sort
        return v

    steps = [f.steps() for f in frags]
    ops = [tuple(s.op for s in st) for st in steps]
    if len(set(ops)) != 1:
        return None
    out = []
    for i, op in enumerate(ops[0]):
        psorts = domain.param_sorts(op)
        params = []
        for j, sort in enumerate(psorts):
            params.append(au(tuple(st[i].params[j] for st in steps), sort))
        out.append((op, tuple(params)))
    return out, sorts


def _rename_term(t, m):
    if isinstance(t, str):
        return m.get(t, t)
    return (t[0],) + tuple(_rename_term(c, m) for c in t[1:])


def _vars_in_order(t, out: list, seen: set):
    if isinstance(t, str):
        if t not in seen:
            seen.add(t)
            out.append(t)
        return
    for c in t[1:]:
        _vars_in_order(c, out, seen)


class Lemma:
    """An invented statement with its proof: ``steps`` is the fragment's (op, params) in pre-order, ``shape`` its
    shape, ``holes`` the premise of the step each hole fills (index into ``steps``, premise index)."""
    __slots__ = ("shape", "steps", "holes", "premises", "conclusion", "support", "size", "sources", "name")

    def __init__(self, shape, steps, holes, premises, conclusion, support, sources):
        self.shape, self.steps, self.holes = shape, steps, holes
        self.premises, self.conclusion = tuple(premises), conclusion
        self.support, self.size, self.sources = support, len(steps), tuple(sources)
        self.name = None

    def tree(self):
        """The fragment as nested ``(op, params, kids)`` with a hole as ``("hole", k)``."""
        it = iter(range(len(self.steps)))
        hole_ix = {h: k for k, h in enumerate(self.holes)}

        def build(shape):
            i = next(it)
            op, params = self.steps[i]
            kids = []
            for j, sub in enumerate(shape[1]):
                kids.append(("hole", hole_ix[(i, j)]) if sub == HOLE else build(sub))
            return (op, params, tuple(kids))

        return build(self.shape)

    def utility(self) -> int:
        return self.support * (self.size - 1)

    def record(self) -> dict:
        return {"name": self.name, "shape": shape_text(self.shape), "size": self.size, "support": self.support,
                "holes": len(self.holes), "sources": list(self.sources)}


def build_lemma(shape, frags, domain: Domain, support: int):
    """The lemma of ``frags`` (instances of ``shape``), or ``None`` if it cannot be made (the generalized pieces
    do not fit together, or there are not enough variable names)."""
    g = antiunify(frags, domain)
    if g is None:
        return None
    gsteps, sorts = g
    # results and premises of every step, and a check that every included child gives its parent's premise
    order = []                                          # pre-order: (index, shape)

    def walk(sh):
        order.append(sh)
        for sub in sh[1]:
            if sub != HOLE:
                walk(sub)

    walk(shape)
    inst = [domain.instantiate(op, params) for op, params in gsteps]
    pos = iter(range(len(order)))
    holes = []

    def check(sh):
        i = next(pos)
        prem, _ = inst[i]
        for j, sub in enumerate(sh[1]):
            if sub == HOLE:
                holes.append((i, j))
            else:
                k = check(sub)
                if inst[k][1] != prem[j]:
                    raise ValueError("pieces do not fit")
        return i

    try:
        check(shape)
    except ValueError:
        return None
    premises = [inst[i][0][j] for i, j in holes]
    conclusion = inst[0][1]
    # canonical names: by sort, in order of first occurrence (conclusion, premises, then every parameter)
    seen, names = set(), []
    _vars_in_order(conclusion, names, seen)
    for p in premises:
        _vars_in_order(p, names, seen)
    for _, params in gsteps:
        for t in params:
            _vars_in_order(t, names, seen)
    pools, m = {}, {}
    for v in names:
        sort = sorts.get(v) or domain.var_sort(v)
        pool = pools.setdefault(sort, list(domain.var_names(sort)))
        if not pool:
            return None
        m[v] = pool.pop(0)
    steps = [(op, tuple(_rename_term(t, m) for t in params)) for op, params in gsteps]
    premises = [_rename_term(t, m) for t in premises]
    conclusion = _rename_term(conclusion, m)
    return Lemma(shape, steps, holes, premises, conclusion, support, ())


def statement_key(premises, conclusion, var_sort) -> tuple:
    """A key equal for two statements that differ only by the names of their variables and the order of their
    premises (variables renamed by sort in order of first occurrence, premises in the order that gives the
    smallest key)."""
    best = None
    for perm in itertools.permutations(premises):
        seen, names = set(), []
        _vars_in_order(conclusion, names, seen)
        for p in perm:
            _vars_in_order(p, names, seen)
        counters, m = {}, {}
        for v in names:
            s = var_sort(v)
            counters[s] = counters.get(s, 0) + 1
            m[v] = f"{s}{counters[s]}"
        key = (repr(_rename_term(conclusion, m)),) + tuple(repr(_rename_term(p, m)) for p in perm)
        if best is None or key < best:
            best = key
    return best


def _admissible(lem: Lemma, max_holes: int, known: set, chosen: set, var_sort) -> tuple:
    """(ok, reason, key)."""
    if lem is None:
        return False, "not generalizable", None
    if len(lem.premises) > max_holes:
        return False, "too many premises", None
    if lem.conclusion in lem.premises:
        return False, "conclusion is a premise", None
    key = statement_key(lem.premises, lem.conclusion, var_sort)
    if key in known:
        return False, "already in the library", key
    if key in chosen:
        return False, "already chosen", key
    return True, "", key


def invent(solutions: dict, domain: Domain, known_keys: set, count: int, max_steps: int = 4, min_support: int = 3,
           max_holes: int = 3, check=None, log=None):
    """The lemmas invented from ``solutions`` (name -> tree), at most ``count``, and a record of what was
    considered. ``known_keys``: statement keys of the library (a lemma equal to one is not new). ``check``: the
    domain's acceptance of a lemma (``lemma -> bool``); a lemma it refuses is dropped and recorded."""
    inst = instances(solutions, max_steps)
    var_sort = domain.var_sort
    cands, considered = [], []
    for shape in sorted(inst, key=shape_text):
        occ = inst[shape]
        support = len({name for name, _ in occ})
        if support < min_support:
            continue
        lem = build_lemma(shape, [f for _, f in occ], domain, support)
        ok, why, key = _admissible(lem, max_holes, known_keys, set(), var_sort)
        if not ok:
            considered.append({"shape": shape_text(shape), "support": support, "size": shape_size(shape),
                               "taken": False, "why": why})
            continue
        lem.sources = tuple(sorted({name for name, _ in occ}))
        cover = [(name, frozenset(id(n) for n in f.steps())) for name, f in occ]
        cands.append([shape, lem, key, cover, len(list(_holes_of(shape)))])
    covered, chosen, keys = set(), [], set()
    while len(chosen) < count and cands:
        util = {}
        for k, c in enumerate(cands):
            fresh = {name for name, ids in c[3] if not ids <= covered}
            util[k] = (len(fresh) * (c[1].size - 1), len(fresh))
        k = min(range(len(cands)), key=lambda k: (-util[k][0], cands[k][4], shape_text(cands[k][0])))
        best, best_u = cands.pop(k), util[k]
        shape, lem, key, cover, nh = best
        rec = {"shape": shape_text(shape), "support": lem.support, "fresh_support": best_u[1],
               "size": lem.size, "taken": False, "why": ""}
        if best_u[1] < 2:
            rec["why"] = "fresh support below 2"
            considered.append(rec)
            break
        if key in keys:
            rec["why"] = "already chosen"
        elif check is not None and not check(lem):
            rec["why"] = "refused by the checker"
        else:
            rec["taken"] = True
            keys.add(key)
            chosen.append(lem)
            for _, ids in cover:
                covered |= ids
            if log:
                log(f"  lemma {len(chosen)}: {shape_text(shape)} support {lem.support} fresh {best_u[1]}")
        considered.append(rec)
    stats = {"fragment_shapes": len(inst), "recurring_admissible": len(considered), "considered": considered}
    return chosen, stats


def _holes_of(shape):
    for sub in shape[1]:
        if sub == HOLE:
            yield 1
        else:
            yield from _holes_of(sub)


def random_fragments(solutions: dict, domain: Domain, sizes: list, known_keys: set, exclude_shapes: set,
                     exclude_keys: set, seed: int, max_steps: int = 4, max_holes: int = 3, check=None,
                     tries: int = 400):
    """One lemma per entry of ``sizes``: a fragment instance of that size drawn at random (``seed``) from every
    fragment instance of the solutions whose shape is not in ``exclude_shapes``, generalized as one instance, with
    the filters of ``invent``."""
    inst = instances(solutions, max_steps)
    by_size = {}
    for shape in sorted(inst, key=shape_text):
        if shape in exclude_shapes:
            continue
        for name, f in inst[shape]:
            by_size.setdefault(f.size, []).append((shape, name, f))
    rng = random.Random(seed)
    chosen, keys, draws = [], set(exclude_keys), []
    var_sort = domain.var_sort
    for size in sizes:
        pool = by_size.get(size, [])
        got = None
        for _ in range(tries):
            if not pool:
                break
            shape, name, f = pool[rng.randrange(len(pool))]
            lem = build_lemma(shape, [f], domain, support=1)
            if lem is not None:
                lem.sources = (name,)
            ok, why, key = _admissible(lem, max_holes, known_keys, keys, var_sort)
            if ok and check is not None and not check(lem):
                ok, why = False, "refused by the checker"
            draws.append({"shape": shape_text(shape), "source": name, "size": size, "taken": ok, "why": why})
            if ok:
                keys.add(key)
                got = lem
                break
        if got is not None:
            chosen.append(got)
    return chosen, {"draws": draws}
