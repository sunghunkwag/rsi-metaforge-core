"""The prices with and without the changes before, and what follows from them by byhand/PROTOCOL.md.

python -m rsi14.byhand.price_table ARMS.jsonl RAISED_PRICE.json [OUT.json]

Every question against itself from nothing. From nothing: the middle over the draws. After an opening: the middle over the draws, then over the histories. Then the middle of the eight questions, and how many of them cost at most a third. A price is that
of the cheaper of two orders of search; going both ways at once, unit for unit, pays at most twice that.

The draws are few and a price is skewed, so the same arms are also put together in two other ways, and where the three differ the number is not to be relied on (byhand/PROTOCOL.md, "A third run"; the ones that decide were counted: byhand/counted.py):
"draws pooled": of every question the units and the wrong answers in the mean over the draws, and the price worked out from these; "wrong answers pooled": how many acts are answered and wrong in the mean over the eight questions too.
"""
import json
import sys

import numpy as np

from rsi14.byhand.common import say
from rsi14.byhand.price import orders

KINDS, LIFE = ("level", "course", "total"), 9.02e8               # LIFE: units that a chain of the registered tests of RSI-13 had along its way
middle, size = lambda v: float(np.median(list(v))), lambda x: float(f"{x:.3g}")
WHAT = ("price", "acts first", "symbols first")


def read(f) -> tuple:
    """{(setting, before, kind): {history: {draw: {question: {what: units}}}}}; the bits of every arm; and the arms whose lists were too long to be made in full: their price is only what the programs in the lists cost, so it is a lower bound."""
    out, bits, least = {}, {}, set()
    for line in open(f):
        r = json.loads(line)
        key = (r["setting"] if r["before"] else "", "+".join(r["before"]), r["kind"])
        out.setdefault(key, {}).setdefault(r["lot"], {})[r["seed"]] = {k: {z: q[z] for z in WHAT} for k, q in r["questions"].items()}
        bits[key] = r["cost"] / 4
        if not r["whole"]:
            least.add(key)
    return out, bits, least


def pooled(rows: list, over_questions: bool) -> dict:
    """{question: units}, from the means over the draws of one language"""
    r, ks, out = rows[0], list(rows[0]["questions"]), {}
    which = {"waits": lambda p: p[0] < r["cost"], "met": lambda p: p[1] < r["cost"] or r["kind"] == "level", "both": lambda p: True}[r["case"]]
    n, everywhere = sum(map(which, r["right pairs"])), np.mean([[x["questions"][k]["wrong answered"] for k in ks] for x in rows], (0, 1))
    for k in ks:
        qs = [x["questions"][k] for x in rows]
        wrong, on = np.array([q["wrong answered"] for q in qs]), np.array([q["symbols on one"] for q in qs])
        on = [wrong[:, c] @ on[:, c] / wrong[:, c].sum() if wrong[:, c].sum() else on[:, c].mean(0) for c in (0, 1)]
        out[k] = min(orders(r["case"], n, sum(r["at"].values()), np.mean([q["units of the acts"] for q in qs], 0), everywhere if over_questions else wrong.mean(0), on, np.mean([q["symbols on the right one"] for q in qs], 0)))
    return out


def other_ways(f) -> dict:
    """{(setting, before, kind): {way: {question: units, the middle over the histories}}}"""
    rows, out = {}, {}
    for line in open(f):
        r = json.loads(line)
        rows.setdefault((r["setting"] if r["before"] else "", "+".join(r["before"]), r["kind"]), {}).setdefault(r["lot"], []).append(r)
    for key, lots in rows.items():
        for way, over in (("draws pooled", False), ("wrong answers pooled", True)):
            per = [pooled(v, over) for v in lots.values()]
            out.setdefault(key, {})[way] = {k: middle(p[k] for p in per) for k in per[0]}
    return out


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
    (A, bits, least), road = read(arms), json.load(open(raised))["prices"]
    if any(("", "", k) in least or any(x[0] == "open" and x[2] == k for x in least) for k in KINDS):
        raise ValueError("a list with a gap is no result where it decides")
    alone, ways = {k: A["", "", k][0] for k in KINDS if ("", "", k) in A}, other_ways(arms)
    out = {"from nothing": {}, "the other road": {}, "after": []}
    for k, v in alone.items():
        u = over_draws(v, "price")
        out["from nothing"][k] = {"units": size(middle(u.values())), "lives": size(middle(u.values()) / LIFE), "bits": bits["", "", k], "draws": len(v), "each draw": [size(middle(q["price"] for q in d.values())) for d in v.values()],
                                  **{z: size(middle(over_draws(v, z).values())) for z in WHAT[1:]}, **{w: size(middle(q.values())) for w, q in ways["", "", k].items()}, "questions": sorted(size(x) for x in u.values())}
    for b, r in road.items():                                    # raise a limit, then the symbol: from nothing and after the others
        qs = [q["price"] for q in r["questions"].values() if "price" in q]
        out["the other road"][b] = {"units": size(middle(qs)), "lives": size(middle(qs) / LIFE), "bits": r["cost"] / 4, "questions": sorted(size(q) for q in qs)}
    for (s, b, k), v in sorted(A.items()):
        if b and k in alone:
            r = {"setting": s, "before": b, "kind": k, "bits": bits[s, b, k], **({"a lower bound": True} if (s, b, k) in least else {}), **row(alone[k], v)}
            for w, q in ways[s, b, k].items():
                t = [u / ways["", "", k][w][z] for z, u in q.items()]
                r[w] = {"units": size(middle(q.values())), "times nothing": round(middle(t), 2), "at most a third": sum(x <= 1 / 3 for x in t)}
            out["after"].append(r)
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
