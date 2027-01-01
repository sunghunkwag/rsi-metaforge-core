"""How many programs are tried before the right one of the next kind, if the near variants of what was found are tried first: expected position of the first right one (shells from near to far, by lot within a shell).
Shapes are kept (one symbol for another that takes as many arguments). Written so that a shell is counted by its replaced places and not by walking over trees: every set of d places, every choice of other symbols there."""
import itertools, json, sys, time
import numpy as np
from rsi14.byhand import programs as P, price as R
from rsi14.byhand.review import variants as V


def shell_of(trees, d, seen):
    """Distinct functions at distance d of any of the trees that are not in `seen` yet."""
    out = {}
    for t in trees:
        ns = list(V.nodes(t))
        for places in itertools.combinations(range(len(ns)), d):
            opts = [[o for o in V.SAME[ns[i][1]] if o != ns[i][1]] for i in places]
            if not all(opts):
                continue
            for pick in itertools.product(*opts):
                u = t
                for i, o in zip(places, pick):
                    at = ns[i][0]
                    u = V.put(u, at, (o, *V.get(u, at)[1:]))
                if V.holds(u):
                    p = V.print_of(u)
                    if p not in seen:
                        seen.add(p); out[p] = u
    return out


def position(trees, tests, most=5):
    seen, before, sizes, got = set(), 0, [], {}
    for d in range(most + 1):
        s = shell_of(trees, d, seen); sizes.append(len(s))
        for name, test in tests.items():
            n = sum(test(p, t) for p, t in s.items())
            if n and name not in got:
                got[name] = {"shell": d, "expected position": round(before + (len(s) + 1) / (n + 1)), "right ones in it": n}
        before += len(s)
        if len(got) == len(tests):
            break
    return sizes, got


level = lambda p, t: V.is_level(t)
sym = lambda k: lambda p, t: p in {b for _, b in V.RIGHT[k]}

act = lambda k: lambda p, t: p in {a for a, _ in V.RIGHT[k]}

if __name__ == "__main__":
    for name, lots in (("root", (0, 1)), ("course", (0, 1)), ("total", (0, 2)), ("level", (0, 1, 2))):
        tests = {} if name in ("level", "root") else {"level": level}
        if name == "root":
            tests["level"] = level
        for k in ("course", "total"):
            if k != name:
                tests |= {k + " act": act(k), k + " symbol": sym(k)}
        for lot in lots:
            t0, trees = time.time(), list(dict.fromkeys(R.found(name, lot)))
            print("after a", name if name != "root" else "level on the other road", lot, [P.text_of(t) for t in trees], *position(trees, tests, 5), round(time.time() - t0, 1), flush=True)
