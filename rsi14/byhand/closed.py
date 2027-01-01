"""Of which kind is a level, and can it be written down with the old symbols?  python -m rsi14.byhand.closed OUT.json

All variables but the one asked for are put at numbers drawn by lot (whole over whole numbers, nothing is rounded). What is left is an equation in one unknown. It is brought to a polynomial: powers that are no whole numbers by
taking a root of the unknown as the new unknown, one root of a straight line by taking that root as the new unknown. Then the factor that has the level as a root is looked at:

  1  a straight line   2  a quadratic equation, also one in a power of the unknown   power  two terms only: a pure power     -> the old symbols are enough
  3+  a polynomial of degree three or more, whole powers only       odd  powers that are no whole numbers, exponentials, logarithms       -> the old symbols are not enough
"""
import collections
import json
import multiprocessing as mp
import signal
import sys
from fractions import Fraction

import numpy as np
import sympy as sp

from rsi14.data import levels
from rsi14.engine import Law

X, Y = sp.Symbol("x", positive=True), sp.Symbol("y", positive=True)
UN = {"exp": sp.exp, "ln": sp.log, "sqrt": sp.sqrt, "sin": sp.sin, "cos": sp.cos, "tan": sp.tan, "tanh": sp.tanh, "abs": sp.Abs, "asin": sp.asin, "acos": sp.acos}


class Late(Exception):
    pass


def late(*_):
    raise Late


def number(v) -> sp.Rational:
    return sp.Rational(Fraction(v).limit_denominator(10 ** 6))


def equation(q: dict, rng):
    """(the formula with everything but the unknown put at numbers, those numbers)"""
    at = {j: sp.Rational(int(rng.integers(5, 30)), 10) for j in range(q["d"])}
    st = []
    for w in q["text"].split():
        if w in "+-*/^":
            b, a = st.pop(), st.pop()
            if w == "^" and not a.has(X) and not b.has(X):
                st.append(a ** b if b.is_integer else number(float(a ** b)))
            else:
                st.append({"+": lambda: a + b, "-": lambda: a - b, "*": lambda: a * b, "/": lambda: a / b, "^": lambda: a ** b}[w]())
        elif w == "neg":
            st.append(-st.pop())
        elif w in UN:
            a = st.pop()
            st.append(UN[w](a) if a.has(X) else number(float(UN[w](a))))
        elif w[0] == "#":
            st.append(number(float(w[1:])))
        else:
            st.append(X if int(w) == q["solve"][0] else at[int(w)])
    return st[0], at


def kind(q: dict, rng) -> str:
    e, at = equation(q, rng)
    x = np.array([[float(at[j]) for j in range(q["d"])]])
    level = float(Law(q["text"], q["d"], solve=q["solve"]).values(x)[0])
    if not np.isfinite(level):
        return "none"
    whole, back = True, lambda y: y                              # is the unknown still itself?; the level in the new unknown
    powers = [p for p in e.atoms(sp.Pow) if p.has(X) and not p.exp.is_integer]
    if e.atoms(sp.exp, sp.log, sp.sin, sp.cos, sp.tan, sp.tanh, sp.asin, sp.acos, sp.Abs) and any(f.has(X) for f in e.atoms(sp.Function)) or any(p.exp.has(X) for p in powers):
        return "odd"
    if powers:
        whole = False
        sums = {p.base for p in powers if p.base != X}
        if not sums:
            n = sp.ilcm(1, *[p.exp.q for p in powers])
            e, back = e.subs(X, Y ** n), lambda y: y ** (1 / float(n))
            e = sp.powdenest(e, force=True)
        elif len(sums) == 1 and all(p.base != X for p in powers) and sp.Poly(s := next(iter(sums)), X).degree() == 1:
            n, (a, b) = sp.ilcm(1, *[p.exp.q for p in powers]), sp.Poly(s, X).all_coeffs()
            e, back = e.subs(X, (Y ** n - b) / a), lambda y: float(a * sp.Float(y) + b) ** (1 / float(n))
            e = sp.powdenest(sp.simplify(e), force=True)
        else:
            return "odd"
    e = e.subs(X, Y)
    if any(not p.exp.is_integer for p in e.atoms(sp.Pow) if p.has(Y)):
        return "odd"
    p = sp.Poly(sp.fraction(sp.together(e))[0], Y)
    y = back(level)
    best = min((f for f, _ in p.factor_list()[1]), key=lambda f: abs(float(f.eval(sp.Float(y, 40)))) / (float(sum(abs(c) * sp.Float(y, 40) ** m[0] for m, c in f.terms())) or 1))
    m = sorted(t[0] for t, c in best.terms())
    d = best.degree()
    if len(m) == 2:
        return "1" if d == 1 else "power"
    if len(m) == 3 and m[2] - m[1] == m[1] - m[0]:
        return "2"
    return "3+" if whole else "odd"


def job(k):
    out = []
    signal.signal(signal.SIGALRM, late)
    for z in range(2):
        signal.alarm(6)
        try:
            out.append(kind(ROWS[k], np.random.default_rng([k, z])))
        except Late:
            out.append("late")
        except Exception as x:
            out.append("error " + type(x).__name__)
        finally:
            signal.alarm(0)
    return out


if __name__ == "__main__":
    ROWS = levels.load("levels.json.xz")
    with mp.get_context("fork").Pool(4) as p:
        R = p.map(job, range(len(ROWS)), chunksize=8)
    json.dump(R, open(sys.argv[1], "w"))
    print(collections.Counter(a if a == b else f"{a} or {b}" for a, b in R).most_common(40))
    print("rows that are marked linear:", collections.Counter(a for (a, b), q in zip(R, ROWS) if q["linear"]).most_common(8))
