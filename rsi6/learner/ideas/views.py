"""Idea 1 of 2026-12-07: a learner that grows its ways of looking, not its solver.

The solver is ``d1``'s and is not changed: one greedy construction that takes, step by step, a
variable from a short list and an option for it, then the incumbent's random changes of the answer
while units are left. What the learner acquires is a **view**: how it looks at the step, as two
small expressions built from primitive operations over what the problem's interface shows at that
step (the descriptors of ``d1``: the exact change of the soft and hard totals each option would
make, its use, its relation to the option taken last, the attributes of options and variables,
by generic names only).

* ``o``, over the descriptors of the options of the variable being assigned: the option with the
  largest value is taken;
* ``v``, over three descriptors of each variable on the short list (``feasible``: options free of a
  new hard violation; ``best``: its best combined change; ``regret``: the gap to its second best):
  the variable with the largest value is assigned next.

``d1``'s own way of looking, with nothing learned, is the view ``PRIOR`` (its starting weights,
written as an expression, and no preference among variables).

Acquiring is an evolutionary search over views, under the incumbent's accounting of units: a
population of ``POP`` views is constructed on ``BATCH`` training problems per round and ranked as
``d1`` ranks policies; the better half is kept and the other half is replaced by changed copies
(a subtree replaced, an operation or a name changed, a constant scaled, an operation wrapped
around, two views crossed). Survivors are measured again on every round, and the view with the
best mean rank over at least two rounds is checked against ``PRIOR`` on the held-back problems and
kept only if it does better there.

**The library.** Views that won their check are kept in the memory the kernel hands from one run to
the next (``memory["views"]``, at most ``LIBRARY`` of them, the newest first). A run starts its
population from the library as well as from ``PRIOR``. A view that names a descriptor the problem
does not have reads zeros there.
"""
from __future__ import annotations

import json
import math

import numpy as np

from rsi6.kernel.problem import BudgetExhausted
from rsi6.learner import learner as base

POP = 16
BATCH = 2
LIBRARY = 32
MAX_NODES = 25
MAX_DEPTH = 5
UNARY = ("neg", "abs", "sq", "rank", "step")
BINARY = ("add", "sub", "mul", "max", "min")
CONSTS = (-6.0, -3.0, -2.0, -1.0, -0.5, 0.5, 1.0, 2.0)
VAR_NAMES = ("feasible", "best", "regret")
TINY = 1e-12

PRIOR = {"o": ["add", ["mul", ["const", -1.0], ["var", "dsoft"]],
               ["add", ["mul", ["const", -6.0], ["var", "viol"]], ["mul", ["const", -3.0], ["var", "dhard"]]]],
         "v": None}


# ---- expressions ---------------------------------------------------------------------------------
def evaluate(expr, columns: dict, n: int) -> np.ndarray:
    """The value of an expression for ``n`` items; ``columns`` maps descriptor names to arrays."""
    op = expr[0]
    if op == "var":
        col = columns.get(expr[1])
        return np.zeros(n) if col is None else col
    if op == "const":
        return np.full(n, float(expr[1]))
    if op in UNARY:
        x = evaluate(expr[1], columns, n)
        if op == "neg":
            return -x
        if op == "abs":
            return np.abs(x)
        if op == "sq":
            return x * x
        if op == "step":
            return (x > TINY).astype(float)
        order = np.argsort(np.argsort(x, kind="stable"), kind="stable").astype(float)     # rank
        return order / max(n - 1, 1)
    a, b = evaluate(expr[1], columns, n), evaluate(expr[2], columns, n)
    if op == "add":
        return a + b
    if op == "sub":
        return a - b
    if op == "mul":
        return a * b
    if op == "max":
        return np.maximum(a, b)
    return np.minimum(a, b)


def nodes(expr) -> int:
    if expr is None:
        return 0
    if expr[0] in ("var", "const"):
        return 1
    return 1 + sum(nodes(e) for e in expr[1:])


def depth(expr) -> int:
    if expr is None:
        return 0
    if expr[0] in ("var", "const"):
        return 1
    return 1 + max(depth(e) for e in expr[1:])


def names_in(expr) -> set:
    if expr is None:
        return set()
    if expr[0] == "var":
        return {expr[1]}
    if expr[0] == "const":
        return set()
    return set().union(*(names_in(e) for e in expr[1:]))


def key(view: dict) -> str:
    return json.dumps(view, sort_keys=True)


def size(view: dict) -> int:
    return nodes(view["o"]) + nodes(view.get("v"))


def _random_tree(rng, names, depth_left: int):
    if depth_left <= 1 or rng.random() < 0.35:
        if rng.random() < 0.75 and names:
            return ["var", str(names[int(rng.integers(len(names)))])]
        return ["const", float(CONSTS[int(rng.integers(len(CONSTS)))])]
    if rng.random() < 0.3:
        return [str(UNARY[int(rng.integers(len(UNARY)))]), _random_tree(rng, names, depth_left - 1)]
    return [str(BINARY[int(rng.integers(len(BINARY)))]), _random_tree(rng, names, depth_left - 1),
            _random_tree(rng, names, depth_left - 1)]


def _paths(expr, here=()):
    yield here
    if expr[0] not in ("var", "const"):
        for i, sub in enumerate(expr[1:], start=1):
            yield from _paths(sub, here + (i,))


def _get(expr, path):
    for i in path:
        expr = expr[i]
    return expr


def _put(expr, path, new):
    if not path:
        return new
    out = list(expr)
    out[path[0]] = _put(expr[path[0]], path[1:], new)
    return out


def mutate(expr, rng, names):
    """One changed copy of an expression."""
    if expr is None:
        return _random_tree(rng, names, 2)
    paths = list(_paths(expr))
    path = paths[int(rng.integers(len(paths)))]
    node = _get(expr, path)
    kind = rng.random()
    if kind < 0.35:                                               # a subtree replaced
        new = _random_tree(rng, names, 3)
    elif kind < 0.6:                                              # an operation, a name or a constant changed
        if node[0] == "var":
            new = ["var", str(names[int(rng.integers(len(names)))])] if names else node
        elif node[0] == "const":
            new = ["const", float(round(node[1] * float(rng.choice([0.5, 1.5, -1.0])), 4))]
        elif node[0] in UNARY:
            new = [str(UNARY[int(rng.integers(len(UNARY)))]), node[1]]
        else:
            new = [str(BINARY[int(rng.integers(len(BINARY)))]), node[1], node[2]]
    elif kind < 0.8:                                              # scaled
        new = ["mul", ["const", float(CONSTS[int(rng.integers(len(CONSTS)))])], node]
    else:                                                         # an operation wrapped around, with a new term
        new = [str(BINARY[int(rng.integers(len(BINARY)))]), node, _random_tree(rng, names, 2)]
    return _put(expr, path, new)


def cross(a, b, rng):
    """``a`` with one subtree taken from ``b``."""
    if a is None or b is None:
        return a if b is None else b
    pa = list(_paths(a))
    pb = list(_paths(b))
    return _put(a, pa[int(rng.integers(len(pa)))], _get(b, pb[int(rng.integers(len(pb)))]))


def fits(view: dict) -> bool:
    return all(depth(view[k]) <= MAX_DEPTH for k in ("o", "v")) and size(view) <= MAX_NODES


# ---- the construction ------------------------------------------------------------------------------
def construct(P, layout, view: dict, rng, shortlist: int, hold=None):
    """``d1``'s construction, with the view in place of its weights. ``(totals, answer)``."""
    names = layout.opt_names
    s = P.start()
    if hold is not None:
        hold.append(s)
    ctx = base.Context(P, layout)
    zero_v1 = np.zeros(layout.n_var1)
    for step in range(P.n_vars):
        U = P.unassigned(s)
        allowed = P.allowed(s)
        if len(U) > 1:
            score = (base._var1_features(P, layout, ctx, U) @ zero_v1 if layout.n_var1 else np.zeros(len(U)))
            score = score + 1e-9 * rng.random(len(U))
            if len(U) > shortlist:
                pick = np.argpartition(-score, shortlist - 1)[:shortlist]
                pick = pick[np.argsort(-score[pick], kind="stable")]
            else:
                pick = np.argsort(-score, kind="stable")
            short = U[pick]
            D = P.candidates(s, short)
            if len(short) > 1 and view.get("v") is not None and layout.n_var2:
                V = base._var2_features(layout, D, allowed)
                value = evaluate(view["v"], dict(zip(VAR_NAMES, V.T)), len(short))
                value = np.where(np.isfinite(value), value, -np.inf) + 1e-9 * rng.random(len(short))
                i = int(np.argmax(value))
            else:
                i = 0
            v, Dv = int(short[i]), D[i]
        else:
            v = int(U[0])
            Dv = P.candidates(s, U)[0]
        if P.domain is not None:
            allowed = allowed & P.domain[v]
        F = base._opt_features(P, layout, ctx, s, v, Dv, allowed, step)
        value = evaluate(view["o"], dict(zip(names, F.T)), P.n_opts)
        value = np.where(np.isfinite(value), value, -np.inf)
        value = np.where(allowed, value + 1e-9 * rng.random(P.n_opts), -np.inf)
        if not np.isfinite(value).any():
            value = np.where(allowed, rng.random(P.n_opts), -np.inf)
        o = int(np.argmax(value))
        P.assign(s, v, o)
        ctx.update(P, layout, s, v, o)
    return P.totals(s), P.assignment(s)


class Learner(base.Learner):
    """``d1`` with views in place of weights (see the module's description)."""

    def acquire(self, problems, rng, memory=None):
        memory = dict(memory or {})
        library = [v for v in memory.get("views", []) if isinstance(v, dict) and "o" in v]
        if problems[0].kind == "predict":
            capability, _, report = super().acquire(problems, rng, None)
            return capability, dict(memory, views=library), report
        capability, report, won = self._search(problems, rng, library)
        if won is not None:
            library = [won] + [v for v in library if key(v) != key(won)]
        return capability, dict(memory, views=library[:LIBRARY]), report

    def _search(self, problems, rng, library):
        v = self.v
        meter = problems[0].meter
        layouts = [base.Layout(P, v) for P in problems]
        names = sorted(set(layouts[0].opt_names))
        shortlist = int(v["shortlist"])
        n = len(problems)
        order = rng.permutation(n)
        n_check = min(max(1, int(round(v["assess.holdback"] * n))), n - 1) if n > 1 else 0
        check, fit = order[:n_check], order[n_check:]
        reserve = 3.0 * sum(self._cost(problems[i], shortlist) for i in check)
        fit_cost = np.array([self._cost(problems[i], shortlist) for i in fit])
        report = {"form": "assign", "rounds": 0, "constructions": 0, "library_in": len(library), "learned": False,
                  "failed": None}
        population = [PRIOR] + [w for w in library[:POP // 2]]
        while len(population) < POP:
            population.append({"o": mutate(PRIOR["o"], rng, names), "v": mutate(None, rng, list(VAR_NAMES))
                               if rng.random() < 0.5 else None})
        population = [p if fits(p) else PRIOR for p in population]
        record = {}                                                  # view key -> [sum of ranks, rounds]
        batch = min(BATCH, len(fit))
        try:
            while len(fit) > 0:
                chosen = rng.choice(len(fit), size=batch, replace=False)
                if meter.left() - reserve < len(population) * fit_cost[chosen].sum():
                    break
                sub = [problems[fit[i]] for i in chosen]
                lay = [layouts[fit[i]] for i in chosen]
                keys = np.zeros((len(population), len(sub), 2))
                for c, view in enumerate(population):
                    for i, (P, L) in enumerate(zip(sub, lay)):
                        totals, _ = construct(P, L, view, rng, shortlist)
                        keys[c, i] = base._key(totals, P)
                fitness = self._fitness(keys)
                report["rounds"] += 1
                report["constructions"] += len(population) * len(sub)
                for view, f in zip(population, fitness):
                    r = record.setdefault(key(view), [0.0, 0, view])
                    r[0] += float(f)
                    r[1] += 1
                ranked = [population[i] for i in np.argsort(-fitness, kind="stable")]
                keep = ranked[:POP // 2]
                children = []
                while len(keep) + len(children) < POP:
                    a = keep[int(rng.integers(len(keep)))]
                    if rng.random() < 0.2 and len(keep) > 1:
                        b = keep[int(rng.integers(len(keep)))]
                        child = {"o": cross(a["o"], b["o"], rng), "v": cross(a.get("v"), b.get("v"), rng)}
                    elif rng.random() < 0.7:
                        child = {"o": mutate(a["o"], rng, names), "v": a.get("v")}
                    else:
                        child = {"o": a["o"], "v": mutate(a.get("v"), rng, list(VAR_NAMES))}
                    if fits(child):
                        children.append(child)
                population = keep + children
        except BudgetExhausted:
            report["failed"] = "the budget ended inside a construction"
        tried = [(r[0] / r[1], r[1], r[2]) for r in record.values() if r[1] >= 2 and key(r[2]) != key(PRIOR)]
        if not tried:
            tried = [(r[0] / r[1], r[1], r[2]) for r in record.values() if key(r[2]) != key(PRIOR)]
        if report["rounds"] == 0 or not tried:
            report["failed"] = report["failed"] or "the budget did not allow one round"
            return {"kind": "view", "view": PRIOR, "learned": False}, report, None
        best = max(tried, key=lambda x: (x[0], x[1]))[2]
        report["best"] = best
        if n_check == 0:
            return {"kind": "view", "view": best, "learned": True}, dict(report, learned=True), best
        try:
            held = [problems[i] for i in check]
            held_lay = [layouts[i] for i in check]
            if meter.left() < 2 * sum(self._cost(P, shortlist) for P in held):
                report["failed"] = "no budget left for the held-back check"
                return {"kind": "view", "view": PRIOR, "learned": False}, report, None
            keys = np.zeros((2, len(held), 2))
            for c, view in enumerate((PRIOR, best)):
                for i, (P, L) in enumerate(zip(held, held_lay)):
                    totals, _ = construct(P, L, view, rng, shortlist)
                    keys[c, i] = base._key(totals, P)
            f = self._fitness(keys)
            if f[1] > f[0]:
                report["learned"] = True
                return {"kind": "view", "view": best, "learned": True}, report, best
            report["failed"] = "the view did not beat the starting view on the held-back problems"
        except BudgetExhausted:
            report["failed"] = "the budget ended inside the held-back check"
        return {"kind": "view", "view": PRIOR, "learned": False}, report, None

    def apply(self, capability, problem, rng):
        if problem.kind == "predict" or not capability or capability.get("kind") != "view":
            return super().apply(capability, problem, rng)
        P, v = problem, self.v
        if P.start_answer is not None:
            return super().apply(None, problem, rng)
        layout = base.Layout(P, v)
        shortlist = int(v["shortlist"])
        if not P.ordered:
            while shortlist > 1 and self._cost(P, shortlist) > P.meter.left():
                shortlist //= 2
        hold = []
        try:
            totals, answer = construct(P, layout, capability["view"], rng, shortlist, hold=hold)
        except BudgetExhausted:
            return base._finish_arbitrarily(P, hold[0] if hold else None)
        return self._improve(None, P, rng, answer, base._key(totals, P))
