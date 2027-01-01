"""What the right pairs cost to write, in bits, against from nothing: after other kinds were opened, and after programs by lot in the place of those that opened them (as many, as long, with the same way of running).

A pair costs what the dearer of its two programs costs. Bits are no prices: how many programs are cheaper, and what they cost to try, is counted in byhand/price.py. They show how much hangs on the lot.

python -m rsi14.byhand.price_bits DRAWS OUT.json
"""
import json
import sys

from rsi14.byhand import programs as P, price as R
from rsi14.byhand.common import np, say

ORDERS = [("root",), ("course",), ("total",), ("level",), ("course", "total"), ("level", "course"), ("level", "total")]
MARGIN = np.log2(3)


def pools() -> dict:
    """The programs of the lengths that opened the kinds by hand: (way, symbols) -> (bag, programs)"""
    U = P.Language()
    one, inner, out = int(U.C[0, 0]), int(U.C[1 + 3 * P.ID["+"], 0]), {}
    for way, size in (("lim", 7), ("until", 8), ("until", 6), ("for", 8), ("from", 8)):
        bag = U.bag((size - (1 if way == "lim" else 2) - 1) * inner, 3_000_000, R.LEAVES[way])
        X = bag.programs(one + (size - 1) * inner, True, 6_000_000, (way,))
        out[way, size] = bag, X[X["total"] == one + (size - 1) * inner]
    return out


def main(draws: int, out: str) -> None:
    U, K = P.Language(), R.KINDS
    alone = {k: max(R.cheapest(U, k)) / 4 for k in K}
    have, rng, rows = pools(), np.random.default_rng(1405), []

    def tree(way, size):
        bag, X = have[way, size]
        way, rest = bag.text(X[rng.integers(len(X))]).split(" ", 1)
        return P.whole(way, *(rest.split(" ; ") if way != "lim" else ("", rest)))

    def by_lot(k):
        return [tree("until", 8)] * 2 if k == "level" else [tree("until", 6)] if k == "root" else [tree("lim", 7), tree("for" if k == "course" else "from", 8)]

    def tell(setting, S, what, trees):
        keep = lambda t, k: R.best_piece(t, k) if setting == "best piece" else R.kept_in(t, setting)
        if setting != "best piece":
            same = [keep(t, None) for t in trees]
            keep = lambda t, k: same[[x is t for x in trees].index(True)]
        got = {k: np.array([max(R.cheapest(keep(t, k), k)) / 4 - alone[k] for t in trees]) for k in K if k not in S}
        rows.append({"setting": setting, "before": "+".join(S), "what": what, **{k: {"middle": round(float(np.median(v)), 2), "from": round(float(v.min()), 2), "to": round(float(v.max()), 2), "a third or less": round(float(np.mean(v <= -MARGIN)), 2)} for k, v in got.items()}})
        say(**rows[-1])
    for setting in R.SETTINGS:
        for S in ORDERS:
            tell(setting, S, "found", [[t for k in S for t in R.found(k, lot)] for lot in range(draws)])
            tell(setting, S, "by lot", [[t for k in S for t in by_lot(k)] for _ in range(draws)])
    json.dump({"alone": alone, "rows": rows}, open(out, "w"), indent=0)


if __name__ == "__main__":
    main(int(sys.argv[1]), sys.argv[2])
