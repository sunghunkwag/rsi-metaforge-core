"""Which kinds of questions about a process in a vessel are shut for a rested chain?  python -m rsi14.byhand.shut_vessel KEPT OUT.json [MOST]

Of every kind (byhand/vessel_kinds.py) the questions of the screen's models, and for the kinds that the old symbols cannot say those of the models of life as well, at most MOST of each, by lot: at the usual units, at ten times as many
what was not found, and at a hundred times what was not found then either. The same seed: with more units an inquiry goes the same way at first.
"""
import collections
import json
import sys
import time

from rsi14.byhand.common import ASKS, C, MANY, N, ORDER, RESULTS, USUAL, W, enter, load, mind_of, np, one_of, oracle, say

M, PURSE = None, None
STAR = ("root", "odd root", "curve", "area")


def job(k: int) -> list:
    r = N.inquire(W.law("curated", int(k)), M, PURSE, 99 * 100003 + int(k))
    return [int(k), int(r["right"]), int(r["units"])]


def drawn(w: dict, most: int) -> dict:
    """{kind: questions}, the screen's first."""
    K, rng, of = [one_of(p) for p in load(RESULTS / "vessel_kinds.json.xz")], np.random.default_rng(7), collections.defaultdict(list)
    for part in ("screen", "life"):
        for k in rng.permutation(np.concatenate([w[part][a] for a in ASKS])):
            kind = w["rows"][k]["ask"] + ": " + K[k - w["vessel"]]
            if part == "screen" or K[k - w["vessel"]] in STAR:
                of[kind].append((int(k), part))
    return {kind: v[:most] for kind, v in of.items()}


if __name__ == "__main__":
    w = enter()
    oracle()
    M, _ = mind_of(sys.argv[1])
    of = drawn(w, int(sys.argv[3]) if len(sys.argv) > 3 else 100)
    left, out = np.array([k for v in of.values() for k, _ in v]), {}
    for PURSE in (USUAL, 1e6, MANY):
        t = time.time()
        with C.mp.get_context("fork").Pool(C.cores()) as p:
            for k, right, units in p.imap_unordered(job, [int(k) for k in np.random.default_rng(1).permutation(left)], chunksize=1):
                out[k] = [right, units, PURSE]
        left = np.array([k for k in left if out[int(k)][0] != 1], int)
        say(chain=sys.argv[1], units=PURSE, left=len(left), seconds=round(time.time() - t), **{kind: f"{sum(out[k][0] == 1 for k, _ in v)} of {len(v)}" for kind, v in sorted(of.items())})
        with open(sys.argv[2], "w") as f:
            json.dump({"of": of, "out": out}, f)
