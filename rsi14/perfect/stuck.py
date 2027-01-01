"""What stays open in a chain at rest, and what is it really?  python -m rsi14.perfect.stuck KEPT OUT [PURSE] [QUANTITIES] [LEVELS]

Open quantities of the world of life only. Of every quantity that the chain does not find out with the purse: its open questions of at most eight variables, with the units that each took by itself, and the way to them. The program knows the
law, so it can write down what each of these questions really is (``truth``); the chain cannot.
"""
import json
import sys

from rsi14.perfect.common import C, DEPTHS, N, W, enter, np, oracle, world
from rsi14.perfect.key import mind_of

M, PURSE = None, 1e5


def read(b: np.ndarray) -> list:
    """The records of core/inquire.c, ``write_open``."""
    at, out = 0, []
    while at < len(b):
        w, n = int(b[at]), int(b[at + 1])
        r = b[at:at + w]
        out.append({"n": n, "total": float(r[2]), "own": float(r[3]), "dead": int(r[4]), "steps": int(r[5]), "of": r[6:6 + n].astype(int).tolist(), "print": r[6 + n:10 + 3 * n].tolist(), "way": r[10 + 3 * n:].tolist()})
        at += w
    return out


def job(k: int) -> dict:
    oracle()
    none = {x: 0 for x in ("wholes", "study", "trial", "found", "sent", "recalled")}
    r = N.inquire(W.law("curated", k), M, PURSE, 99 * 100003 + k, record=True, most={**none, "open": 2_000_000})
    return {"k": k, "right": r["right"], "units": r["units"], "open": read(r["open"]) if r["right"] != 1 else []}


if __name__ == "__main__":
    enter()
    M, _ = mind_of(sys.argv[1])
    M.curious = 0.0
    PURSE = float(sys.argv[3]) if len(sys.argv) > 3 else 1e5
    life, rng = world()["life"], np.random.default_rng(1402)
    some = [int(k) for k in rng.permutation(life[0])[:int(sys.argv[4]) if len(sys.argv) > 4 else 1000]], [int(k) for k in rng.permutation(np.concatenate([life[d] for d in DEPTHS]))[:int(sys.argv[5]) if len(sys.argv) > 5 else 600]]
    out = {"direct": C.pmap(job, some[0]), "levels": C.pmap(job, some[1])}
    for name, R in out.items():
        bad = [r for r in R if r["right"] != 1]
        most = [max(r["open"], key=lambda o: o["own"]) for r in bad if r["open"]]
        print(json.dumps({"chain": sys.argv[1], "panel": name + " of life", "asked": len(R), "not found": len(bad), "with an open question of at most 8 variables": len(most),
                          "share of the purse that burned at the worst of them, median": round(float(np.median([o["own"] / r["units"] for r, o in zip([b for b in bad if b["open"]], most)])), 2),
                          "its variables": {n: sum(o["n"] == n for o in most) for n in range(1, 9)}}), flush=True)
    with open(sys.argv[2], "w") as f:
        json.dump(out, f)
