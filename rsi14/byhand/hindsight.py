"""The strongest case against a no: what if the system had kept exactly the two pieces of what it found that help the next kind most? They are chosen with the right pair of the next kind in view: nobody can choose like that beforehand.

Added after the first prices were known (byhand/PROTOCOL.md has one piece as its bound; but a pair is two programs, and each can be shortened by a piece of its own). It has no vote. What the right pair then costs to write, and how often two pieces of
programs by lot, as many, as long and with the same way of running, do as well. The prices are made by ``byhand.price arms CHAIN BEFORE "two pieces" LOT OUT.jsonl KIND``.

python -m rsi14.byhand.hindsight DRAWS OUT.json
"""
import json
import sys

from rsi14.byhand import programs as P, price as R
from rsi14.byhand.common import C, np, say
from rsi14.byhand.price_bits import pools


def _one(a):
    S, kind, lot, trees = a
    act, symbol, c = R.two_pieces(trees, kind)
    return {"before": "+".join(S), "kind": kind, "lot": lot, "act": act, "symbol": symbol, "pieces": [P.text_of(x) for x in c]}


def main(draws: int, out: str) -> None:
    have, rng = pools(), np.random.default_rng(1406)

    def tree(way, size):
        bag, X = have[way, size]
        way, rest = bag.text(X[rng.integers(len(X))]).split(" ", 1)
        return P.whole(way, *(rest.split(" ; ") if way != "lim" else ("", rest)))

    by_lot = {"level": lambda: [tree("until", 8)] * 2, "root": lambda: [tree("until", 6)], "course": lambda: [tree("lim", 7), tree("for", 8)], "total": lambda: [tree("lim", 7), tree("from", 8)]}
    jobs = []
    for S in (("root",), ("course",), ("total",), ("level",)):
        for kind in R.KINDS:
            if kind not in S:
                seen = []
                for z in range(4):
                    trees = [t for k in S for t in R.found(k, z)]
                    if trees not in seen:
                        seen.append(trees)
                        jobs.append((S, kind, z, trees))
                jobs += [(S, kind, -1 - z, [t for k in S for t in by_lot[k]()]) for z in range(draws)]
    with C.mp.get_context("fork").Pool(C.cores()) as pool:
        rows = pool.map(_one, jobs, chunksize=1)
    for r in rows:
        if r["lot"] >= 0:
            same = [x for x in rows if x["lot"] < 0 and (x["before"], x["kind"]) == (r["before"], r["kind"])]
            r["by lot as well"] = sum(max(x["act"], x["symbol"]) <= max(r["act"], r["symbol"]) and x["act"] + x["symbol"] <= r["act"] + r["symbol"] for x in same) / len(same)
            say(**r)
    json.dump({"alone": {k: [x / 4 for x in R.cheapest(P.Language(), k)] for k in R.KINDS}, "rows": rows}, open(out, "w"), indent=0)


if __name__ == "__main__":
    main(int(sys.argv[1]), sys.argv[2])
