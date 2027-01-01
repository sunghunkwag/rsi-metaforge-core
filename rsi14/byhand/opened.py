"""A rested chain is given changes that were made by hand and lives on with them: how much of every kind does it find then, with the usual units?
python -m rsi14.byhand.opened FROM NAME SEED ROUND MOST CHANGE[,CHANGE ..] [level,course,total]      (ROUND: millions of units; at most MOST rounds)
"""
import sys
import time

from rsi14.byhand import change
from rsi14.byhand.common import ASKS, C, DEPTHS, L, N, USUAL, W, enter, keep, mind_of, np, oracle, say
from rsi14.byhand.shut_vessel import STAR, drawn

M = None


def job(a) -> list:
    k, purse, seed = a
    r = N.inquire(W.law("curated", int(k)), M, purse, seed * 100003 + int(k))
    return [int(k), seed, int(r["right"]), int(r["units"])]


def exam(mind, of: dict, purse: float = USUAL, seeds=(99, 98, 97)) -> dict:
    """{kind: [share of the screen's that is found, of those of the models of life, how many of each, wrong]}, in percent, over some seeds."""
    global M
    M, out = mind, {}
    with C.mp.get_context("fork").Pool(C.cores()) as p:
        for k, seed, right, units in p.imap_unordered(job, [(k, purse, s) for v in of.values() for k, _ in v for s in seeds], chunksize=4):
            out.setdefault(k, []).append(right if units <= 1.1 * purse else 0)
    return {kind: [*(round(100 * float(np.mean([r == 1 for k, p in v if p == part for r in out[k]])), 1) if any(p == part for _, p in v) else None for part in ("screen", "life")),
                   *(sum(p == part for _, p in v) for part in ("screen", "life")), sum(r == -1 for k, _ in v for r in out[k])] for kind, v in sorted(of.items())}


if __name__ == "__main__":
    w = enter()
    M0, A = mind_of(sys.argv[1])
    N.Mind.relates = M0.relates
    oracle()
    name, seed, size, most, names = sys.argv[2], int(sys.argv[3]), float(sys.argv[4]) * 1e6, int(sys.argv[5]), [x for x in sys.argv[6].split(",") if x]
    change.use(names, 3000)
    asks = sys.argv[7].split(",") if len(sys.argv) > 7 else ASKS
    of = {kind: v for kind, v in drawn(w, 150).items() if kind.split(":")[0] in asks}
    pool, mind = np.concatenate([w["life"][d] for d in (0, *DEPTHS, *ASKS)]), M0
    for g in range(most + 1):
        t = time.time()
        if g:
            A = A.plus(C.explore(mind, A, size, seed * 1000 + 10 * g + 5, pool, True))
            mind = L.learned(A)
        say(name=name, changes=names, round=g, units=A.units, seconds=round(time.time() - t), **exam(mind, of))
    keep(name, (mind.pack(), A, N.Mind.relates))
