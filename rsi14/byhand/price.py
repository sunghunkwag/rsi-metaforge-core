"""What does the system's own search pay to find a change? byhand/PROTOCOL.md says what is measured and how it is decided; core/price.c makes the tries.

python -m rsi14.byhand.price tries CHAIN KIND SIZE OUT.json [PART OF]     every program of SIZE symbols, or a PART of them by lot, as an act on one stuck question of the kind
python -m rsi14.byhand.price symbols CHAIN KIND OUT.json                  programs as symbols on the answer to what the right act makes
python -m rsi14.byhand.price arms OUT.json                                the prices with and without the changes before, in every setting
"""
from __future__ import annotations

import ctypes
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
# what opens the kinds by hand, in every spelling that is another function: a program of the search is right if it is one of these or is found to be right
ACTS = {"level": [("until", s, b) for s in ("1", "2", "pi", "w") for b in ("+ z - w f z", "/ * z w f z")],
        "course": [("lim", "", "/ - f h v h"), ("lim", "", "/ - f h f 0 h")],
        "total": [("lim", "", "/ f + v h h"), ("lim", "", "/ - f + w h f w h")]}
SYMBOLS = {"level": ACTS["level"], "course": [("for", "v", "+ z * h f z")], "total": [("from", "0", "+ z * h f s")]}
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
