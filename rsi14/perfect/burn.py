"""Where do the units go of the quantities that a chain at rest does not find out?  python -m rsi14.perfect.burn KEPT [PURSE]   (open exam)

Units that were spent on a question alone (trying rules, sentences and looks on it), by its number of variables and by whether it was found out in the end; the rest went into opening questions: which variables matter, and is this known?
"""
import json
import sys

from rsi14.perfect.common import C, N, W, census, enter, np, oracle, panels
from rsi14.perfect.key import mind_of

M, PURSE = None, 1e5


def job(k: int) -> tuple:
    oracle()
    r = N.inquire(W.law("curated", k), M, PURSE, 99 * 100003 + k)
    return r["right"], r["units"], r["variables"], census()


if __name__ == "__main__":
    enter()
    M, _ = mind_of(sys.argv[1])
    PURSE = float(sys.argv[2]) if len(sys.argv) > 2 else 1e5
    for name, panel in panels().items():
        R = C.pmap(job, [int(k) for k in panel])
        for what, some in (("not found", [r for r in R if r[0] != 1]), ("found", [r for r in R if r[0] == 1])):
            z = np.array([r[3][:4 * N.NCLASS].reshape(N.NCLASS, 4) / r[1] for r in some])
            stuck = np.array([r[3][4 * N.NCLASS:4 * N.NCLASS + 4] for r in some])
            row = {"chain": sys.argv[1], "panel": name, "purse": PURSE, what: len(some), "variables of the quantity, median": float(np.median([r[2] for r in some])),
                   "share of the units on questions that stayed open": {c: round(float(v), 3) for c, v in zip(N.CLASSES, z[:, :, 1].mean(0)) if v > 0.0005},
                   "on questions that were found out": {c: round(float(v), 3) for c, v in zip(N.CLASSES, z[:, :, 3].mean(0)) if v > 0.0005},
                   "opening": round(float(1 - z[:, :, 1].sum(1).mean() - z[:, :, 3].sum(1).mean()), 3)}
            if what == "not found":
                share = np.array([s[1] / r[1] for s, r in zip(stuck, some)])
                row["more than half of the units at one open question"] = round(float((share > 0.5).mean()), 3)
                row["its variables, quartiles"] = np.percentile([s[0] for s, x in zip(stuck, share) if x > 0.5] or [0], [25, 50, 75]).tolist()
            print(json.dumps(row), flush=True)
