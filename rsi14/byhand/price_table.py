"""The prices with and without the changes before, and what follows from them by byhand/PROTOCOL.md.

python -m rsi14.byhand.price_table ARMS.jsonl [OUT.json]
"""
import json
import sys

import numpy as np

from rsi14.byhand.common import say
from rsi14.byhand.price import KINDS, SETTINGS


def read(f) -> dict:
    """{(setting, before, kind, lot): row}; what came last counts."""
    out = {}
    for line in open(f):
        r = json.loads(line)
        out[r["setting"] if r["before"] else "", tuple(sorted(r["before"])), r["kind"], r["lot"]] = r
    return out


def times(A: dict, setting: str, before, kind: str) -> tuple:
    """How many times what it costs from nothing: the middle over the lots, all of them, and whether any is only a lower bound. Question by question, then the mean of the logarithms."""
    alone, out, low = A["", (), kind, 0]["questions"], [], False
    for (s, b, k, lot), r in sorted(A.items(), key=str):
        if (s, b, k) == (setting, tuple(sorted(before)), kind):
            out.append(float(np.exp(np.mean([np.log(q["price"] / alone[z]["price"]) for z, q in r["questions"].items()]))))
            low |= not r["whole"]
    return float(np.median(out)) if out else None, out, low


if __name__ == "__main__":
    A = read(sys.argv[1])
    alone = {k: A["", (), k, 0]["price"] for k in KINDS if ("", (), k, 0) in A}
    say(alone={k: float(f"{v:.3g}") for k, v in alone.items()})
    table = []
    for s in SETTINGS:
        for b in sorted({b for (x, b, _, _) in A if x == s}, key=lambda b: (len(b), b)):
            for k in KINDS:
                m, v, low = times(A, s, b, k)
                if m is not None:
                    table.append({"setting": s, "before": "+".join(b), "kind": k, "times alone": float(f"{m:.3g}"), "by lot": [float(f"{x:.3g}") for x in v], "at least": low, "units": float(f"{m * alone[k]:.3g}")})
                    say(**table[-1])
    if len(sys.argv) > 2:
        json.dump({"alone": alone, "table": table}, open(sys.argv[2], "w"), indent=0)
