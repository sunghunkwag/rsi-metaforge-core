"""What a joined value may still have to be done with. A join says: the quantity is the same with x at a place and y at e(x, y). Here is the list for "the same up to something": quantity = f(J, x, y), with J the
quantity at the joined point. The shortest ones, in elementary symbols, as the core reads them."""
from __future__ import annotations

import functools
import itertools

import numpy as np

from rsi11 import engine as E
from rsi13.engine import MAXN, tree_t

NEG, INV, SQ, SQRT, EXP, LOG = range(4, 10)
UNARY = (NEG, INV, SQ, SQRT, EXP, LOG)
J = ("w", 1)


def record(t, own: int, at: tuple = (), root2=None) -> np.ndarray:
    """A tree as the core reads it: ("x", j) a variable, ("w", 0) what stays the same, ("w", 1 + k) the quantity at the place at[k], ("number", v)."""
    r, n = np.zeros((), tree_t), [0]
    def go(t):
        kids = [go(k) for k in t[1:]] if t[0] not in ("x", "w", "number") else []
        op, a, b, v = (-1, t[1], 0, 0.0) if t[0] == "x" else ((-2, 0, 0, 0.0) if t[1] == 0 else (-3, t[1] - 1, 0, 0.0)) if t[0] == "w" else (-5, 0, 0, t[1]) if t[0] == "number" else (t[0], *(kids + [0, 0])[:2], 0.0)
        i = n[0]
        if i >= MAXN:
            raise ValueError("too long")
        r["op"][i], r["a"][i], r["b"][i], r["num"][2 * i] = op, a, b, v
        r["on"][i] = op == -2 or any(r["on"][k] for k in kids)
        n[0] += 1
        return i
    r["root"] = go(t)
    r["root2"] = go(root2) if root2 is not None else -1
    r["n"], r["own"], r["np"] = n[0], own, len(at)
    r["place"][:len(at)] = at
    return r


@functools.lru_cache(None)
def factors(most: int = 4) -> list:
    """Every f(J, x, y) of at most ``most`` symbols that names J once and x or y, once each, the shortest first."""
    X = np.random.default_rng(5).uniform(0.5, 3, (6, 3))
    def value(t):
        if t[0] == "w":
            return X[:, 0]
        if t[0] == "x":
            return X[:, 1 + t[1]]
        if len(t) == 1:
            return np.full(6, (1.0, 2.0, np.pi)[t[0] - 1])
        with np.errstate(all="ignore"):
            return E._F[t[0]](*(value(k) for k in t[1:]))
    key = lambda v: tuple("%.8g" % z for z in v) if np.isfinite(v).sum() >= 4 else None
    two = (E.ADD, E.SUB, E.MUL, E.DIV)
    C = {1: [(1,), (2,), ("x", 0), ("x", 1)]}
    C[2] = [(o, c) for o in UNARY for c in C[1][2:]]
    C[3] = [(o, a, b) for o in two for a in C[1] for b in C[1] if a != b or o == E.MUL]
    U, had, out = {1: [J]}, {key(value(J))}, []
    speaks = lambda t: t[0] == "x" or (len(t) > 1 and t[0] != "w" and any(speaks(k) for k in t[1:]))
    for k in range(2, most + 1):
        U[k], new = [], [(o, u) for o in UNARY for u in U[k - 1]]
        for i in range(1, k - 1):
            for u, c in itertools.product(U[k - 1 - i], C.get(i, [])):
                new += [(o, u, c) for o in two] + [(E.SUB, c, u), (E.DIV, c, u)]
        for u in new:
            g = key(value(u))
            if g and g not in had:
                had.add(g)
                U[k].append(u)
                if speaks(u):
                    out.append(u)
    return out


@functools.lru_cache(None)
def proposals(count: int = 16) -> np.ndarray:
    return np.stack([record(("x", 0), 2, (0,), u) for u in factors()[:count]])
