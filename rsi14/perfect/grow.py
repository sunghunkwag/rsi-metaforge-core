"""A chain that lives until it is at rest:  python -m rsi14.perfect.grow NAME SEED ACTS DEPTH UNITS,UNITS,.. [ROUND MOST]  (millions)

ACTS   0: those of RSI-13 (rules, joins, sentences, looks, the memory of wholes); 11: with the two kinds that the lab of RSI-14 had added (relations between terms, whose sets it makes itself; relations between questions)
DEPTH  how deep the levels go that it may ask about (0: none)

After the first levels it goes on in rounds of ROUND million units, until two rounds together have brought less than one point, or MOST rounds are over.

After every level the open exam: 800 quantities and 800 levels, at 100,000 and, at the end, at 1,000,000 units; a point is a hundredth of both halves together. What it has become is kept for the tests (perfect/_kept/, not in the repository).
"""
import json
import sys
import time

from rsi14.perfect.common import C, DEPTHS, L, N, W, enter, found, keep, np, oracle, panels

w = enter()
name, seed, acts, depth, levels = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), [float(x) * 1e6 for x in sys.argv[5].split(",")]
N.Mind.relates = acts
if not acts & 8:                                                 # looks for relations between terms are taken out of the menu
    birth = N.Mind.__init__
    def init(self, *a, **k):
        birth(self, *a, **k)
        self.menu[:, :, -1] = 0
    N.Mind.__init__ = init
oracle()
pool, P = np.concatenate([w["life"][d] for d in range(depth + 1)]), panels()
M, A, points = N.Mind(), L.Archive(), []
size, most = (float(sys.argv[6]) * 1e6, int(sys.argv[7])) if len(sys.argv) > 7 else (0, 0)
rest = lambda: most and len(points) >= 3 and points[-1] - points[-3] < 1
g = -1
while g + 1 < len(levels) or (len(points) <= most and not rest()):
    g += 1
    u = levels[g] if g < len(levels) else size
    t0 = time.time()
    A = A.plus(C.explore(M, A, u, seed * 1000 + 10 * g, pool, True))
    t1 = time.time()
    M = L.learned(A)
    t2 = time.time()
    e = {(k, 1e5): C.exam(M, "curated", P[k], 1e5) for k in P}
    if g >= len(levels) - 1:
        points.append(sum(found(x) for x in e.values()) / 2)
    last = g >= len(levels) - 1 and (len(points) > most or bool(rest()))
    if last:
        e.update({(k, 1e6): C.exam(M, "curated", P[k], 1e6) for k in P})
    row = {"name": name, "seed": seed, "acts": acts, "depth": depth, "units": A.units, "at rest": bool(rest()), **{f"{k} {p:.0e}": round(found(x), 2) for (k, p), x in e.items()}, "wrong": [int((x[:, 0] == -1).sum()) for x in e.values()],
           "rules": len(M.rules), "of terms": int((M.rules["own"] == 4).sum()), "forms": len(A.memory), "asked": A.quantities, "seconds": [round(t1 - t0), round(t2 - t1), round(time.time() - t2)]}
    print(json.dumps(row), flush=True)
    if last:
        keep(f"{name}_{seed}", (M.pack(), A, acts))
