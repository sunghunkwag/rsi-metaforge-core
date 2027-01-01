"""What does the system's own search pay to find a change? byhand/PROTOCOL.md says what is measured and how it is decided; core/price.c makes the tries.

python -m rsi14.byhand.price tries CHAIN KIND SIZE OUT.json [PART OF]     every program of SIZE symbols, or a PART of them by lot, as an act on one stuck question of the kind
python -m rsi14.byhand.price arms CHAIN BEFORE SETTING LOT OUT.jsonl [KINDS] [SEED]      the prices of the kinds that are still shut after those of BEFORE (nothing, or kinds joined by +) were opened
"""
from __future__ import annotations

import ctypes
import functools
import itertools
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
    if setting == "two pieces" and trees:
        return P.Language(list(two_pieces(trees, kind)[2]))
    return best_piece(trees, kind) if setting == "best piece" and trees else kept_in(trees, setting)


def best_piece(trees: list, kind: str) -> "P.Language":
    """Chosen in hindsight: the one piece of what was found before that makes this kind cheapest, as the only new symbol. Of those that make it equally cheap the smallest."""
    all_ = sorted({x for t in trees for x in P.pieces(t)}, key=lambda x: (P.size(x), P.text_of(x)))
    return min((P.Language([x]) for x in all_), key=lambda L: max(cheapest(L, kind)))


def two_pieces(trees: list, kind: str) -> tuple:
    """Chosen in hindsight: the two pieces of what was found before that make this kind cheapest, as the only new symbols: (what its act costs then, and its symbol, in bits; the pieces). The dearer of the two as cheap as possible, then both together.
    A pair is two programs, and one piece shortens but one of them."""
    all_ = sorted({x for t in trees for x in P.pieces(t)}, key=lambda x: (P.size(x), P.text_of(x)))
    best = None
    for c in itertools.combinations(all_, min(2, len(all_))):
        a, b = cheapest(P.Language(list(c)), kind)
        if best is None or (max(a, b), a + b) < best[0]:
            best = (max(a, b), a + b), a / 4, b / 4, c
    return best[1:]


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


SAMPLE = {"level": {"lim": 1500, "until": 1000, "for": 100, "from": 60}, "total": {"lim": 1500, "until": 1000, "for": 100, "from": 60}, "course": {"lim": 700, "until": 200, "for": 16, "from": 10}}      # programs by lot that are really tried as acts, on every question, from each of the two classes
ASKED = {"level": 8, "total": 8, "course": 8}                    # questions of the kind, by lot from the 24 smallest: the same in all arms


def questions_of(kind: str) -> list:
    """By lot, of the 24 smallest stuck ones, from those on which at least half of the forms of the right pair are found with the purse of one try (byhand/forms.py)."""
    good = [int(k) for k, v in json.load(open(RESULTS / "price_forms.json"))["questions"][kind].items() if v >= 0.5]
    return [good[z] for z in np.random.default_rng([1414, KINDS.index(kind)]).permutation(len(good))[:ASKED[kind]]]


def orders(case: str, n: int, N: int, acts, wrong, on, mine) -> tuple:
    """(A, S): units until the right pair is met, in the mean over the lot among programs of equal cost. A: at every cost first the new acts, then the symbols of that cost on everything that was answered. S: the other way round.

    case: "waits": the right acts are cheaper than the cost c of the pair, and their symbols cost c; "met": the acts cost c, their symbols less, or an act is its own symbol; "both" cost c. n: how many such pairs; N: how many programs cost c.
    acts: units of all acts cheaper than c, and of all that cost c. wrong: how many of each are answered and wrong. on[i]: units of all symbols cheaper than c, and of all that cost c, on one wrong answer to an act of class i. mine: the same on
    the answer to a right act."""
    (U, V), (Wlo, Wat), (Llo, Lat), (Hlo, Hat), (mlo, mat) = acts, wrong, on[0], on[1], mine
    g, f = 1 / (n + 1), (N + 1) / (n + 1) / max(1, N)            # where the first of n right ones stands among the others, when the lot orders them
    if case == "waits":
        right = n * (mlo + g * mat)
        return U + V + Wlo * (Llo + g * Lat) + Wat * (Hlo + g * Hat) + right, U + Wlo * (Llo + g * Lat) + right
    if case == "met":
        return U + f * V + Wlo * Llo + f * Wat * Hlo + mlo, U + f * V + Wlo * (Llo + Lat) + f * Wat * (Hlo + Hat) + mlo
    return U + V + Wlo * (Llo + g * Lat) + Wat * (Hlo + g * Hat) + n * (mlo + g * mat), U + f * V + Wlo * (Llo + Lat) + f * Wat * (Hlo + Hat) + mlo + mat / 2


def price(L, kind: str, questions, chain_mind, nans: int = 12, nsym: int = 150, seed: int = 1, Ls: dict | None = None) -> dict:
    """Units that the search pays until it has the right pair (``orders``), question by question: the cheaper of the two orders. The programs that are cheaper than the right pair and those that cost the same are two classes, and each is tried by lot by
    itself, as acts and as symbols: short programs are answered far more often than long ones."""
    t0, rng = time.time(), np.random.default_rng(seed)
    Ls = Ls or lists(L, max(cheapest(L, kind)))
    _G.update(lists=Ls, mind=chain_mind, vars={k: variables(k) for k in questions})
    pairs = right_ones(L, Ls, kind)
    last = min(max(a[2], b[2]) for a, b in pairs)
    pairs = [(a, b) for a, b in pairs if max(a[2], b[2]) == last]
    acts, own = {a[:2] for a, _ in pairs}, kind == "level"
    lack = [w for w, (_, _, upto) in Ls.items() if upto < last]
    size = [{w: int((X["total"] < last).sum()) for w, (_, X, _) in Ls.items()}, {w: int((X["total"] == last).sum()) for w, (_, X, _) in Ls.items()}]      # the lists are sorted: what stands behind the right pair is never tried
    first = [{w: 0 for w in Ls}, size[0]]                        # where each class begins
    waits, met = [p for p in pairs if not own and p[0][2] < last], [p for p in pairs if own or p[1][2] < last]
    case, mine_ = ("waits", waits) if waits else ("met", met) if met else ("both", pairs)
    out = {"cost": last, "right pairs": [(a[2], b[2], Ls[a[0]][0].text(Ls[a[0]][1][a[1]]), Ls[b[0]][0].text(Ls[b[0]][1][b[1]])) for a, b in pairs], "case": case, "below": size[0], "at": size[1], "whole": not lack}
    draw = lambda c, n: {w: first[c][w] + np.sort(rng.permutation(size[c][w])[:n if isinstance(n, int) else n[w]]) for w in Ls if size[c][w]}
    total = lambda c, per: float(sum(size[c][w] * v for w, v in per.items()))
    with C.mp.get_context("fork").Pool(C.cores()) as pool:
        per = {}
        for k in questions:
            jobs = [(c, (w, rows[a:a + 10], k, seed)) for c in (0, 1) for w, rows in draw(c, SAMPLE[kind]).items() for a in range(0, len(rows), 10)]
            jobs = [jobs[z] for z in rng.permutation(len(jobs))]
            got, answered = [{}, {}], [{}, {}]
            for (c, (w, *_)), (_, a, b) in zip(jobs, pool.imap(_acts, [j for _, j in jobs], chunksize=1)):
                got[c].setdefault(w, []).extend(a)
                answered[c].setdefault(w, []).extend(x for x in b if x[:2] not in acts)
            units = [{w: float(np.mean([g[1] for g in v])) for w, v in got[c].items()} for c in (0, 1)]                     # units a program, answered a program
            often = [{w: len(answered[c][w]) / len(v) for w, v in got[c].items()} for c in (0, 1)]
            rows = [draw(c, nsym) for c in (0, 1)]
            both = {w: np.concatenate([r[w] for r in rows if w in r]) for w in Ls if any(w in r for r in rows)}
            some = []
            for c in (0, 1):
                wrong = [(c, x, often[c][w] * size[c][w] / len(v)) for w, v in answered[c].items() for x in v]
                some += [wrong[z] for z in rng.permutation(len(wrong))[:nans]]
            split = lambda u: [total(c, {w: float(u[w][both[w] >= size[0][w]].mean() if c else u[w][both[w] < size[0][w]].mean()) for w in rows[c]}) for c in (0, 1)]
            mine = (0.0, 0.0)
            if not own:                                          # the symbols on the right act itself
                a = mine_[0][0]
                some.append((2, (a[0], a[1], W.law("curated", int(k)).d - 1, enter()["rows"][k]["solve"][0]), 1.0))
            tried, fitted, right = [[], []], 0, None
            for (c, _, weight), (_, u, ok) in zip(some, pool.map(_symbols, [(x, k, seed, both) for _, x, _ in some], chunksize=1)):
                if u is None:
                    continue
                if c == 2:
                    right = split(u)
                else:
                    tried[c].append((weight, split(u)))
                    fitted += len(ok)
            mean = lambda v: [float(np.average([x[1][z] for x in v], weights=[x[0] for x in v])) for z in (0, 1)]
            on = [mean(tried[c] or tried[1 - c]) if any(tried) else (right or [0.0, 0.0]) for c in (0, 1)]                   # a class of which nothing was answered: as the other one
            if not own:
                mine = right or on[0]
            U, wrong = [total(c, units[c]) for c in (0, 1)], [total(c, often[c]) for c in (0, 1)]
            A, S = orders(case, len(mine_), sum(size[1].values()), U, wrong, on, mine)
            per[int(k)] = {"price": min(A, S), "acts first": A, "symbols first": S, "units of the acts": U, "wrong answered": wrong, "symbols on one": on, "symbols on the right one": list(mine), "units a program": units, "answered a program": often,
                           "programs tried": [sum(len(v) for v in got[c].values()) for c in (0, 1)], "answers tried": [len(v) for v in tried], "symbols that fitted": fitted}
    return {**out, "price": float(np.median([v["price"] for v in per.values()])), "questions": per, "seconds": round(time.time() - t0)}


def free(Ls: dict) -> None:
    for bag, _, _ in Ls.values():
        bag.free()


def arms(chain: str, before, setting: str, lot: int, out: str, kinds=KINDS, seed: int = 1) -> None:
    """The prices of the kinds that are not open yet, after those of `before`."""
    enter()
    mind, kinds, Ls, hindsight = mind_of(chain)[0], [k for k in kinds if k not in before], None, setting in ("best piece", "two pieces")
    for kind in kinds:
        if Ls is None or hindsight:                              # a piece that was chosen in hindsight is chosen for one kind
            if Ls:
                free(Ls)
            L = language(before, setting, lot, kind)
            Ls = lists(L, max(max(cheapest(L, k)) for k in ([kind] if hindsight else kinds)))
        c = max(cheapest(L, kind))
        r = price(L, kind, questions_of(kind), mind, seed=seed, Ls=Ls)
        row = {"chain": chain, "setting": setting, "before": list(before), "lot": lot, "kind": kind, "seed": seed, "expected": c, "kept": [P.text_of(t) for t in L.kept], **r}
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
        arms(chain, before, setting, lot, out, sys.argv[7].split(",") if len(sys.argv) > 7 else KINDS, int(sys.argv[8]) if len(sys.argv) > 8 else 1)
