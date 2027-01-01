"""What an open question really is:  python -m rsi14.perfect.truth STUCK.json PANEL [HOW_MANY] [MOST_VARIABLES]

Works out of the law and the way to the question (perfect/stuck.py) the formula that the chain does not find, with sympy: a variable held at a place is put in, at the place without bound the limit is taken, and what a rule leaves is worked
out backwards. To be read by a person; open quantities of the world of life only.
"""
import json
import signal
import sys

import sympy as sp

from rsi14.perfect.common import W, enter

V = lambda j: sp.Symbol(f"v{j}", positive=True)
PLACE = [sp.Integer(0), sp.Integer(1), sp.Integer(2), None]
ONE = {4: lambda a: -a, 5: lambda a: 1 / a, 6: lambda a: a ** 2, 7: sp.sqrt, 8: sp.exp, 9: sp.log, 10: sp.sin, 11: sp.cos, 12: sp.tanh, 13: sp.asin}
TWO = {14: lambda a, b: a + b, 15: lambda a, b: a - b, 16: lambda a, b: a * b, 17: lambda a, b: a / b}
BACK1 = {4: lambda z: -z, 5: lambda z: 1 / z, 6: sp.sqrt, 7: lambda z: z ** 2, 8: sp.log, 9: sp.exp, 10: sp.asin, 11: sp.acos, 12: sp.atanh, 13: sp.sin}


class Late(Exception):
    pass


def within(seconds: int, f, *a):
    def late(*_):
        raise Late
    was = signal.signal(signal.SIGALRM, late)
    signal.alarm(seconds)
    try:
        return f(*a)
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, was)


def number(x: float):
    return sp.nsimplify(x, rational=True) if x == int(x) or abs(x * 1000 - round(x * 1000)) < 1e-12 else sp.Float(x, 6)


def law(q: dict):
    f = {"+": lambda a, b: a + b, "-": lambda a, b: a - b, "*": lambda a, b: a * b, "/": lambda a, b: a / b, "^": lambda a, b: a ** b}
    g = {"neg": lambda a: -a, "exp": sp.exp, "ln": sp.log, "sqrt": sp.sqrt, "sin": sp.sin, "cos": sp.cos, "tan": sp.tan, "tanh": sp.tanh, "abs": sp.Abs, "asin": sp.asin, "acos": sp.acos}
    st = []
    for w in q["text"].split():
        if w in f:
            b, a = st.pop(), st.pop()
            st.append(f[w](a, b))
        elif w in g:
            st.append(g[w](st.pop()))
        else:
            st.append(number(float(w[1:])) if w[0] == "#" else V(int(w)))
    e = st[0]
    if q.get("solve", (-1, 0))[0] >= 0:
        if not q["linear"]:
            return None
        x = V(q["solve"][0])
        a = e.subs(x, 0)
        e = a / (a - e.subs(x, 1))
    return e


def far(e, x):
    """The limit of e as x grows without bound."""
    t = sp.Symbol("t", positive=True)
    n, d = sp.fraction(sp.together(e.subs(x, 1 / t)))
    if n.is_polynomial(t) and d.is_polynomial(t):
        a, b = (min(sp.Poly(p, t).terms(), key=lambda m: m[0][0]) for p in (sp.expand(n), sp.expand(d)))
        return sp.oo if a[0][0] < b[0][0] else sp.Integer(0) if a[0][0] > b[0][0] else a[1] / b[1]
    return sp.limit(e, x, sp.oo)


def held(e, i: int, place: int):
    return e.subs(V(i), PLACE[place]) if place < 3 else far(e, V(i))


def truth(q: dict, way: list, steps: int):
    e, at = law(q), 0
    if e is None:
        return None
    for _ in range(steps):
        kind, i, place = (int(x) for x in way[at:at + 3])
        at += 3
        if kind == 1:
            e = held(e, i, place)
            continue
        if kind != 2:
            return None
        n, root, _, np_, _ = (int(x) for x in way[at:at + 5])
        places = [int(x) for x in way[at + 5:at + 11]]
        at += 11
        node = [way[at + 5 * k:at + 5 * k + 5] for k in range(n)]
        at += 5 * n
        part, v, on = [held(e, i, p) for p in places[:np_]], [], []
        for o, a, b, p, r in node:
            o, a, b = int(o), int(a), int(b)
            on.append(o == -2 or (o >= 4 and on[a]) or (o >= 14 and on[b]))
            v.append(None if on[-1] else V(i) if o == -1 else part[a] if o == -3 else number(p) if o == -5 else number(p) * v[a] + number(r) if o == -4 else {1: sp.Integer(1), 2: sp.Integer(2), 3: sp.pi}[o] if o < 4 else ONE[o](v[a]) if o < 14 else TWO[o](v[a], v[b]))
        z, k = e, root
        while int(node[k][0]) != -2:
            o, a, b, p, r = node[k]
            o, a, b = int(o), int(a), int(b)
            if o == -4:
                z, k = (z - number(r)) / number(p), a
            elif o < 14:
                z, k = BACK1[o](z), a
            elif on[a]:
                z, k = {14: lambda: z - v[b], 15: lambda: z + v[b], 16: lambda: z / v[b], 17: lambda: z * v[b]}[o](), a
            else:
                z, k = {14: lambda: z - v[a], 15: lambda: v[a] - z, 16: lambda: z / v[a], 17: lambda: v[a] / z}[o](), b
        e = sp.cancel(sp.together(z)) if len(str(z)) < 3000 else z
    return e


def short(e) -> str:
    """With names a, b, c for its variables, and as short as it gets in a few seconds."""
    e = min((f(e) for f in (lambda x: x, sp.factor, lambda x: sp.factor(sp.together(x)))), key=sp.count_ops)
    names = {s: sp.Symbol(chr(97 + k)) for k, s in enumerate(sorted(e.free_symbols, key=lambda s: int(s.name[1:])))}
    return str(e.subs(names)).replace("**", "^")


if __name__ == "__main__":
    w = enter()
    R = [r for r in json.load(open(sys.argv[1]))[sys.argv[2]] if r["right"] != 1 and r["open"]]
    many, most = int(sys.argv[3]) if len(sys.argv) > 3 else 20, int(sys.argv[4]) if len(sys.argv) > 4 else 8
    shown = 0
    for r in R:
        some = [o for o in r["open"] if o["n"] <= most and o["own"] >= 2000]
        if not some:
            continue
        o, q = max(some, key=lambda o: o["own"]), w["rows"][r["k"]]
        try:
            text = within(12, lambda: short(truth(q, o["way"], o["steps"])))
        except Late:
            text = "(takes too long to write down)"
        except Exception as x:
            text = "(" + type(x).__name__ + ")"
        print(f"{q['models'][0][-4:]} of {q['d']} variables; open: {o['n']} variables, {o['own'] / r['units']:.2f} of the units, {o['steps']} steps down:  {text[:230]}", flush=True)
        shown += 1
        if shown >= many:
            break
