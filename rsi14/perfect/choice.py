"""The perfect choice, handed to a chain at rest:  python -m rsi14.perfect.choice KEPT [PURSE]

Acts that call acts made before can save what it takes to choose, and to try what does not hold. They cannot do better than this: every quantity is asked about twice from the same seed, the first time with a large purse, and the
second time nothing is done but what had led to the answer. The units of the second time are what the best of all acts made of the acts that the mind has would take (looks, once they found their rule, still cost what they had cost).
"""
import json
import sys

from rsi14.perfect.common import C, N, W, enter, found, np, oracle, panels
from rsi14.perfect.key import mind_of

M = None


def twice(job):
    k, purse = job
    oracle(way=1)
    a = N.inquire(W.law("curated", k), M, purse, 99 * 100003 + k)
    if a["right"] != 1:
        return a["right"], a["units"], -1, 0
    oracle(way=2)
    b = N.inquire(W.law("curated", k), M, purse, 99 * 100003 + k)
    return 1, a["units"], b["units"], b["right"]


if __name__ == "__main__":
    enter()
    M, _ = mind_of(sys.argv[1])
    purse = float(sys.argv[2]) if len(sys.argv) > 2 else 1e6
    for name, panel in panels().items():
        R = np.array(C.pmap(twice, [(int(k), purse) for k in panel]), float)
        once, again = (R[:, 0] == 1) & (R[:, 1] <= 1e5), (R[:, 3] == 1) & (R[:, 2] <= 1e5)
        both = (R[:, 0] == 1) & (R[:, 3] == 1)
        print(json.dumps({"chain": sys.argv[1], "panel": name, "purse of the first time": purse, "found the first time": round(100 * float((R[:, 0] == 1).mean()), 2), "of these the second time as well": round(100 * float(both.sum() / max(1, (R[:, 0] == 1).sum())), 1),
                          "within 100,000 units": round(100 * float(once.mean()), 2), "with the perfect choice, or as it was": round(100 * float((once | again).mean()), 2),
                          "units, median": [float(np.median(R[both, 1])), float(np.median(R[both, 2]))]}), flush=True)
