"""What does the system's own search pay to find a change? byhand/PROTOCOL.md says what is measured and how it is decided; core/price.c makes the tries.

python -m rsi14.byhand.price tries CHAIN KIND SIZE OUT.json [PART OF]     every program of SIZE symbols, or a PART of them by lot, as an act on one stuck question of the kind
python -m rsi14.byhand.price arms CHAIN BEFORE SETTING LOT OUT.jsonl      the prices of the kinds that are still shut after those of BEFORE (nothing, or kinds joined by +) were opened
"""
from __future__ import annotations

import ctypes
import functools
import json
import sys
import time

from rsi14.byhand import programs as P
from rsi14.byhand.common import RESULTS, C, N, W, enter, mind_of, np, one_of, load, say
from rsi14.byhand.shut_vessel import drawn
from rsi14.engine import lib

WAYS = ("lim", "until", "for", "from")                            # only programs with a loop, or a limit, are looked for
LEAVES = {"lim": "h w v", "until": "z h w v", "for": "z s h w v", "from": "z s h w v"}
STARS = {"level": ("level: root", "level: odd root"), "course": ("course: curve",), "total": ("total: area",)}
# What opens the kinds: pairs of an act and a symbol. f and -f say the same of a rate, each with a symbol of its own (1/f and -1/f do too, but h / (F(h) - v) is no limit for every F, and such programs are not in the lists). The programs that
# turn a question round are found in the list itself (``Bag.turns_round``); each of them is its own symbol. Every form has been tried: byhand/forms.py.
PAIRS = {"course": [(("lim", "", a.replace("V", v)), ("for", "v", b)) for v in ("v", "f 0") for a, b in (("/ - f h V h", "+ z * h f z"), ("/ - V f h h", "- z * h f z"))],
         "total": [(("lim", "", a), ("from", "0", b)) for a, b in (("/ f + v h h", "+ z * h f s"), ("/ f - v h h", "- z * h f s"))]}
KINDS = ("level", "course", "total")
ENDS = {-2: "not asked", -1: "no program", 0: "no values", 1: "nothing new", 2: "loses a variable", 3: "stays open", 4: "answered"}
PURSE = 12500
P_ = ctypes.POINTER(ctypes.c_double)
ptr = lambda a: a.ctypes.data_as(ctypes.c_void_p)


def pile(kind: str, most: int = 24) -> list:
    """The smallest stuck questions of the kind."""
    w = enter()
    ks = {k for x in STARS[kind] for k, _ in drawn(w, 150)[x]}
    return sorted(ks, key=lambda k: (W.law("curated", int(k)).d, k))[:most]


def programs_of(size: int, ways=WAYS, part: float = 1.0, seed: int = 1) -> dict:
    """{way: (bag, programs of this many symbols, its way of running and its start counted)}, a part of them by lot."""
    L, out, rng = P.Language(), {}, np.random.default_rng(seed)
    one = int(L.C[0, 0])
    inner = int(L.C[1 + 3 * P.ID["+"], 0])
    return {way: _class(L, way, size, one, inner, part, rng) for way in ways}


def _class(L, way, size, one, inner, part, rng):
    b = size - {"lim": 1}.get(way, 2)                            # symbols of the body, with the shortest start
    if b < 1:
        return None
    bag = L.bag((b - 1) * inner, 12_000_000, LEAVES[way])
    X = bag.programs(one + (size - 1) * inner, True, 12_000_000, (way,))
    X = X[X["total"] == one + (size - 1) * inner]
    return bag, X if part >= 1 else X[np.sort(rng.permutation(len(X))[:int(np.ceil(part * len(X)))])]


_G: dict = {}


def _tries(a):
    way, lo, hi, k, seed = a
    bag, X = _G["classes"][way]
    law, m, n = W.law("curated", int(k)), _G["mind"].c(None, 0.0), _G["variables"]
    prog, pair = [], []
    for p in X[lo:hi]:
        row = [int(p["way"]), int(p["start"]), int(p["body"])]
        two = bag.names_v(row)
        for i in n:
            for j in ([x for x in n if x != i] if two else [-1]):
                prog.append(row)
                pair.append((i, j))
    prog, pair = np.array(prog, np.int32).reshape(-1, 3), np.array(pair, np.int32).reshape(-1, 2)
    ends, units = np.zeros(len(prog), np.int8), np.zeros(len(prog), np.int32)
    lib().acts_try(ctypes.byref(law.c), ctypes.byref(m), law.low.ctypes.data_as(P_), law.high.ctypes.data_as(P_), ctypes.c_longlong(PURSE), ctypes.c_uint64(seed * 100003 + int(k)), P.lib().spell, bag.at, ptr(prog), ptr(pair), ctypes.c_long(len(prog)), ptr(ends), ptr(units))
    won = [(way, bag.text({"way": prog[t, 0], "start": prog[t, 1], "body": prog[t, 2]}), int(pair[t, 0]), int(pair[t, 1]), int(units[t])) for t in np.flatnonzero(ends == 4)]
    return way, hi - lo, len(prog), int(units.sum()), np.bincount(ends[ends >= 0], minlength=5).tolist(), won


@functools.lru_cache(None)
def variables(k: int) -> list:
    """The variables that the question answers to."""
    law = W.law("curated", int(k))
    rng = np.random.default_rng(3)
    x = rng.uniform(law.low, law.high, (16, law.d))
    y, out = law.values(x), []
    for j in range(law.d):
        z = x.copy()
        z[:, j] = rng.uniform(law.low[j], law.high[j], 16)
        u = law.values(z)
        if np.any(np.isfinite(u) & np.isfinite(y) & (np.abs(u - y) > 1e-9 * np.abs(y))):
            out.append(j)
    return out


def run_tries(chain: str, kind: str, k: int, classes: dict, seed: int = 1, chunk: int = 40) -> dict:
    _G.update(classes={w: c for w, c in classes.items() if c and len(c[1])}, mind=mind_of(chain)[0], variables=variables(k))
    jobs, t = [(w, a, min(len(c[1]), a + chunk), k, seed) for w, c in _G["classes"].items() for a in range(0, len(c[1]), chunk)], time.time()
    out = {w: {"programs": 0, "tries": 0, "units": 0, "ends": np.zeros(5, int), "answered": []} for w in _G["classes"]}
    with C.mp.get_context("fork").Pool(C.cores()) as p:
        for way, n, tries, units, ends, won in p.imap_unordered(_tries, jobs, chunksize=1):
            o = out[way]
            o["programs"] += n
            o["tries"] += tries
            o["units"] += units
            o["ends"] += ends
            o["answered"] += won
    return {"kind": kind, "question": int(k), "variables": len(_G["variables"]), "seconds": round(time.time() - t), **{w: {**o, "ends": o["ends"].tolist()} for w, o in out.items()}}


# ---------------------------------------------------------------- how what was found is kept
SETTINGS = ("open", "best piece", "own", "own, once", "own, twelve times", "open and own")
ROUND = [("until", a, b) for b in ("+ z - w f z", "/ * z w f z", "+ z - f z w") for a in ("1", "2", "pi", "w", "v")]


def found(kind: str, lot: int = 0) -> list:
    """The pair that the search finds: one of those that are right and cost the same. Lots 0 to 3 are all four combinations of the forms of a course and a total, each with another form of a level."""
    if kind == "level":
        return [P.whole(*ROUND[7 * lot % len(ROUND)])] * 2
    if kind == "root":                                           # levels on the other road: a relation that may hold higher powers, and "the value at which this expression is nothing" (byhand/PROTOCOL.md)
        return [P.whole("until", "1", ("+ z f z", "- z f z")[lot % 2])]
    return [P.whole(*x) for x in PAIRS[kind][(lot if kind == "course" else lot // 2) % 2]]


def language(before, setting: str, lot: int = 0, kind: str | None = None) -> "P.Language":
    """The language after the kinds `before` were opened."""
    trees = [t for k in before for t in found(k, lot)]
    return best_piece(trees, kind) if setting == "best piece" and trees else kept_in(trees, setting)


def best_piece(trees: list, kind: str) -> "P.Language":
    """Chosen in hindsight: the one piece of what was found before that makes this kind cheapest, as the only new symbol. Of those that make it equally cheap the smallest."""
    all_ = sorted({x for t in trees for x in P.pieces(t)}, key=lambda x: (P.size(x), P.text_of(x)))
    return min((P.Language([x]) for x in all_), key=lambda L: max(cheapest(L, kind)))


def kept_in(trees: list, setting: str) -> "P.Language":
    if not trees:
        return P.Language()
    if setting.startswith("own"):
        return P.learnt(trees, {"own": 3, "own, once": 1, "own, twelve times": 12}[setting])
    kept = []
    for t in trees:
        kept += [o for o in P.opened(t) if o not in kept]
    return P.Language(kept) if setting == "open" else P.learnt(trees, 3, kept)


# ---------------------------------------------------------------- the lists of a language, as far as they are needed
def lists(L, top: int, cap: int = 25_000_000) -> dict:
    """{way: (bag, programs that cost at most `top`, up to which cost none is missing)}"""
    out, inf = {}, 10 ** 6
    for way in WAYS:
        w = P.ID[way]
        own = int(L.C[0, w])
        row = lambda place: min(int(L.C[1 + 3 * w + place, s]) for s in range(L.nsym))
        least = own + (row(0) if way == "lim" else row(0) + row(1))
        rest = top - least
        if rest < 0:
            continue
        bag = L.bag(rest, cap, LEAVES[way])
        X = bag.programs(top, True, cap, (way,))
        upto = min(top, least + bag.done if bag.full else top, int(X["total"].max()) - 1 if bag.lack and len(X) else top)
        out[way] = (bag, X[X["total"] <= upto], upto)            # only what is listed without a gap counts: up to this cost
    return out


def cheapest(L, kind: str) -> tuple:
    """(cost of the cheapest right act, of its symbol), in quarter bits, as they are written in this language."""
    if kind == "level":
        c = min(L.price(P.whole("until", a, b)) for a in ("1", "2", "pi", "w", "v") for b in ("+ z - w f z", "/ * z w f z", "+ z - f z w", "+ z * h - w f z", "+ z * h - f z w", "+ z / - w f z h", "- z * h - w f z"))
        return c, c
    return min(((L.price(P.whole(*a)), L.price(P.whole(*b))) for a, b in PAIRS[kind]), key=max)


# ---------------------------------------------------------------- what the tries of a list cost: really made, all of them or some by lot
def _acts(a):
    """Tries of some programs as acts, each with every choice of variables: [units, answered] of each, and the answered ones."""
    way, rows, k, seed = a
    bag, X = _G["lists"][way][:2]
    law, m, n = W.law("curated", int(k)), _G["mind"].c(None, 0.0), variables(k)
    prog, pair, of = [], [], []
    for t in rows:
        row = [int(X[t]["way"]), int(X[t]["start"]), int(X[t]["body"])]
        for i in n:
            for j in ([x for x in n if x != i] if bag.names_v(row) else [-1]):
                prog.append(row)
                pair.append((i, j))
                of.append(t)
    prog, pair, of = np.array(prog, np.int32).reshape(-1, 3), np.array(pair, np.int32).reshape(-1, 2), np.array(of)
    ends, units = np.zeros(len(prog), np.int8), np.zeros(len(prog), np.int32)
    lib().acts_try(ctypes.byref(law.c), ctypes.byref(m), law.low.ctypes.data_as(P_), law.high.ctypes.data_as(P_), ctypes.c_longlong(PURSE), ctypes.c_uint64(seed * 100003 + int(k)), P.lib().spell, bag.at, ptr(prog), ptr(pair), ctypes.c_long(len(prog)), ptr(ends), ptr(units))
    return way, [(int(t), int(units[of == t].sum()), int((ends[of == t] == 4).sum()), int((of == t).sum())) for t in rows], [(way, int(of[t]), *map(int, pair[t])) for t in np.flatnonzero(ends == 4)]


def _symbols(a):
    """Tries of some programs as symbols on the answer to what one act made: units of each over all choices, and which are right."""
    act, k, seed, rows = a                                       # rows: {way: indices}
    way, t, i, j = act
    said, d, x, want, rel = answer(k, way, t, i, j, seed)
    if said is None:
        return act, None, []
    out, right = {}, []
    for w, ts in rows.items():
        bag, X = _G["lists"][w][:2]
        units = np.zeros(len(ts))
        prog = np.array([[int(X[q]["way"]), int(X[q]["start"]), int(X[q]["body"])] for q in ts], np.int32).reshape(-1, 3)
        two = np.array([bag.names_v(p) for p in prog], bool)
        for at in rel:
            for jj in [-1] + [v for v in range(d) if v != i and v in _G["vars"][k]]:
                sub = np.flatnonzero(two) if jj >= 0 else np.flatnonzero(~two)
                if not len(sub):
                    continue
                q, ok, u = np.ascontiguousarray(prog[sub]), np.zeros(len(sub), np.int8), np.zeros(len(sub), np.int32)
                lib().symbols_try(ctypes.byref(said), d, ptr(x), ptr(want), at, i, jj, P.lib().spell, bag.at, ptr(q), ctypes.c_long(len(sub)), ctypes.c_double(1e-5), ptr(ok), ptr(u))
                units[sub] += u
                right += [(w, int(ts[sub[z]]), at, jj) for z in np.flatnonzero(ok >= 12)]
        out[w] = units
    return act, out, right


class Spoken(ctypes.Structure):
    _fields_ = [("n", ctypes.c_int), ("root", ctypes.c_int), ("op", ctypes.c_int * 600), ("a", ctypes.c_int * 600), ("b", ctypes.c_int * 600), ("num", ctypes.c_double * 600)]


def answer(k: int, way: str, t, i: int, j: int, seed: int):
    """The answer to what the act made of question k, as a plain formula; 16 rows of values and what the question is there; the variables that the answer names."""
    law, m, said, out = W.law("curated", int(k)), _G["mind"].c(None, 0.0), Spoken(), np.zeros(4, np.int64)
    bag, X = _G["lists"][way][:2]
    buf = ctypes.create_string_buffer(int(lib().prog_sizeof()))
    row = np.array([int(X[t]["way"]), int(X[t]["start"]), int(X[t]["body"])], np.int32)
    lib().prog_from(P.lib().spell, bag.at, ptr(row), buf)
    end = lib().act_try(ctypes.byref(law.c), ctypes.byref(m), law.low.ctypes.data_as(P_), law.high.ctypes.data_as(P_), ctypes.c_longlong(PURSE), ctypes.c_uint64(seed * 100003 + int(k)), buf, i, j, ptr(out), ctypes.byref(said))
    if end != 4 or not said.n:
        return None, law.d, None, None, None
    x = np.ascontiguousarray(np.random.default_rng(11).uniform(law.low, law.high, (16, law.d)).T)
    want = np.ascontiguousarray(law.values(x.T))
    return said, law.d, x, want, sorted({said.a[q] for q in range(said.n) if said.op[q] == -1})


# ---------------------------------------------------------------- the price of one kind in one language
def opens(start: str, body: str) -> bool:
    """Of the loops that stay where F(z) = w: does this one open half of the levels (byhand/openings.py)? Those that add do, and z * w / F(z) does; z * F(z) / w finds 47 in 100, and those that start at nothing find a third at most."""
    if start == "0":
        return False
    if body.split()[0] in "+-":
        return True
    try:
        return abs(_value(P.parse(body), {"z": 1.0, "w": 2.0, "f": 3.0, "h": 0.0625, "v": 5.0}) - 2 / 3) < 1e-9
    except (ZeroDivisionError, ValueError, OverflowError, KeyError):
        return False


def _value(t: tuple, at: dict) -> float:
    """A body worked out at one point, with F a number that does not change."""
    import math
    if t[0] == "f":
        return at["f"]
    k = [_value(x, at) for x in t[1:]]
    one = {"neg": lambda a: -a, "inv": lambda a: 1 / a, "sq": lambda a: a * a, "sqrt": math.sqrt, "exp": math.exp, "log": math.log, "sin": math.sin, "cos": math.cos, "tanh": math.tanh, "asin": math.asin}
    two = {"+": lambda a, b: a + b, "-": lambda a, b: a - b, "*": lambda a, b: a * b, "/": lambda a, b: a / b}
    return one[t[0]](*k) if t[0] in one else two[t[0]](*k) if t[0] in two else {"0": 0.0, "1": 1.0, "2": 2.0, "pi": math.pi}[t[0]] if t[0] in ("0", "1", "2", "pi") else at[t[0]]


def right_ones(L, Ls: dict, kind: str) -> list:
    """The right pairs that stand in the lists: [(act, symbol)], each (way, index, cost); the symbol of an act that turns a question round is the act's own program."""
    out = []
    if kind == "level":
        if "until" in Ls:
            bag, X, _ = Ls["until"]
            for t in np.flatnonzero(bag.turns_round(X)):
                start, body = bag.text(X[t]).split(" ; ")
                if opens(start.split(" ", 1)[1], body):
                    out.append((("until", int(t), int(X["total"][t])),) * 2)
        return out
    for pair in PAIRS[kind]:
        at = []
        for w, st, body in pair:
            if w in Ls:
                bag, X, _ = Ls[w]
                f = np.flatnonzero(X["print"] == np.uint64(bag.print_of(w, st, body)))
                if len(f):
                    at.append((w, int(f[0]), int(X["total"][f[0]])))
        if len(at) == 2:
            out.append(tuple(at))
    return out


SAMPLE = {"level": {"lim": 1500, "until": 1000, "for": 150, "from": 100}, "total": {"lim": 1500, "until": 1000, "for": 150, "from": 100}, "course": {"lim": 400, "until": 120, "for": 12, "from": 8}}      # programs by lot that are really tried as acts, on every question
ASKED = {"level": 8, "total": 8, "course": 8}                    # questions of the kind, by lot from the 24 smallest: the same in all arms


def questions_of(kind: str) -> list:
    """By lot, of the 24 smallest stuck ones, from those on which at least half of the forms of the right pair are found with the purse of one try (byhand/forms.py)."""
    good = [int(k) for k, v in json.load(open(RESULTS / "price_forms.json"))["questions"][kind].items() if v >= 0.5]
    return [good[z] for z in np.random.default_rng([1414, KINDS.index(kind)]).permutation(len(good))[:ASKED[kind]]]


def price(L, kind: str, questions, chain_mind, nans: int = 12, nsym: int = 150, seed: int = 1, Ls: dict | None = None) -> dict:
    """Units that the search pays until it has the right pair, by the order of byhand/PROTOCOL.md: cost by cost; acts of that cost, each answered one with the symbols that are cheaper, then the symbols of that cost on all that were answered. In the mean
    over the lot among programs of equal cost."""
    t0, rng = time.time(), np.random.default_rng(seed)
    Ls = Ls or lists(L, max(cheapest(L, kind)))
    _G.update(lists=Ls, mind=chain_mind, vars={k: variables(k) for k in questions})
    pairs = right_ones(L, Ls, kind)
    last = min((max(a[2], b[2]) for a, b in pairs), default=None)
    pairs = [(a, b) for a, b in pairs if max(a[2], b[2]) == last]
    acts = [a for a, _ in pairs]
    own = kind == "level"
    lack = [w for w, (_, _, upto) in Ls.items() if last is None or upto < last]
    below, at = {}, {}
    for w, (bag, X, _) in Ls.items():
        below[w], at[w] = (int((X["total"] < last).sum()), int((X["total"] == last).sum())) if last else (len(X), 0)
    within = {w: below[w] + at[w] for w in Ls}                   # the lists are sorted: what stands behind the right pair is never tried
    out = {"cost": last, "right pairs": [(a[2], b[2], Ls[a[0]][0].text(Ls[a[0]][1][a[1]]), Ls[b[0]][0].text(Ls[b[0]][1][b[1]])) for a, b in pairs], "below": below, "at": at, "cut": lack}
    with C.mp.get_context("fork").Pool(C.cores()) as pool:
        per = {}
        for k in questions:
            jobs = []
            for w, (bag, X, _) in Ls.items():
                n = within[w]
                if n:
                    rows = np.sort(rng.permutation(n)[:SAMPLE[kind][w]])
                    jobs += [(w, rows[a:a + 10], k, seed) for a in range(0, len(rows), 10)]
            got, answered = {w: [] for w in Ls}, {w: [] for w in Ls}
            for w, a, b in pool.imap_unordered(_acts, [jobs[z] for z in rng.permutation(len(jobs))], chunksize=1):
                got[w] += a
                answered[w] += b
            A = {w: (float(np.mean([g[1] for g in v])), float(np.mean([g[2] for g in v])), len(v), int(sum(g[3] for g in v))) for w, v in got.items() if v}       # units a program, answered a program
            wrong = [(x, A[x[0]][1] * within[x[0]] / max(1, len(answered[x[0]]))) for w in answered for x in answered[w] if (x[0], x[1]) not in {a[:2] for a in acts}]
            some = [wrong[z] for z in rng.permutation(len(wrong))[:nans]]
            rows = {w: np.sort(rng.permutation(within[w])[:nsym]) for w in Ls if within[w]}
            Y = []
            for (act, u, right), (_, weight) in zip(pool.map(_symbols, [(x, k, seed, rows) for x, _ in some], chunksize=1), some):
                if u is not None:
                    Y.append((weight, {w: float(v.mean()) for w, v in u.items()}, len(right)))
            y = {w: float(np.average([v[1][w] for v in Y], weights=[v[0] for v in Y])) for w in rows} if Y else {w: 0.0 for w in rows}
            n = lambda d, w: d.get(w, 0)
            Alo, Aat = sum(n(below, w) * A[w][0] for w in A), sum(n(at, w) * A[w][0] for w in A)
            Wlo, Wat = sum(n(below, w) * A[w][1] for w in A), sum(n(at, w) * A[w][1] for w in A)
            Ylo, Yat = sum(n(below, w) * y[w] for w in y), sum(n(at, w) * y[w] for w in y)
            if last is None:
                total = {"acts": Alo, "symbols": Wlo * Ylo}
            else:
                waits = [] if own else [p for p in pairs if p[0][2] < last]          # right acts that were met before and only wait for their symbol
                mine = (0.0, 0.0)
                if not own:                                      # the symbols on the right act itself
                    a, d = (waits or pairs)[0][0], W.law("curated", int(k)).d
                    u = pool.apply(_symbols, (((a[0], a[1], d - 1, enter()["rows"][k]["solve"][0]), k, seed, rows),))[1]
                    mine = tuple(sum(n(b, w) * float(v.mean()) for w, v in u.items()) for b in (below, at)) if u else (Ylo, Yat)
                met = [p for p in pairs if own or p[1][2] < last]                     # right acts of this cost whose symbol is cheaper
                nt = sum(at.values())
                f = (nt + 1) / (len(met) + 1) / max(1, nt)
                if waits:
                    total = {"acts": Alo, "symbols": Wlo * (Ylo + Yat / (len(waits) + 1)) + mine[0] + mine[1] / 2}
                elif met:
                    total = {"acts": Alo + f * Aat, "symbols": (Wlo + f * Wat) * Ylo + mine[0]}
                else:                                            # both cost the same
                    total = {"acts": Alo + Aat, "symbols": (Wlo + Wat) * (Ylo + Yat / (len(pairs) + 1)) + mine[0] + mine[1] / 2}
            per[int(k)] = {**{z: float(v) for z, v in total.items()}, "price": float(sum(total.values())), "acts made": {w: A[w] for w in A}, "wrong answered": (float(Wlo), float(Wat)), "symbols on one": (float(Ylo), float(Yat)), "answers tried": len(Y), "symbols that fitted": sum(v[2] for v in Y)}
    return {**out, "whole": not lack and last is not None, "price": float(np.exp(np.mean([np.log(v["price"] + 1) for v in per.values()]))), "questions": per, "seconds": round(time.time() - t0)}


def free(Ls: dict) -> None:
    for bag, _, _ in Ls.values():
        bag.free()


def arms(chain: str, before, setting: str, lot: int, out: str, kinds=KINDS) -> None:
    """The prices of the kinds that are not open yet, after those of `before`."""
    enter()
    mind, kinds, Ls = mind_of(chain)[0], [k for k in kinds if k not in before], None
    for kind in kinds:
        if Ls is None or setting == "best piece":                # a piece that was chosen in hindsight is chosen for one kind
            if Ls:
                free(Ls)
            L = language(before, setting, lot, kind)
            Ls = lists(L, max(max(cheapest(L, k)) for k in ([kind] if setting == "best piece" else kinds)))
        c = max(cheapest(L, kind))
        r = price(L, kind, questions_of(kind), mind, Ls=Ls)
        row = {"chain": chain, "setting": setting, "before": list(before), "lot": lot, "kind": kind, "expected": c, "kept": [P.text_of(t) for t in L.kept], **r}
        with open(out, "a") as f:
            f.write(json.dumps(row) + "\n")
        say(**{k: v for k, v in row.items() if k not in ("questions", "kept", "right pairs")}, first=row["right pairs"][:1])

    free(Ls)


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "tries":
        chain, kind, size, out = sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5]
        part = float(sys.argv[6]) if len(sys.argv) > 6 else 1.0
        ways = sys.argv[7].split(",") if len(sys.argv) > 7 else WAYS
        at = int(sys.argv[8]) if len(sys.argv) > 8 else 0        # which of the smallest stuck questions
        classes = programs_of(size, ways, part)
        r = {"chain": chain, "size": size, "part": part, "of": {w: 0 if c is None else len(c[1]) for w, c in classes.items()}, **run_tries(chain, kind, pile(kind)[at], classes)}
        json.dump(r, open(out, "w"))
        say(**{k: v if not isinstance(v, dict) or "answered" not in v else {**v, "answered": v["answered"][:12], "n": len(v["answered"])} for k, v in r.items()})
    if what == "arms":
        chain, before, setting, lot, out = sys.argv[2], [x for x in sys.argv[3].split("+") if x != "nothing"], sys.argv[4], int(sys.argv[5]), sys.argv[6]
        arms(chain, before, setting, lot, out, sys.argv[7].split(",") if len(sys.argv) > 7 else KINDS)
