"""Lemma invention, attempt 3: every fragment generalized to the most general statement its steps allow (Track A;
instruction 34).

Domain-independent, like ``invention.py`` (whose fragments, lemma record, filters and statement keys it uses
unchanged) and ``invention_select.py`` (whose trial, utility and selection attempt 3 keeps unchanged). Nothing here
names a domain.

**Why.** Attempt 2 (``rsi6/results/lemma_invention_20261212/``) kept 16 of 694 candidates by their cited use on other
training problems; 13 of the 16 came from a fragment shape seen in one solution only. Attempts 1 and 2 generalized a
shape by anti-unifying its observed instances (``invention.antiunify``: the most specific generalization), so a shape
seen once became its single instance with its variables renamed. Such a lemma keeps every subterm that instance
happened to carry, including subterms that the fragment's own steps do not need, and it applies only where those
subterms recur.

**The generalization of attempt 3** (explanation-based generalization: Mitchell, Keller and Kedar-Cabelli, 1986;
Mooney and Bennett, 1986). For one fragment of a solution (its operations in their tree, holes marked):

1. every step's operation is instantiated with fresh variables, one for each of its parameters, of the parameter's
   sort (``Domain.param_sorts``, ``Domain.instantiate``): each step becomes the operation's own schema;
2. the fragment's wiring is the only constraint: wherever a step fills a premise of its parent, the step's result
   must equal that premise; these equations are solved by syntactic unification with the occurs check; variables
   are sorted, and two variables of different sorts are never identified;
3. the most general unifier, applied to the schemas, gives the lemma: its premises are the terms of the holes, in
   pre-order; its conclusion is the root's result; its proof is the fragment's operations with the unified
   parameters. Variables are then renamed canonically by sort, as ``invention.build_lemma`` does.

The statement depends on the shape alone (which operations, wired how), not on the instances observed: every
instance of the shape is a substitution instance of it (``instance_of``), so the lemma applies wherever any instance
of the shape could, and wherever else the same steps would. A variable that occurs only inside the proof (a step's
parameter that neither a premise nor the conclusion fixes) stays a variable of the proof; the domain decides whether
such a proof is acceptable (its checker is run on every lemma).
"""
from __future__ import annotations

import random

from rsi6.learner.invention import (Lemma, _Var, _admissible, _rename_term, _vars_in_order, instances, shape_text)


# ---- unification over terms whose variables carry their sort -----------------------------------------------------
def _walk(t, S: dict):
    while isinstance(t, str) and t in S:
        t = S[t]
    return t


def _occurs(v, t, S: dict) -> bool:
    stack = [t]
    while stack:
        x = _walk(stack.pop(), S)
        if isinstance(x, str):
            if x == v:
                return True
        else:
            stack.extend(x[1:])
    return False


def unify(a, b, S: dict) -> bool:
    """Extend the substitution ``S`` (variable -> term) so that ``a`` and ``b`` become equal; ``False`` if they cannot
    (a clash of constructors, the occurs check, or two variables whose sorts are known and differ). Terms: a variable is
    a ``str`` (with a ``sort`` attribute when it was made here), anything else is ``(constructor, arg, ...)``."""
    stack = [(a, b)]
    while stack:
        x, y = stack.pop()
        x, y = _walk(x, S), _walk(y, S)
        xs, ys = isinstance(x, str), isinstance(y, str)
        if xs and ys:
            if x == y:
                continue
            sx, sy = getattr(x, "sort", None), getattr(y, "sort", None)
            if sx is not None and sy is not None and sx != sy:
                return False
            S[x] = y
            continue
        if xs:
            if _occurs(x, y, S):
                return False
            S[x] = y
            continue
        if ys:
            if _occurs(y, x, S):
                return False
            S[y] = x
            continue
        if x[0] != y[0] or len(x) != len(y):
            return False
        stack.extend(zip(x[1:], y[1:]))
    return True


def resolve(t, S: dict):
    """``t`` with the substitution applied all the way down."""
    t = _walk(t, S)
    if isinstance(t, str):
        return t
    return (t[0],) + tuple(resolve(c, S) for c in t[1:])


def match(general, specific, theta: dict) -> bool:
    """One-way matching: extend ``theta`` so that ``general`` under it equals ``specific`` (variables of ``specific``
    are constants here)."""
    if isinstance(general, str):
        held = theta.get(general)
        if held is None:
            theta[general] = specific
            return True
        return held == specific
    if isinstance(specific, str) or general[0] != specific[0] or len(general) != len(specific):
        return False
    return all(match(g, s, theta) for g, s in zip(general[1:], specific[1:]))


def instance_of(specific, general) -> bool:
    """Whether the statement ``specific`` (premises, conclusion) is a substitution instance of ``general``, premises
    taken in order (two lemmas of one shape have their holes in the same order)."""
    (sp, sc), (gp, gc) = specific, general
    if len(sp) != len(gp):
        return False
    theta = {}
    return match(gc, sc, theta) and all(match(g, s, theta) for g, s in zip(gp, sp))


# ---- the most general lemma of a fragment ----------------------------------------------------------------------------
def build_general(frag, domain, support: int = 1):
    """The most general lemma whose proof is the fragment's operations wired as in the fragment, or ``None`` if it
    cannot be made (the wiring has no unifier, or there are not enough variable names of a sort)."""
    steps = frag.steps()                                     # pre-order
    fresh, k = [], 0
    for s in steps:
        ps = []
        for sort in domain.param_sorts(s.op):
            v = _Var(f"?{k}")
            v.sort = sort
            k += 1
            ps.append(v)
        fresh.append(tuple(ps))
    inst = [domain.instantiate(s.op, ps) for s, ps in zip(steps, fresh)]
    order = iter(range(len(steps)))
    holes, eqs = [], []

    def walk(f):
        i = next(order)
        if steps[i] is not f.node:
            raise RuntimeError("the fragment's pre-order is not its steps' order")
        prem = inst[i][0]
        for j, kid in enumerate(f.kids):
            if kid is None:
                holes.append((i, j))
            else:
                c = walk(kid)
                eqs.append((inst[c][1], prem[j]))
        return i

    walk(frag)
    S = {}
    for a, b in eqs:
        if not unify(a, b, S):
            return None
    gsteps = [(s.op, tuple(resolve(p, S) for p in ps)) for s, ps in zip(steps, fresh)]
    premises = [resolve(inst[i][0][j], S) for i, j in holes]
    conclusion = resolve(inst[0][1], S)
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
        sort = getattr(v, "sort", None) or domain.var_sort(v)
        pool_ = pools.setdefault(sort, list(domain.var_names(sort)))
        if not pool_:
            return None
        m[v] = pool_.pop(0)
    steps_out = [(op, tuple(_rename_term(t, m) for t in params)) for op, params in gsteps]
    premises = [_rename_term(t, m) for t in premises]
    conclusion = _rename_term(conclusion, m)
    return Lemma(frag.shape(), steps_out, holes, premises, conclusion, support, ())


def pool(solutions: dict, domain, known_keys: set, max_steps: int = 4, max_holes: int = 3):
    """Every admissible candidate, one per fragment shape of the solutions (2 to ``max_steps`` steps), each the most
    general lemma of its shape (``build_general``), with the filters of attempts 1 and 2 (at most ``max_holes``
    premises, a conclusion that is not one of them, a statement not already in the library). Shapes that give the same
    statement (up to names and premise order) give one candidate, made from the shape with the larger support (then
    the smaller shape text); its sources are every solution any of those shapes occurs in. Returns the candidates in
    the order of their shape text and a record of every shape considered."""
    inst = instances(solutions, max_steps)
    by_key, considered = {}, []
    for shape in sorted(inst, key=shape_text):
        occ = inst[shape]
        names = sorted({name for name, _ in occ})
        lem = build_general(occ[0][1], domain, len(names))
        ok, why, key = _admissible(lem, max_holes, known_keys, set(), domain.var_sort)
        considered.append({"shape": shape_text(shape), "support": len(names), "size": lem.size if lem else None,
                           "admissible": ok, "why": why})
        if not ok:
            continue
        lem.sources = tuple(names)
        held = by_key.get(key)
        if held is None:
            by_key[key] = [lem, set(names)]
            continue
        held[1] |= set(names)
        if (lem.support, shape_text(held[0].shape)) > (held[0].support, shape_text(lem.shape)):
            held[0] = lem
    out = []
    for lem, names in by_key.values():
        lem.sources = tuple(sorted(names))
        out.append(lem)
    out.sort(key=lambda x: shape_text(x.shape))
    return out, {"fragment_shapes": len(inst), "considered": considered, "candidates": len(out)}


def random_fragments(solutions: dict, domain, sizes: list, known_keys: set, exclude_shapes: set, exclude_keys: set,
                     seed: int, max_steps: int = 4, max_holes: int = 3, check=None, tries: int = 400):
    """The control of attempt 3: one lemma per entry of ``sizes``, a fragment instance of that size drawn at random
    (``seed``) from every fragment instance of the solutions whose shape is not in ``exclude_shapes``, generalized the
    same way as the kept lemmas (``build_general``), with the same filters (``invention.random_fragments`` with the
    generalization of this attempt)."""
    inst = instances(solutions, max_steps)
    by_size = {}
    for shape in sorted(inst, key=shape_text):
        if shape in exclude_shapes:
            continue
        for name, f in inst[shape]:
            by_size.setdefault(f.size, []).append((shape, name, f))
    rng = random.Random(seed)
    chosen, keys, draws = [], set(exclude_keys), []
    for size in sizes:
        pool_ = by_size.get(size, [])
        got = None
        for _ in range(tries):
            if not pool_:
                break
            shape, name, f = pool_[rng.randrange(len(pool_))]
            lem = build_general(f, domain, support=1)
            if lem is not None:
                lem.sources = (name,)
            ok, why, key = _admissible(lem, max_holes, known_keys, keys, domain.var_sort)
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


__all__ = ["unify", "resolve", "match", "instance_of", "build_general", "pool", "random_fragments"]
