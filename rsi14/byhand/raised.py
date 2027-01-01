"""The other road to a level, the one of the order's own example: a limit is raised (the power of the quantity that a relation between terms may hold), and "the value at which this expression is nothing" is added to what an answer may say.

python -m rsi14.byhand.raised opens CHAIN OUT.jsonl          how many levels are found with 100,000 units, by the highest power
python -m rsi14.byhand.raised price CHAIN OUT.json           what the search would pay to find the symbol: every program with a loop, from cheap to dear, tried on a relation that closed with the raised limit
python -m rsi14.byhand.raised shut CHAIN OUT.jsonl           without the change, 10,000,000 units: is the kind shut?
python -m rsi14.byhand.raised still CHAIN OUT.jsonl          with the change, 10,000,000 units: are the other kinds still shut?

core/inquire.c (look_terms, formula) and core/change.c (root_of), all under -DPERFECT: the session's, by hand. The error that the core assumed for the value of a level, 1e-12, was the session's too; the values are good to 2.5e-16
(``true_error``), and 1e-15 is what is assumed here.
"""
from __future__ import annotations

import ctypes
import json
import sys
import time

from rsi14.byhand import change, opened
from rsi14.byhand import price as R
from rsi14.byhand import programs as P
from rsi14.byhand.common import C, N, W, enter, mind_of, np, oracle, say
from rsi14.byhand.shut_vessel import drawn
from rsi14.engine import lib

LEVELS = ("level: line", "level: quadratic", "level: root", "level: odd root")
P_ = ctypes.POINTER(ctypes.c_double)


def raise_to(power: int, exact: float = 1.0) -> None:
    lib().raised_set(power)
    lib().exact_set(ctypes.c_double(exact))


def begin(chain: str):
    of, (M, _) = drawn(enter(), 150), mind_of(chain)
    N.Mind.relates = M.relates
    oracle()
    change.use([], 3000)
    opened.M = M
    return M, {k: of[k] for k in LEVELS}


def share(out: dict) -> dict:
    return {k: round(((v[0] or 0) * v[2] + (v[1] or 0) * v[3]) / (v[2] + v[3]), 1) for k, v in out.items()}


def opens(chain: str, out: str) -> None:
    M, pile = begin(chain)
    for exact in (0.0, 1.0):
        for power in (0, 3, 4, 5, 8, 11):
            for purse in (1e5,) if power < 11 or not exact else (1e5, 2e5, 4e5):
                t = time.time()
                raise_to(power, exact)
                r = opened.exam(M, pile, purse)
                line = {"chain": chain, "assumed error of a level": 1e-15 * exact or 1e-12, "highest power": power or 2, "purse": purse, "found": share(r), "questions": {k: v[2] + v[3] for k, v in r.items()}, "seconds": round(time.time() - t, 1)}
                open(out, "a").write(json.dumps(line) + "\n")
                say(**line)


def shut(chain: str, out: str) -> None:
    M, pile = begin(chain)
    pile = {k: pile[k] for k in LEVELS[2:]}
    raise_to(0)
    for purse in (1e5, 1e6, 1e7):
        t = time.time()
        r = opened.exam(M, pile, purse, (99, 98, 97) if purse < 1e7 else (99,))
        line = {"chain": chain, "assumed error of a level": 1e-15, "highest power": 2, "purse": purse, "found": share(r), "questions": {k: v[2] + v[3] for k, v in r.items()}, "seconds": round(time.time() - t, 1)}
        open(out, "a").write(json.dumps(line) + "\n")
        say(**line)


def still(chain: str, out: str, most: int = 40) -> None:
    """With this change in place and 10,000,000 units: are the next kinds still shut? Up to `most` questions of each, by lot."""
    M, _ = begin(chain)
    of, rng = drawn(enter(), 150), np.random.default_rng(1601)
    pile = {k: [of[k][z] for z in rng.permutation(len(of[k]))[:most]] for k in ("level: odd root", "total: area", "course: curve")}
    raise_to(HIGHEST)
    for kind, v in pile.items():
        t = time.time()
        r = opened.exam(M, {kind: v}, 1e7, (99,))
        line = {"chain": chain, "assumed error of a level": 1e-15, "highest power": HIGHEST, "purse": 1e7, "found": share(r), "questions": {k: v[2] + v[3] for k, v in r.items()}, "seconds": round(time.time() - t, 1)}
        open(out, "a").write(json.dumps(line) + "\n")
        say(**line)


def relation(k: int, chain: str, i: int, bag=None, prog=None, near: float = 1e-6, seed: int = 7):
    """The relation that closes along variable i of a question, with the limits as they stand, and the programs tried on it: terms, highest power, units of the look; rows right less wrong, units."""
    law, m = W.law("curated", int(k)), mind_of(chain)[0].c(None, 0.0)
    prog = np.zeros((0, 3), np.int32) if prog is None else np.ascontiguousarray(prog, np.int32)
    out, right, units = np.zeros(3, np.int64), np.zeros(max(1, len(prog)), np.int8), np.zeros(max(1, len(prog)), np.int32)
    lib().relation_try.restype = ctypes.c_long
    lib().relation_try(ctypes.byref(law.c), ctypes.byref(m), law.low.ctypes.data_as(P_), law.high.ctypes.data_as(P_), ctypes.c_uint64(seed), i, P.lib().spell, bag.at if bag else None, R.ptr(prog), ctypes.c_long(len(prog)), ctypes.c_double(near), R.ptr(out), R.ptr(right), R.ptr(units))
    return out.tolist(), right, units


OTHERS = 4                                                       # limits that the order names besides the powers: functions of x, terms of a set, sets, values; each raised by a step and given the purse of one try (R.PURSE). Whatever
                                                                 # closes with them has no higher power, and the formula that the system has for it says nothing new
HIGHEST = 11


def _tried(a):
    k, chain, i, power, way, lo, hi = a
    bag, X = R._G["lists"][way][:2]
    raise_to(power)
    prog = np.array([[int(p["way"]), int(p["start"]), int(p["body"])] for p in X[lo:hi]], np.int32).reshape(-1, 3)
    _, right, units = relation(k, chain, i, bag, prog)
    return way, lo, right[:len(prog)], units[:len(prog)]


def price_of(L, chain: str, questions, top: int | None = None, seed: int = 1) -> dict:
    """Units until the search has the symbol that says the quantity out of a relation with a raised power: the looks with every limit raised in turn, then all programs with a loop on the first relation that closed and that the old formula cannot
    undo, from cheap to dear (in the mean over the lot among those of equal cost). All of them are really tried."""
    rng, t0 = np.random.default_rng(seed), time.time()
    top = top or min(L.price(P.whole("until", s, b)) for s in ("1", "2", "pi", "w") for b in ("+ z f z", "- z f z"))
    Ls = R.lists(L, top, 400_000)
    R._G.update(lists=Ls)
    out = {"cost": top, "programs": {w: len(X) for w, (_, X, _) in Ls.items()}, "questions": {}}
    with C.mp.get_context("fork").Pool(C.cores()) as pool:
        for k in questions:
            looks, hit = 0, None
            for power in range(3, HIGHEST + 1):
                raise_to(power)
                for i in rng.permutation(R.variables(k)):
                    (terms, high, units), *_ = relation(k, chain, int(i))
                    looks += units
                    if high > 2:
                        hit = (int(i), power, terms, high)
                        break
                if hit:
                    break
            line = {"looks": looks, "closes": hit}
            if hit:
                jobs = [(k, chain, hit[0], hit[1], w, a, min(len(X), a + 400)) for w, (_, X, _) in Ls.items() for a in range(0, len(X), 400)]
                cost, right, units = [], [], []
                texts = []
                for w, a, ok, u in pool.imap_unordered(_tried, jobs):
                    X = Ls[w][1]
                    cost.append(X["total"][a:a + len(u)])
                    right.append(ok >= 12)
                    units.append(u)
                    texts += [Ls[w][0].text(X[a + z]) for z in np.flatnonzero(ok >= 12)]
                cost, right, units = map(np.concatenate, (cost, right, units))
                line["right"] = sorted(texts)[:12]
                if right.any():
                    c = int(cost[right].min())
                    at = cost == c
                    line |= {"cost": c, "tried": int((cost < c).sum()), "of that cost": int(at.sum()), "right ones": int((right & at).sum()), "symbols": float(units[cost < c].sum() + units[at].sum() / (1 + (right & at).sum()))}
                    line["price"] = looks + OTHERS * R.PURSE + line["symbols"] + 2e5            # and the trial of what was found, on questions of the kind: half of them are found with 100,000 units
            out["questions"][str(int(k))] = line
    had = [q["price"] for q in out["questions"].values() if "price" in q]
    return {**out, "price": float(np.median(had)) if had else None, "seconds": round(time.time() - t0)}


def questions_of(chain: str) -> list:
    """By lot, of the 24 smallest polynomial levels, from those that are found with the raised limit and 100,000 units at least twice in three times."""
    M, pile = begin(chain)
    raise_to(HIGHEST)
    small = sorted((k for k, _ in pile["level: root"]), key=lambda k: (W.law("curated", int(k)).d, k))[:24]
    with C.mp.get_context("fork").Pool(C.cores()) as p:
        got = p.map(opened.job, [(k, 1e5, s) for k in small for s in (99, 98, 97)], chunksize=1)
    good = [k for k in small if sum(r == 1 for q, _, r, _ in got if q == k) >= 2]
    return [int(good[z]) for z in np.random.default_rng([1414, 3]).permutation(len(good))[:8]]


if __name__ == "__main__":
    what, chain, out = sys.argv[1:4]
    if what == "price":
        enter()
        qs = questions_of(chain)
        say(questions=qs)
        res = {}
        for before, lot in [((), 0)] + [((b,), lot) for b in ("course", "total", "level") for lot in (0, 1)]:
            L = R.language(before, "open", lot)
            r = price_of(L, chain, qs)
            res["+".join(before) + f" {lot}" if before else "nothing"] = r
            say(before=before, lot=lot, **{k: v for k, v in r.items() if k != "questions"})
            json.dump({"chain": chain, "order": "raise a limit, then the symbol", "prices": res}, open(out, "w"), indent=1)
    else:
        {"opens": opens, "shut": shut, "still": still}[what](chain, out)
