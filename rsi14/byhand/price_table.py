"""The prices with and without the changes before, and what follows from them by byhand/PROTOCOL.md.

python -m rsi14.byhand.price_table ARMS.jsonl RAISED_PRICE.json [OUT.json]

Every question against itself from nothing. From nothing: the middle over the draws. After an opening: the middle over the draws, then over the histories. Then the middle of the eight questions, and how many of them cost at most a third. A price is that
of the cheaper of two orders of search; going both ways at once, unit for unit, pays at most twice that.
"""
import json
import sys

import numpy as np

from rsi14.byhand.common import say

KINDS, LIFE = ("level", "course", "total"), 5e8                  # LIFE: units that a chain of a registered run has
middle, size = lambda v: float(np.median(list(v))), lambda x: float(f"{x:.3g}")
WHAT = ("price", "acts first", "symbols first")


def read(f) -> tuple:
    """{(setting, before, kind): {history: {draw: {question: {what: units}}}}}, and the bits of every arm."""
    out, bits = {}, {}
    for line in open(f):
        r = json.loads(line)
        if not r["whole"]:
            raise ValueError("a list with a gap is no result")
        key = (r["setting"] if r["before"] else "", "+".join(r["before"]), r["kind"])
        out.setdefault(key, {}).setdefault(r["lot"], {})[r["seed"]] = {k: {z: q[z] for z in WHAT} for k, q in r["questions"].items()}
        bits[key] = r["cost"] / 4
    return out, bits


def over_draws(v: dict, what: str) -> dict:
    return {k: middle(d[k][what] for d in v.values()) for k in next(iter(v.values()))}


def row(alone: dict, arms: dict) -> dict:
    """alone: {draw: {question: ..}} from nothing; arms: {history: the same}"""
    times = lambda z: {lot: {k: x / over_draws(alone, z)[k] for k, x in over_draws(v, z).items()} for lot, v in arms.items()}
    mix = lambda t: {k: middle(v[k] for v in t.values()) for k in next(iter(t.values()))}
    best = mix(times("price"))
    return {"histories": len(arms), "draws": sum(len(v) for v in arms.values()), "units": size(middle(mix({lot: over_draws(v, "price") for lot, v in arms.items()}).values())), "times nothing": round(middle(best.values()), 2),
            "at most a third": sum(x <= 1 / 3 for x in best.values()), "of": len(best), "each history": {str(lot): round(middle(v.values()), 2) for lot, v in sorted(times("price").items())},
            "acts first": round(middle(mix(times("acts first")).values()), 2), "symbols first": round(middle(mix(times("symbols first")).values()), 2), "questions": [round(x, 2) for x in sorted(best.values())]}


def table(arms: str, raised: str) -> dict:
    (A, bits), road = read(arms), json.load(open(raised))["prices"]
    alone = {k: A["", "", k][0] for k in KINDS if ("", "", k) in A}
    out = {"from nothing": {}, "the other road": {}, "after": []}
    for k, v in alone.items():
        u = over_draws(v, "price")
        out["from nothing"][k] = {"units": size(middle(u.values())), "lives": size(middle(u.values()) / LIFE), "bits": bits["", "", k], "draws": len(v), "each draw": [size(middle(q["price"] for q in d.values())) for d in v.values()],
                                  **{z: size(middle(over_draws(v, z).values())) for z in WHAT[1:]}, "questions": sorted(size(x) for x in u.values())}
    for b, r in road.items():                                    # raise a limit, then the symbol: from nothing and after the others
        qs = [q["price"] for q in r["questions"].values() if "price" in q]
        out["the other road"][b] = {"units": size(middle(qs)), "lives": size(middle(qs) / LIFE), "bits": r["cost"] / 4, "questions": sorted(size(q) for q in qs)}
    out["after"] = [{"setting": s, "before": b, "kind": k, "bits": bits[s, b, k], **row(alone[k], v)} for (s, b, k), v in sorted(A.items()) if b and k in alone]
    return out


if __name__ == "__main__":
    t = table(*sys.argv[1:3])
    for part in ("from nothing", "the other road"):
        for k, v in t[part].items():
            say(**{"from nothing" if part == "from nothing" else "the other road after": k}, **v)
    for r in t["after"]:
        say(**{k: v for k, v in r.items() if k != "questions"})
    if len(sys.argv) > 3:
        json.dump(t, open(sys.argv[3], "w"), indent=1)
