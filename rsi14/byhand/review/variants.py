"""Programs near a found one: every symbol of it may be replaced by any other that takes as many arguments (the way of running too, if it has a start as well); with edits=True one symbol may also be put in or taken out.
Distinct functions only, with the prints of byhand/programs.c, and only programs that the lists would hold (a loop or a true limit that names what it has to)."""
import ctypes, itertools, sys
import numpy as np
from rsi14.byhand import programs as P, price as R

LEAF = ["z", "s", "h", "w", "v", "0", "1", "2", "pi"]
ONE = ["neg", "inv", "sq", "sqrt", "exp", "log", "sin", "cos", "tanh", "asin", "f"]
TWO = ["+", "-", "*", "/"]
WAYS3 = ["until", "for", "from"]
SAME = {**{x: LEAF for x in LEAF}, **{x: ONE for x in ONE}, **{x: TWO for x in TWO}, **{x: WAYS3 for x in WAYS3}, "lim": ["lim"]}

_U = P.Language()
_BAG = _U.bag(0, 1000)                                            # only for its prints

def nodes(t, at=()):
    yield at, t[0]
    for i, k in enumerate(t[1:]):
        yield from nodes(k, at + (i,))

def put(t, at, new):
    if not at:
        return new
    i = at[0]
    return t[:1 + i] + (put(t[1 + i], at[1:], new),) + t[2 + i:]

def get(t, at):
    for i in at:
        t = t[1 + i]
    return t

def has(t):
    return {s for _, s in nodes(t)}

def holds(t):
    """Would it stand in the lists?"""
    way, body, start = t[0], t[-1], t[1] if len(t) == 3 else None
    if way not in ("lim", "until", "for", "from") or has(body) & set(P.WAYS) or (start is not None and has(start) & set(P.WAYS)):
        return False
    b = has(body)
    if "f" not in b:
        return False
    if way == "lim":
        return "h" in b and not b & {"z", "s"}
    if has(start) & {"z", "s", "h"}:
        return False
    if way == "until":
        return "z" in b and "s" not in b
    return "z" in b and "h" in b

def print_of(t):
    way, body, start = t[0], P.text_of(t[-1]), P.text_of(t[1]) if len(t) == 3 else ""
    return way, _BAG.print_of(way, start, body)

def shells(trees, most, edits=False, limit=10 ** 7):
    """[programs at distance 0, 1, 2, ..]: distinct trees first, then distinct functions that stand in the lists: {print: tree}"""
    seen_t, seen_f, out, last = set(trees), {}, [], list(dict.fromkeys(trees))
    shell = {}
    for t in last:
        if holds(t):
            shell.setdefault(print_of(t), t)
    seen_f.update(shell); out.append(shell)
    for d in range(most):
        new = []
        for t in last:
            for at, s in list(nodes(t)):
                sub = get(t, at)
                for o in SAME[s]:
                    if o != s:
                        u = put(t, at, (o, *sub[1:]))
                        if u not in seen_t:
                            seen_t.add(u); new.append(u)
                if edits and at:
                    for o in TWO:
                        for l in LEAF:
                            for u in (put(t, at, (o, sub, (l,))), put(t, at, (o, (l,), sub))):
                                if u not in seen_t:
                                    seen_t.add(u); new.append(u)
                    for o in ONE:
                        u = put(t, at, (o, sub))
                        if u not in seen_t:
                            seen_t.add(u); new.append(u)
                    for k in sub[1:]:
                        u = put(t, at, k)
                        if u not in seen_t:
                            seen_t.add(u); new.append(u)
            if len(seen_t) > limit:
                return out, True
        shell = {}
        for t in new:
            if holds(t):
                p = print_of(t)
                if p not in seen_f:
                    seen_f[p] = t; shell[p] = t
        out.append(shell); last = new
    return out, False

def is_level(t):
    """A right program of a level: it stays where F(z) = w and is one of those that open half of them."""
    return t[0] == "until" and R.opens(P.text_of(t[1]), P.text_of(t[2])) and stays(t[2])

_rng = np.random.default_rng(4)
_Z = _rng.uniform(0.5, 3, 12); _H = _rng.uniform(0.1, 0.9, 12); _V = _rng.uniform(0.5, 3, 12)
_F = lambda x: 1.9 * np.arctan(0.8 * x + 0.35) + 0.05 * x * np.abs(x) + 1.234
def value(t, at):
    with np.errstate(all="ignore"):
        k = [value(x, at) for x in t[1:]]
        o = t[0]
        if o == "f": return _F(k[0])
        if o in at: return at[o]
        if o in ("0", "1", "2", "pi"): return np.full(12, {"0": 0.0, "1": 1.0, "2": 2.0, "pi": np.pi}[o])
        return {"neg": lambda a: -a, "inv": lambda a: 1 / a, "sq": lambda a: a * a, "sqrt": np.sqrt, "exp": np.exp, "log": np.log, "sin": np.sin, "cos": np.cos, "tanh": np.tanh, "asin": np.arcsin,
                "+": lambda a, b: a + b, "-": lambda a, b: a - b, "*": lambda a, b: a * b, "/": lambda a, b: a / b}[o](*k)
def stays(body):
    a = value(body, {"z": _Z, "s": _Z, "h": _H, "w": _F(_Z), "v": _V})
    b = value(body, {"z": _Z, "s": _Z, "h": _H, "w": _F(_Z) * 1.37 + 0.2, "v": _V})
    return bool(np.all(np.abs(a - _Z) < 1e-9 * np.abs(_Z)) and np.sum(np.abs(b - _Z) < 1e-9 * np.abs(_Z)) <= 1)

RIGHT = {k: {(print_of(P.whole(*a)), print_of(P.whole(*b))) for a, b in R.PAIRS[k]} for k in ("course", "total")}

if __name__ == "__main__":
    import time
    for name, trees in (("course 0: both programs", R.found("course", 0)), ("course 0: its symbol", R.found("course", 0)[1:]), ("course 1: both", R.found("course", 1)), ("total 0: both", R.found("total", 0)), ("total 2: both", R.found("total", 2)), ("root 0", R.found("root", 0)), ("level 0", R.found("level", 0)[:1]), ("level 1", R.found("level", 1)[:1]), ("level 2", R.found("level", 2)[:1])):
        t0 = time.time()
        S, cut = shells(trees, 4)
        row = {"from": name, "programs in each shell": [len(s) for s in S], "levels that are right": [sum(is_level(t) for t in s.values()) for s in S]}
        for k in ("course", "total"):
            row[k + ": acts"] = [sum(p in {a for a, _ in RIGHT[k]} for p in s) for s in S]
            row[k + ": symbols"] = [sum(p in {b for _, b in RIGHT[k]} for p in s) for s in S]
        print(row, round(time.time() - t0, 1), flush=True)
