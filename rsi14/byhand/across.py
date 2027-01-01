"""Is a kind still shut when its turn comes? How much of it is found with the changes in place that opened others, a change inside a change allowed.

python -m rsi14.byhand.across CHAIN OUT.jsonl PURSE [MOST] [IN_PLACE]          MOST: so many questions of every kind, by lot; 0: all of them, three times over. IN_PLACE: only these, as root+total,course

A kind is shut if nothing of it is found with 10,000,000 units, and kinds that one and the same change opens count as one (rsi6/OWNER_DIRECTIVE.md, Instruction 51). "root" is the other road to a level: higher powers of the quantity in a relation, and
"the value at which this expression is nothing" (byhand/raised.py); what it leaves shut of the levels are the odd roots.
"""
import json
import sys
import time

from rsi14.byhand import change, opened, raised
from rsi14.byhand.common import N, enter, mind_of, np, oracle, say
from rsi14.byhand.openings import FORMS, kinds
from rsi14.byhand.shut_vessel import drawn

PAIR = {"level": FORMS["level"]["until 1 + z - w f z"], "course": FORMS["course"]["lim / - f h v h, for v + z * h g z"], "total": FORMS["total"]["lim / f + v h h, from 0 + z * h g s"]}
SETS = [("root", "total"), ("root", "course"), ("root",), ("total",), ("course",), ("level",), ("level", "total"), ("level", "course"), ("course", "total")]      # the first three: in the order that the search takes


if __name__ == "__main__":
    chain, out, purse, most = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 0
    of, rng = {**kinds(), "odd root": drawn(enter(), 150)["level: odd root"]}, np.random.default_rng(1601)
    if most:
        of = {k: [v[z] for z in rng.permutation(len(v))[:most]] for k, v in of.items()}
    M, _ = mind_of(chain)
    N.Mind.relates = M.relates
    oracle()
    for have in [tuple(x.split("+")) for x in sys.argv[5].split(",")] if len(sys.argv) > 5 else SETS:
        made = [x for x in have if x != "root"]
        change.use(made, 3000, hand=PAIR)
        raised.raise_to(raised.HIGHEST if "root" in have else 0)
        for kind in ("odd root", "course", "total") if "root" in have else ("level", "course", "total"):
            if kind not in have:
                t = time.time()
                a, b, n, m, wrong = opened.exam(M, {kind: of[kind]}, purse, (99,) if most else (99, 98, 97))[kind]
                row = {"chain": chain, "in place": "+".join(have), "kind": kind, "purse": purse, "found": round(((a or 0) * n + (b or 0) * m) / (n + m), 1), "asked": n + m, "times": 1 if most else 3, "wrong": wrong, "seconds": round(time.time() - t)}
                open(out, "a").write(json.dumps(row) + "\n")
                say(**row)
