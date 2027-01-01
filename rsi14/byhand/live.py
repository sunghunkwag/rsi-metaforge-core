"""A rested chain lives on in the wider world until it is at rest there:  python -m rsi14.byhand.live FROM NAME SEED ROUND MOST   (millions of units; at most MOST rounds)

It asks about everything of the models of life: quantities, levels of published net rates, and levels, courses and totals of one process in a vessel. At rest: two rounds together have brought less than one point on the open exam (600 questions of
each of the three), at 100,000 units.
"""
import sys
import time

from rsi14.byhand.common import ASKS, C, DEPTHS, L, N, W, enter, found, keep, mind_of, np, oracle, panels, say

if __name__ == "__main__":
    w = enter()
    M, A = mind_of(sys.argv[1])
    N.Mind.relates = M.relates                                   # the acts of the chain, for every mind that comes after this one
    oracle()
    name, seed, size, most = sys.argv[2], int(sys.argv[3]), float(sys.argv[4]) * 1e6, int(sys.argv[5])
    pool, P, points = np.concatenate([w["life"][d] for d in (0, *DEPTHS, *ASKS)]), panels(), []
    for g in range(most + 1):
        t = [time.time()]
        if g:
            A = A.plus(C.explore(M, A, size, seed * 1000 + 10 * g, pool, True))
            t.append(time.time())
            M = L.learned(A)
            t.append(time.time())
        e = {k: C.exam(M, "curated", P[k], 1e5) for k in P}
        points.append(sum(found(x) for x in e.values()) / 3)
        rest = len(points) >= 3 and points[-1] - points[-3] < 1
        say(name=name, units=A.units, **{"at rest": bool(rest)}, **{k: round(found(x), 2) for k, x in e.items()}, points=round(points[-1], 2), wrong=[int((x[:, 0] == -1).sum()) for x in e.values()], rules=len(M.rules), forms=len(A.memory), seconds=[round(b - a) for a, b in zip(t, [*t[1:], time.time()])])
        if rest:
            break
    keep(name, (M.pack(), A, N.Mind.relates))
