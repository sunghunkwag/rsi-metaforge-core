"""What does a rested chain not find, with a hundred times the units either?  python -m rsi14.byhand.shut KEPT OUT.json [EVERY]

All open quantities and levels of the models of the screen (or every EVERY-th): at the usual units, at ten times as many what was not found, and at a hundred times what was not found then either. The same seed: with more units an
inquiry goes the same way at first.
"""
import json
import sys
import time

from rsi14.byhand.common import C, DEPTHS, MANY, N, USUAL, W, enter, mind_of, np, oracle, say

M, PURSE = None, None


def job(k: int) -> list:
    r = N.inquire(W.law("curated", int(k)), M, PURSE, 99 * 100003 + int(k))
    return [int(k), int(r["right"]), int(r["units"])]


if __name__ == "__main__":
    w = enter()
    oracle()
    M, _ = mind_of(sys.argv[1])
    every = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    s = w["screen"]
    left, out = np.concatenate([s[0][::every], np.concatenate([s[d] for d in DEPTHS])[::every]]), {}
    total = len(left)
    for PURSE in (USUAL, 1e6, MANY):
        t = time.time()
        with C.mp.get_context("fork").Pool(C.cores()) as p:
            for k, right, units in p.imap_unordered(job, [int(k) for k in np.random.default_rng(1).permutation(left)], chunksize=1):
                out[k] = [right, units, PURSE]
        left = np.array([k for k in left if out[int(k)][0] != 1], int)
        say(chain=sys.argv[1], units=PURSE, of=total, left=len(left), seconds=round(time.time() - t))
        with open(sys.argv[2], "w") as f:
            json.dump(out, f)
