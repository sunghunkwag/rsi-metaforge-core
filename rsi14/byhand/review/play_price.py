"""The price of a level from what play.py tried, by the formula of byhand/price.py (``orders``, case "met": the act is its own symbol), against the price from nothing of the same question (byhand/counted.py).

python -m rsi14.byhand.review.play_price PLAY.json COUNTED.jsonl
"""
import json
import sys

import numpy as np

from rsi14.byhand.price import orders

r = json.load(open(sys.argv[1]))
alone = {k: q["price"] for l in open(sys.argv[2]) for a in [json.loads(l)] if a["kind"] == "level" and not a["before"] for k, q in a["questions"].items()}
rows = {}
for k, q in r["questions"].items():
    right, U, W, on = q["back by shell"], q["units by shell"], q["wrong answers by shell"], q["symbols on a wrong answer, by shell"] or [0.0] * len(r["shells"])
    d = next(i for i, n in enumerate(right) if n)                # the first shell that holds a right one
    rows[k] = min(orders("met", int(right[d]), r["shells"][d], (sum(U[:d]), U[d]), (sum(W[:d]), W[d]), ((sum(on[:d]), on[d]),) * 2, (0.0, 0.0)))
v = list(rows.values())
print(json.dumps({"after": r["before"], "history": r["lot"], "programs in each shell": r["shells"], "units": float("%.3g" % np.median(v)), "from": float("%.3g" % min(v)), "to": float("%.3g" % max(v)),
                  "times nothing": float("%.3g" % np.median([rows[k] / alone[k] for k in rows])) if alone else None, "questions": len(rows)}))
