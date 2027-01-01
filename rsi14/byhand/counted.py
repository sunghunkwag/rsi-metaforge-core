"""The prices that decide, once more: the programs that are answered and wrong are counted where they are, and not guessed from a few.

python -m rsi14.byhand.counted CHAIN BEFORE SETTING LOT KIND OUT.jsonl [SEED] [PLACES]          PLACES: which of the eight questions, as 0,1,2
python -m rsi14.byhand.counted table COUNTED.jsonl [OUT.json]                                   every question against itself from nothing

What a price hangs on is how many acts are answered and wrong: each of them is charged with all symbols up to the cost of the right one, a billion units and more. price.py draws 200 to 1,500 programs of every way of running by lot. Wrong ones are
rare, so most draws hold none, and a few hold one that stands for hundreds. The mean over many draws is right; the middle over three is too low, and most of all from nothing, where one wrong answer costs most. So the fault leans towards "an opening
does not help" (byhand/PROTOCOL.md, "A third run").

Here programs are divided by their way of running and by whether F stands still in the loop ("until z stays: F(0) - z": what the loop moves does not reach F). Nearly all that is answered and wrong is a limit or of that sort, and of these every one is
tried. Programs with the same body and another start are one lot: one of them is tried and counts for all. Loops in which F moves are tried by lot. The formula of a price is the same (price.py, ``orders``). Four prices come out of the same tries:

    all           the list as it stands: this one decides
    real loops    without the loops in which F stands still: they hold the question at a place, in a loop's clothes, and the protocol gives that as the reason why programs without a loop are left out
    asked once    the same simpler question (the same 16 values, the same variable) is charged with symbols once, whatever programs make it
    both          the two together
"""
from __future__ import annotations

import ctypes
import json
import sys
import time

from rsi14.byhand import price as R, programs as P
from rsi14.byhand.common import C, W, enter, mind_of, np, say
from rsi14.engine import lib

ALL = 10 ** 9
STILL = {"lim": (ALL, ALL), "until still": (ALL, ALL), "for still": (ALL, ALL), "from still": (ALL, ALL)}
# how many lots are tried on every question: (of the programs cheaper than the right pair, of those that cost the same)
PLAN = {"course": {**STILL, "until moves": (250, 250), "for moves": (30, 30), "from moves": (20, 20)}, "total": {**STILL, "until moves": (2500, 2500), "for moves": (300, 300), "from moves": (200, 200)}}
PLAN["level"] = {**PLAN["total"], "lim": (ALL, 20000), "until still": (ALL, 8000), "for still": (ALL, 1500), "from still": (ALL, 800)}        # from nothing 266,105 limits cost as much as the right loop
WRONG, SYMBOLS = 16, 150                                         # wrong answers on which symbols are tried, and symbols of every way of running, from each of the two classes
FOUR = {"all": (False, False), "real loops": (True, False), "asked once": (False, True), "both": (True, True)}


def stands_still(bag, body: int) -> bool:
    """Does no F in this body hang on what the loop moves, z or s?"""
    op, a, b, _ = bag.spell(body)
    moves = np.zeros(len(op), bool)
    for k, o in enumerate(op):
        name = P.BASE[o]
        moves[k] = name in ("z", "s") or any(moves[q] for q in (a[k], b[k])[:P.ARITY[o]])
        if name == "f" and moves[a[k]]:
            return False
    return True


def lots(Ls: dict, last: int) -> tuple:
    """Of the programs cheaper than `last` and of those that cost `last`: {way and sort: (programs, where each lot begins among them, how many each holds)}. A lot: the programs with the same body; of a limit every program is one. And of every way
    which bodies hold F still."""
    out, still = [{}, {}], {}
    for way, (bag, X, _) in Ls.items():
        known = still.setdefault(way, {})
        for c in (0, 1):
            at = np.flatnonzero(X["total"] < last) if c == 0 else np.flatnonzero(X["total"] == last)
            if not len(at):
                continue
            if way == "lim":
                out[c]["lim"] = (at, np.arange(len(at)), np.ones(len(at), int))
                continue
            at = at[np.argsort(X["body"][at], kind="stable")]
            body, begins, size = np.unique(X["body"][at], return_index=True, return_counts=True)
            for z in body.tolist():
                if z not in known:
                    known[z] = stands_still(bag, z)
            q = np.array([known[z] for z in body.tolist()])
            for sort, which in (("still", q), ("moves", ~q)):
                if which.any():
                    out[c][f"{way} {sort}"] = (at, begins[which], size[which])
    return out, still


def _made(a):
    """Which question does an act make? The variable and the 16 values."""
    k, seed, (way, t, i, j) = a
    law, m = W.law("curated", int(k)), R._G["mind"].c(None, 0.0)
    bag, X = R._G["lists"][way][:2]
    buf, x, y, g = ctypes.create_string_buffer(int(lib().prog_sizeof())), np.zeros((law.d, 16)), np.zeros(16), np.zeros(16)
    lib().prog_from(P.lib().spell, bag.at, R.ptr(np.array([int(X[t]["way"]), int(X[t]["start"]), int(X[t]["body"])], np.int32)), buf)
    lib().act_values(ctypes.byref(law.c), ctypes.byref(m), law.low.ctypes.data_as(R.P_), law.high.ctypes.data_as(R.P_), ctypes.c_uint64(seed * 100003 + int(k)), buf, i, j, R.ptr(x), R.ptr(y), R.ptr(g))
    return (i, *(f"{v:.5g}" for v in g))


def counted(L, kind: str, questions, chain_mind, seed: int = 1, plan: dict | None = None) -> dict:
    """As price.price: units that the search pays until it has the right pair, question by question."""
    t0, plan = time.time(), plan or PLAN[kind]
    Ls = R.lists(L, max(R.cheapest(L, kind)))
    R._G.update(lists=Ls, mind=chain_mind, vars={k: R.variables(k) for k in questions})
    pairs = R.right_ones(L, Ls, kind)
    last = min(max(a[2], b[2]) for a, b in pairs)
    pairs = [(a, b) for a, b in pairs if max(a[2], b[2]) == last]
    acts, own = {a[:2] for a, _ in pairs}, kind == "level"
    if any(upto < last for _, _, upto in Ls.values()):
        raise ValueError("a list with a gap is no result")
    waits, met = [p for p in pairs if not own and p[0][2] < last], [p for p in pairs if own or p[1][2] < last]
    case, mine_ = ("waits", waits) if waits else ("met", met) if met else ("both", pairs)
    tried_as_acts = (0,) if case == "waits" else (0, 1)          # if only the symbol is waited for, the cheaper order never comes to acts that cost as much as it does
    (by, still), n_right = lots(Ls, last), len(mine_)
    size = [{w: int((X["total"] < last).sum()) for w, (_, X, _) in Ls.items()}, {w: int((X["total"] == last).sum()) for w, (_, X, _) in Ls.items()}]
    real = [{w: size[c][w] if w == "lim" else int(by[c][f"{w} moves"][2].sum()) if f"{w} moves" in by[c] else 0 for w in Ls} for c in (0, 1)]                          # programs of every way in which F moves
    say(before="lists", seconds=round(time.time() - t0), cost=last, case=case, right=n_right, lots=[{z: (int(v[2].sum()), len(v[2])) for z, v in b.items()} for b in by])
    per = {}
    with C.mp.get_context("fork").Pool(C.cores()) as pool:
        for k in questions:
            t1, rng, jobs, weight = time.time(), np.random.default_rng([seed, int(k)]), [], {}
            for c in tried_as_acts:
                for name, (at, begins, n) in by[c].items():
                    way, pick = name.split()[0], np.sort(rng.permutation(len(n))[:plan[name][c]])
                    rows = at[begins[pick] + rng.integers(0, n[pick])]
                    weight.update({(way, int(t)): (c, name, int(m)) for t, m in zip(rows, n[pick])})
                    step = 20 if name == "lim" else 4 if way in ("until", "for") else 2
                    jobs += [(way, rows[a:a + step], int(k), seed) for a in range(0, len(rows), step)]
            units, hit, stood, wrong = {}, {}, {}, []
            for way, rows, answers in pool.imap_unordered(R._acts, [jobs[z] for z in rng.permutation(len(jobs))], chunksize=1):
                for t, u, _, _ in rows:
                    c, name, m = weight[way, t]
                    units[c, name] = units.get((c, name), 0.0) + m * u
                    stood[c, name] = stood.get((c, name), 0) + m
                for x in answers:
                    if x[:2] not in acts:
                        c, name, m = weight[x[:2]]
                        hit.setdefault((c, name), []).append(m)
                        wrong.append((c, name, x, m))
            wrong.sort(key=lambda v: (v[0], v[1], v[2]))
            new, known = {}, set()                               # questions that no act before had made, by where they were met
            for (c, name, _, _), key in zip(wrong, pool.map(_made, [(k, seed, x) for _, _, x, _ in wrong], chunksize=4)):
                if key not in known:
                    known.add(key)
                    new[c, name] = new.get((c, name), 0) + 1
            strata, off = [{}, {}], [0.0, 0.0]
            for (c, name), m in stood.items():                   # every sort brought up to the number of its programs
                n, up = int(by[c][name][2].sum()), int(by[c][name][2].sum()) / m
                h = np.array(hit.get((c, name), []), float)
                strata[c][name] = {"programs": n, "stood for": m, "units": units[c, name] * up, "wrong": float(h.sum() * up), "met": len(h), "questions": new.get((c, name), 0) * up}
                off[c] += float((h ** 2).sum()) * up * (up - 1)  # how far the count may be off: nothing, if the sort was tried whole
            # symbols on some of the wrong answers, by lot, each as likely as the programs that it stands for
            sample = [{w: (0 if c == 0 else size[0][w]) + np.sort(rng.permutation(size[c][w])[:SYMBOLS]) for w in Ls if size[c][w]} for c in (0, 1)]
            both = {w: np.concatenate([s[w] for s in sample if w in s]) for w in Ls if any(w in s for s in sample)}
            holds = {w: np.array([w != "lim" and still[w][int(b)] for b in Ls[w][1]["body"][t]], bool) for w, t in both.items()}
            some = []
            for c in tried_as_acts:
                v = [(x, m * strata[c][name]["programs"] / strata[c][name]["stood for"]) for d, name, x, m in wrong if d == c]
                if v:
                    p = np.array([m for _, m in v])
                    z, times = np.unique(rng.choice(len(v), WRONG, p=p / p.sum()), return_counts=True)
                    some += [(c, v[i][0], int(n)) for i, n in zip(z, times)]
            if not own:
                a = mine_[0][0]
                some.append((2, (a[0], a[1], W.law("curated", int(k)).d - 1, enter()["rows"][k]["solve"][0]), 1))

            def cost(u, only) -> list:
                """Units of all symbols of each class on one answer; only: without those in which F stands still."""
                out = []
                for c in (0, 1):
                    at = {w: (both[w] >= size[0][w] if c else both[w] < size[0][w]) & ~(holds[w] & only) for w in sample[c]}
                    out.append(float(sum((real if only else size)[c][w] * u[w][at[w]].mean() for w in at if at[w].any())))
                return out
            tried, fitted, mine = {True: [[], []], False: [[], []]}, 0, {True: (0.0, 0.0), False: (0.0, 0.0)}
            for (c, _, n), (_, u, ok) in zip(some, pool.map(R._symbols, [(x, k, seed, both) for _, x, _ in some], chunksize=1)):
                if u is None:
                    continue
                for only in (False, True):
                    if c == 2:
                        mine[only] = cost(u, only)
                    else:
                        tried[only][c] += [cost(u, only)] * n
                fitted += len(ok) if c < 2 else 0
            out = {}
            for what, (only, once) in FOUR.items():
                of = lambda c, z: sum(v[z] for name, v in strata[c].items() if not (only and name.endswith("still")))
                on = [np.mean(tried[only][c] or tried[only][1 - c] or [mine[only]], axis=0).tolist() for c in (0, 1)]
                none = lambda c: float("nan") if c not in tried_as_acts else None
                U, N = [of(0, "units"), none(1) or of(1, "units")], sum((real if only else size)[1].values())
                V = [of(c, "questions" if once else "wrong") if none(c) is None else none(c) for c in (0, 1)]
                A, S = R.orders(case, n_right, N, U, V, on, mine[only])
                out[what] = {"price": float(np.nanmin([A, S])), "acts first": A, "symbols first": S, "units of the acts": U, "wrong answered": V, "symbols on one": on, "symbols on the right one": list(mine[only])}
            per[int(k)] = {**out.pop("all"), **out, "the count may be off by": [z ** 0.5 for z in off], "answers tried": [len(v) for v in tried[False]], "symbols that fitted": fitted, "strata": strata, "seconds": round(time.time() - t1)}
            say(question=int(k), **{z: per[int(k)][z] for z in ("price", "units of the acts", "wrong answered", "the count may be off by", "symbols on one", "symbols that fitted", "seconds")}, **{z: (v["price"], v["wrong answered"]) for z, v in out.items()})
    return {"cost": last, "right pairs": [(a[2], b[2], Ls[a[0]][0].text(Ls[a[0]][1][a[1]]), Ls[b[0]][0].text(Ls[b[0]][1][b[1]])) for a, b in pairs], "case": case, "right": n_right, "below": size[0], "at": size[1], "questions": per, "seconds": round(time.time() - t0)}


def apart(alone: dict, after: dict, right: int) -> float:
    """What if acts and symbols had tongues of their own? After the cheap road the new symbol shortens the symbol of a course or a total, but makes its act dearer, because both are written in one tongue. Here the act is looked for as from nothing, and
    its symbol in the tongue that holds the new one. Nobody has built that; put together from the same tries: the acts and the wrong answers of the arm from nothing, the units of symbols on a wrong answer and on the right one of the arm after."""
    return R.orders("waits", right, 1, (alone["units of the acts"][0], float("nan")), (alone["wrong answered"][0], float("nan")), after["symbols on one"], after["symbols on the right one"])[1]


def table(f) -> list:
    """Of every kind, from nothing and after every opening: units, and how many times the price from nothing of the same question, in the middle of the eight questions, and on how many it is at most a third."""
    got, n = {}, {}
    for line in open(f):
        r = json.loads(line)
        key = r["kind"], "+".join(r["before"]), r["lot"]
        n[key] = r["right"]
        for k, v in r["questions"].items():
            got.setdefault(key, {}).setdefault(k, {})[r["seed"]] = {z: v if z == "all" else v[z] for z in FOUR}
    middle, out = lambda v: float(np.median(list(v))), []
    for kind, before in sorted({k[:2] for k in got}):
        had = {lot: q for (a, b, lot), q in got.items() if (a, b) == (kind, before)}
        zero = got.get((kind, "", 0), {})
        ks, row = sorted({k for q in had.values() for k in q}), {"kind": kind, "before": before or "nothing", "histories": len(had), "draws": max(len(v) for q in had.values() for v in q.values())}
        ways = {z: lambda k, lot, z=z: [d[z]["price"] for d in had[lot][k].values()] for z in FOUR}
        if before == "root" and kind != "level":
            for z in FOUR:
                ways["tongues apart" + ("" if z == "all" else ", " + z)] = lambda k, lot, z=z: [apart(zero[k][s][z], d[z], n[kind, before, lot]) for s, d in had[lot][k].items() if s in zero.get(k, {})]
        for z, price in ways.items():
            units = {k: middle(w) for k in ks for w in [[middle(u) for lot in had if k in had[lot] for u in [price(k, lot)] if u]] if w}                                   # the middle over the draws, then over the histories
            row[z] = {"units": middle(units.values()) if units else None, "questions": len(units), "each": units}
            plain = z.split(", ")[-1] if ", " in z else z if z in FOUR else "all"
            t = {k: u / middle(d[plain]["price"] for d in zero[k].values()) for k, u in units.items() if k in zero} if before else {}
            if t:
                row[z].update({"times nothing": middle(t.values()), "at most a third": sum(x <= 1 / 3 for x in t.values()), "of": len(t), "each, times nothing": t})
        out.append(row)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "table":
        short = lambda v: {a: short(b) for a, b in v.items()} if isinstance(v, dict) else float(f"{v:.3g}") if isinstance(v, float) else v
        rows = [short(r) for r in table(sys.argv[2])]
        for r in rows:
            say(**{k: ({a: b for a, b in v.items() if not isinstance(b, dict)} if isinstance(v, dict) else v) for k, v in r.items()})
        if len(sys.argv) > 3:
            json.dump(rows, open(sys.argv[3], "w"), indent=1)
        sys.exit()
    chain, before, setting, lot, kind, out = sys.argv[1], [x for x in sys.argv[2].split("+") if x != "nothing"], sys.argv[3], int(sys.argv[4]), sys.argv[5], sys.argv[6]
    seed, eight = int(sys.argv[7]) if len(sys.argv) > 7 else 1, R.questions_of(kind)
    asked = [eight[int(z)] for z in sys.argv[8].split(",")] if len(sys.argv) > 8 else eight
    enter()
    L = R.language(before, setting, lot, kind)
    r = counted(L, kind, asked, mind_of(chain)[0], seed)
    with open(out, "a") as f:
        f.write(json.dumps({"chain": chain, "setting": setting, "before": before, "lot": lot, "kind": kind, "seed": seed, "kept": [P.text_of(t) for t in L.kept], **r}) + "\n")
