"""Every form of a right pair, used by a rested chain on the whole of its kind: how much of it is found with the usual 100,000 units? Only a form that opens half of its kind counts as the change that is looked for.

python -m rsi14.byhand.openings CHAIN OUT.jsonl [KIND]
"""
import json
import sys
import time

from rsi14.byhand import change, opened as O
from rsi14.byhand.common import N, enter, mind_of, oracle, say
from rsi14.byhand.price import KINDS, STARS
from rsi14.byhand.shut_vessel import drawn

LEVEL = [(a, b) for b in ("* z / w f z", "* z / f z w", "+ z - w f z", "+ z - f z w", "+ z * h - w f z", "+ z * h - f z w") for a in ("1", "w")] + [("0", "+ z - w f z"), ("0", "+ z - f z w")]
FORMS = {"level": {f"until {a} {b}": (("until", a, b),) * 2 for a, b in LEVEL},
         "course": {f"lim {a}, for v {b}": (("once", "0", a), ("for w", "v", b)) for a, b in (("/ - f h v h", "+ z * h g z"), ("/ - v f h h", "- z * h g z"), ("/ - f h f 0 h", "+ z * h g z"), ("/ - f 0 f h h", "- z * h g z"))},
         "total": {f"lim {a}, from 0 {b}": (("once", "0", a), ("from v to w", "0", b)) for a, b in (("/ f + v h h", "+ z * h g s"), ("/ f - v h h", "- z * h g s"), ("/ - f + w h f w h", "+ z * h f s"))}}


def kinds() -> dict:
    """{level | course | total: [(question, part)]}: what the old symbols cannot say."""
    of = drawn(enter(), 150)
    return {k: [x for s in STARS[k] for x in of[s]] for k in KINDS}


if __name__ == "__main__":
    chain, out, only = sys.argv[1], sys.argv[2], sys.argv[3].split(",") if len(sys.argv) > 3 else KINDS
    of = kinds()
    M, _ = mind_of(chain)
    N.Mind.relates = M.relates
    oracle()
    for kind in only:
        for name, pair in FORMS[kind].items():
            t = time.time()
            change.use(["it"], 3000, hand={"it": pair})
            a, b, n, m, wrong = O.exam(M, {kind: of[kind]})[kind]
            row = {"chain": chain, "kind": kind, "form": name, "found": round((a * n + b * m) / (n + m), 1), "screen": a, "life": b, "asked": n + m, "wrong": wrong, "seconds": round(time.time() - t)}
            with open(out, "a") as f:
                f.write(json.dumps(row) + "\n")
            say(**row)
