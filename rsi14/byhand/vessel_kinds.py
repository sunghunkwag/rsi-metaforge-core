"""Of which kind is a question about a process in a vessel (rsi14/data/vessel.py)?  python -m rsi14.byhand.vessel_kinds OUT.json

By rule, from the formula alone: all variables but the substance are put at numbers drawn by lot, and two draws have to say the same.

  level   as byhand/closed.py says: line, quadratic, power (the old symbols are enough); root (a polynomial of degree three or more), odd root (other powers, exponentials, logarithms)
  course  line (the substance changes at a rate that is a straight line in it: an exponential), quadratic (a polynomial of degree two: a tanh); curve: anything else, which has no formula in the old symbols but in special cases
  total   sum (a polynomial, or a sum of powers), logs (rational, and every factor below is of degree one or two: logarithms and arcs; or powers times whole powers of the logarithm, a polynomial times |x - c|, a rational
          function of one exponential with such factors below); area: anything else
"""
import collections
import json
import multiprocessing as mp
import signal
import sys

import numpy as np
import sympy as sp

from rsi14.byhand import closed as K
from rsi14.data import levels

X = K.X
ENOUGH = ("line", "quadratic", "power", "sum", "logs")           # the old symbols can say it


def rational(e) -> bool:
    return not any(f.has(X) for f in e.atoms(sp.Function)) and all(p.exp.is_integer for p in e.atoms(sp.Pow) if p.has(X))


def by_parts(e) -> bool:
    """Is it no rational function, and its integral still one of the old symbols' formulas?"""
    t, y = sp.Symbol("t", positive=True), sp.Symbol("y", positive=True)
    e = sp.expand(sp.expand_log(e, force=True))
    if not e.atoms(sp.exp, sp.Abs) and all(p.base == X and not p.exp.has(X) for p in e.atoms(sp.Pow) if p.has(X) and p.base.func != sp.log) and all(f.args[0] == X for f in e.atoms(sp.log) if f.has(X)):
        return all(sp.simplify(z.subs(sp.log(X), 1) / z.subs(sp.log(X), 1).subs(X, 1) / X ** sp.simplify(sp.log(z.subs(sp.log(X), 1) / z.subs(sp.log(X), 1).subs(X, 1)).subs(X, sp.E))) == 1 for z in sp.Add.make_args(e))
    bars = [f for f in e.atoms(sp.Abs) if f.has(X)]
    if len(bars) == 1 and bars[0].args[0].is_polynomial(X) and sp.degree(bars[0].args[0], X) == 1:
        return e.subs(bars[0], t).is_polynomial(X, t)
    ways = {sp.Poly(f.args[0], X).all_coeffs()[0] for f in e.atoms(sp.exp) if f.has(X) and f.args[0].is_polynomial(X) and sp.degree(f.args[0], X) == 1}
    if len(ways) == 1:
        c = next(iter(ways))
        u = sp.cancel(sp.together(e.replace(lambda z: z.func == sp.exp and z.has(X), lambda z: sp.exp(z.args[0] - c * X) * y))) if all(f.args[0].is_polynomial(X) for f in e.atoms(sp.exp) if f.has(X)) else X
        return not u.has(X) and rational_in(u, y) and all(p.degree() <= 2 for p, _ in sp.Poly(sp.fraction(u)[1], y).factor_list()[1])
    return False


def rational_in(u, y) -> bool:
    return all(z.is_polynomial(y) for z in sp.fraction(u))


def kind(q: dict, rng) -> str:
    if q["ask"] == "level":
        return {"1": "line", "2": "quadratic", "power": "power", "3+": "root", "odd": "odd root"}.get(K.kind(q, rng), "unsorted")
    e, _ = K.equation({**q, "d": q["d"] + 2}, rng)
    if q["ask"] == "course":
        if not rational(e):
            return "curve"
        n, d = sp.fraction(sp.cancel(sp.together(e)))
        return {1: "line", 2: "quadratic"}.get(sp.Poly(n, X).degree(), "curve") if not d.has(X) else "curve"
    if not rational(e):
        terms = sp.Add.make_args(sp.expand(sp.powdenest(sp.expand(e), force=True)))
        sums = all(not (t / X ** sp.degree_list(t, gens=X)[0] if t.is_polynomial(X) else sp.simplify(t / t.subs(X, 1) / X ** sp.simplify(sp.log(t / t.subs(X, 1)).subs(X, sp.E)))).has(X) for t in terms) and not e.atoms(sp.Function)
        return "sum" if sums else "logs" if by_parts(e) else "area"
    d = sp.fraction(sp.cancel(sp.together(e)))[1]
    if not d.has(X):
        return "sum"
    return "logs" if all(p.degree() <= 2 for p, _ in sp.Poly(d, X).factor_list()[1]) else "area"


def job(k):
    out = []
    signal.signal(signal.SIGALRM, K.late)
    for z in range(2):
        signal.alarm(6)
        try:
            out.append(kind(ROWS[k], np.random.default_rng([k, z, 7])))
        except K.Late:
            out.append("late")
        except Exception as x:
            out.append("error " + type(x).__name__)
        finally:
            signal.alarm(0)
    return out


if __name__ == "__main__":
    ROWS = levels.load("vessel.json.xz")
    with mp.get_context("fork").Pool(4) as p:
        R = p.map(job, range(len(ROWS)), chunksize=8)
    json.dump(R, open(sys.argv[1], "w"))
    for ask in ("level", "course", "total"):
        print(ask, collections.Counter(a if a == b else f"{a} or {b}" for (a, b), q in zip(R, ROWS) if q["ask"] == ask).most_common())
