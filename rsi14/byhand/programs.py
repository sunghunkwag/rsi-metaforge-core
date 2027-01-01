"""Programs of the language of changes, from cheap to dear (byhand/programs.c), and what their symbols cost.

Costs are counted in quarters of a bit. At birth every symbol costs the same everywhere. ``learnt`` is the rule with which the system learns its tongue (rsi11/tongue.py), in the symbols of this language: it makes new symbols with open
places out of pairs that stood together in programs that were found before, if that shortens the record, and reads the costs off it. ``opened`` keeps a found program as a symbol whose part that holds F is open.
"""
from __future__ import annotations

import ctypes
import functools
import hashlib
import math
import os
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
BASE = ["z", "s", "h", "w", "v", "0", "1", "2", "pi", "neg", "inv", "sq", "sqrt", "exp", "log", "sin", "cos", "tanh", "asin", "f", "+", "-", "*", "/", "lim", "until", "for", "from"]
ARITY = [0] * 9 + [1] * 11 + [2] * 4 + [1, 2, 2, 2]
NBASE, FINE = len(BASE), 4
ID = {s: k for k, s in enumerate(BASE)}
WAY = {"once": 0, "lim": 1, "until": 2, "for": 3, "from": 4}
node_t = np.dtype([("sym", "i4"), ("kid", "i4", 3), ("inner", "i4"), ("has", "i4")])
program_t = np.dtype([("total", "i4"), ("way", "i4"), ("start", "i4"), ("body", "i4"), ("print", "u8")])
kept_t = np.dtype([("n", "i4"), ("root", "i4"), ("op", "i4", 24), ("a", "i4", 24), ("b", "i4", 24), ("open", "i4")])
_LIB = None


def lib():
    global _LIB
    if _LIB is None:
        src = HERE / "programs.c"
        out = Path(os.environ.get("RSI14_BUILD_DIR", HERE.parent / "core" / "_build"))
        out.mkdir(parents=True, exist_ok=True)
        so = out / f"libprograms_{hashlib.sha256(src.read_bytes()).hexdigest()[:16]}.so"
        if not so.exists():
            tmp = out / f"libprograms.{os.getpid()}.tmp"
            subprocess.run(["gcc", "-O3", "-march=native", "-fno-math-errno", "-shared", "-fPIC", "-o", str(tmp), str(src), "-lm"], check=True)
            os.replace(tmp, so)
        _LIB = ctypes.CDLL(str(so))
        for f, r in (("bag_new", ctypes.c_void_p), ("bag_size", ctypes.c_long), ("bag_nodes", ctypes.c_void_p), ("bag_values", ctypes.c_void_p), ("programs_of", ctypes.c_long), ("print_of_written", ctypes.c_uint64), ("spell", ctypes.c_int), ("count_next", ctypes.c_long)):
            getattr(_LIB, f).restype = r
    return _LIB


# ---------------------------------------------------------------- trees: ("+", ("z",), ("f", ("z",))); an open place: ("_", k)
def parse(text: str) -> tuple:
    words, at = text.split(), [0]

    def go():
        t = words[at[0]]
        at[0] += 1
        return (t, *(go() for _ in range(ARITY[ID[t]])))
    out = go()
    assert at[0] == len(words), text
    return out


def text_of(t: tuple) -> str:
    return f"_{t[1]}" if t[0] == "_" else " ".join([t[0], *(text_of(k) for k in t[1:])])


def size(t: tuple) -> int:
    return 1 + sum(size(k) for k in t[1:] if isinstance(k, tuple))


def holes(t: tuple) -> int:
    return 1 + t[1] if t[0] == "_" else max([0, *(holes(k) for k in t[1:])])


WAYS = ("lim", "until", "for", "from")
TOP, TWINS = "top", ("+", "*")
OWN, KIND, SPREAD = 4.0, 6.0, 0.5                                # rsi11/tongue.py
MOSTOPEN, MOSTOPS = 3, 14


def whole(way: str, start: str, body: str) -> tuple:
    """A program as one tree, its way of running on top."""
    return parse(body) if way == "once" else (way, parse(body)) if way == "lim" else (way, parse(start), parse(body))


def fits(parent, symbol) -> bool:
    """A way of running stands on top and nowhere else."""
    return parent == TOP or symbol not in WAYS


class Language:
    """Symbols (the base ones and those kept: trees with open places) and what they cost, in bits. cost: {(parent, place): {symbol: bits}}; none: all alike."""

    def __init__(self, kept=(), cost: dict | None = None, name: str = ""):
        self.kept, self.name = list(kept), name
        self.names = BASE + [f"K{k}" for k in range(len(self.kept))]
        self.nsym = len(self.names)
        self.arity = ARITY + [holes(t) for t in self.kept]
        self.cost = cost or {(p, k): {s: math.log2(sum(fits(p, x) for x in self.names)) for s in self.names if fits(p, s)}
                             for p in [TOP, *self.names] for k in range(1 if p == TOP else self.arity[self.names.index(p)])}
        C = np.full((1 + 3 * self.nsym, self.nsym), 10 ** 6, np.int32)
        for (p, k), row in self.cost.items():
            at = 0 if p == TOP else 1 + 3 * self.names.index(p) + k
            for s, v in row.items():
                C[at, self.names.index(s)] = max(1, round(FINE * v))
            if p in TWINS:
                C[at + 1] = C[at]
        self.C = C

    def bag(self, most: int, cap: int = 3_000_000, leaves: str = "z s h w v") -> "Bag":
        """leaves: which values that are no numbers can be named (a way of running gives a meaning only to some)"""
        return Bag(self, most, cap, leaves)

    def price(self, tree: tuple) -> int:
        """What it costs to write a tree of base symbols, with the kept symbols where they help; in quarters of a bit."""
        def match(pattern, t, got):
            if pattern[0] == "_":
                got[pattern[1]] = t
                return [got]
            if pattern[0] != t[0]:
                return []
            ways = [[]]
            kids = [t[1:]] + ([t[1:][::-1]] if t[0] in TWINS else [])
            out = []
            for k in kids:
                ways = [dict(got)]
                for a, b in zip(pattern[1:], k):
                    ways = [w for g in ways for w in match(a, b, dict(g))]
                out += ways
            return out

        @functools.lru_cache(None)
        def go(t, at) -> float:
            best = math.inf
            for s, name in enumerate(self.names):
                c = int(self.C[at, s])
                if c >= 10 ** 6:
                    continue
                forms = [dict(enumerate(k)) for k in ([t[1:]] + ([t[1:][::-1]] if t[0] in TWINS else []))] if name == t[0] else match(self.kept[s - NBASE], t, {}) if s >= NBASE else []
                for g in forms:
                    best = min(best, c + sum(go(g[k], 1 + 3 * s + k) for k in range(self.arity[s])))
            return best
        return go(tree, 0)


# ---------------------------------------------------------------- what the system learns from programs that were found: the rule of rsi11/tongue.py (``learn``) in the symbols of this language
def _ops(t: tuple) -> int:
    return 0 if t[0] == "_" else (1 if len(t) > 1 else 0) + sum(_ops(k) for k in t[1:])


def _ordered(t: tuple) -> tuple:
    kids = [_ordered(k) for k in t[1:]]
    if t[0] in TWINS:
        kids.sort(key=lambda k: (len(k) == 1, -size(k), repr(k)))
    return (t[0], *kids)


def _count(trees) -> Counter:
    out = Counter()

    def go(t, parent, place):
        out[parent, 0 if parent in TWINS else place, t[0]] += 1
        for i, k in enumerate(t[1:]):
            go(k, t[0], i)
    for t in trees:
        go(t, TOP, 0)
    return out


def _kinds(kept) -> dict:
    """A place of a kept symbol is, in the end, a place of the base symbol that it belongs to."""
    out = {(p, k): (p, 0 if p in TWINS else k) for p, a in zip(BASE, ARITY) for k in range(a)}
    out[TOP, 0] = (TOP, 0)

    def go(t, name, parent, place):
        if t[0] == "_":
            out[name, t[1]] = (parent, 0 if parent in TWINS else place)
        for i, k in enumerate(t[1:] if t[0] != "_" else ()):
            go(k, name, t[0], i)
    for j, t in enumerate(kept):
        go(t, f"K{j}", None, 0)
    return out


def _levels(counts: Counter, kind: dict):
    rows, kin, common = defaultdict(Counter), defaultdict(Counter), Counter()
    for (p, k, s), n in counts.items():
        rows[p, k][s] += n
    for place, row in rows.items():
        for s, n in row.items():
            kin[kind[place]][s] += n if place == kind[place] else 1
    for row in kin.values():
        for s in row:
            common[s] += 1
    return rows, kin, common


def record_length(counts: Counter, kind: dict, nsym: int) -> float:
    rows, kin, common = _levels(counts, kind)
    a, N, g = SPREAD * nsym, sum(common.values()), math.lgamma
    nats, share = g(a + N) - g(a) - sum(g(SPREAD + n) - g(SPREAD) for n in common.values()), {}
    for k, row in kin.items():
        n = sum(row.values())
        nats += g(KIND + n) - g(KIND)
        for s, m in row.items():
            q = KIND * (common[s] + SPREAD) / (N + a)
            nats -= g(q + m) - g(q)
            share[k, s] = (m + q) / (n + KIND)
    for place, row in rows.items():
        if place != kind[place]:
            n = sum(row.values())
            nats += g(OWN + n) - g(OWN)
            for s, m in row.items():
                q = OWN * share[kind[place], s]
                nats -= g(q + m) - g(q)
    return nats / math.log(2)


def _renumber(t: tuple) -> tuple:
    n = [0]

    def go(t):
        if t[0] == "_":
            n[0] += 1
            return ("_", n[0] - 1)
        return (t[0], *(go(k) for k in t[1:]))
    return go(t)


def _fill(t: tuple, kids) -> tuple:
    return kids[t[1]] if t[0] == "_" else (t[0], *(_fill(k, kids) for k in t[1:]))


def _join(t: tuple, p, place: int, c, new) -> tuple:
    kids = [_join(k, p, place, c, new) for k in t[1:]]
    if t[0] == p:
        if p in TWINS:
            i = next((i for i in (0, 1) if kids[i][0] == c), None)
            if i is not None:
                return (new, *kids[i][1:], kids[1 - i])
        elif kids[place][0] == c:
            return (new, *kids[:place], *kids[place][1:], *kids[place + 1:])
    return (t[0], *kids)


def learnt(found, copies: int = 3, kept=(), join: bool = True) -> Language:
    """What the tongue of the system makes of programs that were found (each `copies` times in the record): a pair of symbols that shortens the record by more than it takes to define it becomes a symbol with open places, and again; then
    the costs are read off. kept: symbols that are there already. join: may new ones be made?"""
    kept, trees = list(kept), [_ordered(t) for t in found for _ in range(copies)]
    of = lambda name: kept[int(name[1:])] if name[0] == "K" else (name, *(("_", i) for i in range(ARITY[ID[name]])))
    for j, body in enumerate(kept):                              # what was found is written with them
        trees = [_written(t, body, f"K{j}") for t in trees]
    counts = _count(trees)
    length, told = record_length(counts, _kinds(kept), NBASE + len(kept)), 0.0
    while join and len(kept) < 20:
        n, best = NBASE + len(kept), None
        for (p, place, c), m in sorted(counts.items(), key=lambda o: (-o[1], str(o[0])))[:60]:
            if m < 2 or p == TOP or p in WAYS:
                continue
            bp, bc = of(p), of(c)
            kids = [("_", 0)] * holes(bp)
            kids[place] = bc
            body = _renumber(_fill(bp, kids))
            if not 1 <= holes(body) <= MOSTOPEN or _ops(body) > MOSTOPS:
                continue
            new = [_join(t, p, place, c, f"K{len(kept)}") for t in trees]
            cn = _count(new)
            z = record_length(cn, _kinds(kept + [body]), n + 1) + told + 2 * math.log2(n) + 1
            if best is None or z < best[0]:
                best = (z, body, new, cn)
        if best is None or best[0] >= length:
            break
        told += 2 * math.log2(n) + 1
        kept.append(best[1])
        length, trees, counts = best[0], best[2], best[3]
    names, kind = BASE + [f"K{k}" for k in range(len(kept))], _kinds(kept)
    rows, kin, common = _levels(counts, kind)
    N, a, cost = sum(common.values()), SPREAD * len(names), {}
    base = {s: (common[s] + SPREAD) / (N + a) for s in names}
    share = {k: {s: (row[s] + KIND * base[s]) / (sum(row.values()) + KIND) for s in names} for k, row in kin.items()}
    for place, k in kind.items():
        up, row = share.get(k, base), rows.get(place, Counter())
        t = sum(row.values())
        q = {s: up[s] if place == k else (row[s] + OWN * up[s]) / (t + OWN) for s in names if fits(place[0], s)}
        z = sum(q.values())
        cost[place] = {s: -math.log2(v / z) for s, v in q.items()}
    for p in TWINS:
        cost.pop((p, 1), None)
    return Language(kept, cost)


def _written(t: tuple, body: tuple, name: str) -> tuple:
    def match(p, t, got):
        if p[0] == "_":
            got[p[1]] = t
            return True
        if p[0] != t[0]:
            return False
        for kids in ([t[1:]] + ([t[1:][::-1]] if t[0] in TWINS else [])):
            g = dict(got)
            if all(match(a, b, g) for a, b in zip(p[1:], kids)):
                got.update(g)
                return True
        return False
    t, got = (t[0], *(_written(k, body, name) for k in t[1:])), {}
    return (name, *(got[i] for i in range(holes(body)))) if match(body, t, got) else t


def opened(t: tuple) -> list:
    """A found program as symbols with an open place: its body with the smallest parts that hold F taken out."""
    body = t[-1] if t[0] in WAYS else t

    def go(t):
        return ("_", 0) if t[0] == "f" else (t[0], *(go(k) for k in t[1:]))
    out = _renumber(go(body))
    return [out] if 1 <= holes(out) <= MOSTOPEN and size(out) > 1 and out[0] != "_" else []


def pieces(t: tuple) -> list:
    """Every connected piece of a found program that could be kept as a symbol: one to three open places, more than one symbol, no way of running in it."""
    def cuts(t):
        """The pieces that have this symbol on top, the open places not numbered."""
        out = [(t[0],)]
        for k in t[1:]:
            out = [o + (x,) for o in out for x in [("_", 0)] + cuts(k)]
        return out

    def parts(t):
        return [t] + [x for k in t[1:] for x in parts(k)]
    out = []
    for k in parts(t):
        if k[0] in WAYS:
            continue
        for c in cuts(k):
            c = _renumber(c)
            if 1 <= holes(c) <= MOSTOPEN and size(c) - holes(c) > 1 and c not in out:
                out.append(c)
    return out


class Bag:
    """All functions whose inner cost is at most `most` quarter bits."""

    def __init__(self, L: Language, most: int, cap: int, leaves: str):
        self.L, n, C = L, L.nsym, L.C.copy()
        for k in "z s h w v".split():
            if k not in leaves.split():
                C[:, ID[k]] = 10 ** 6
        K = np.zeros(max(1, len(L.kept)), kept_t)
        for z, t in zip(K, L.kept):
            def go(u):
                kids = [go(k) for k in u[1:]] if u[0] != "_" else []
                i = int(z["n"])
                z["op"][i], z["a"][i], z["b"][i], z["n"] = (-1 - u[1] if u[0] == "_" else ID[u[0]]), kids[0] if kids else 0, kids[1] if len(kids) > 1 else 0, i + 1
                return i
            z["root"] = go(t)
            z["open"] = holes(t)
        A = np.array(L.arity, np.int32)
        self.at = ctypes.c_void_p(lib().bag_new(ctypes.c_int(n), C.ctypes.data_as(ctypes.c_void_p), A.ctypes.data_as(ctypes.c_void_p), K.ctypes.data_as(ctypes.c_void_p), ctypes.c_long(cap), ctypes.c_int(most)))
        m = lib().bag_size(self.at)
        self.full, self.n, self.done = m < 0, abs(m), int(lib().bag_done(self.at))

    def count_next(self, inner: int, way: str, cap: int = 60_000_000) -> tuple:
        v = ctypes.c_long(0)
        n = lib().count_next(self.at, ctypes.c_int(inner), ctypes.c_int(WAY[way]), ctypes.c_long(cap), ctypes.byref(v))
        return n, v.value

    def programs(self, most: int, with_v: bool = True, cap: int = 10_000_000, ways=tuple(WAY)) -> np.ndarray:
        out, lack = np.zeros(cap, program_t), ctypes.c_long(0)
        n = lib().programs_of(self.at, ctypes.c_int(most), ctypes.c_int(with_v), ctypes.c_int(sum(1 << WAY[w] for w in ways)), out.ctypes.data_as(ctypes.c_void_p), ctypes.c_long(cap), ctypes.byref(lack))
        self.lack = bool(lack.value)
        return out[:n].copy()

    def print_of(self, way: str, start: str, body: str) -> int:
        code = [np.array([ID[w] for w in t.split()], np.int32) for t in (start or "0", body)]
        return int(lib().print_of_written(self.at, ctypes.c_int(WAY[way]), *(c.ctypes.data_as(ctypes.c_void_p) for c in code)))

    def turns_round(self, X: np.ndarray) -> np.ndarray:
        """Which of the programs run until F(z) = w?"""
        X, out = np.ascontiguousarray(X), np.zeros(len(X), np.int8)
        lib().turns_round(self.at, X.ctypes.data_as(ctypes.c_void_p), ctypes.c_long(len(X)), out.ctypes.data_as(ctypes.c_void_p))
        return out.astype(bool)

    def names_v(self, p) -> bool:
        """Does the program (way, start, body) name a second variable? Running from v to w does."""
        if not hasattr(self, "has"):
            lib().bag_nodes.restype = ctypes.POINTER(ctypes.c_int)
            self.has = np.ctypeslib.as_array(lib().bag_nodes(self.at), (self.n, 6))[:, 5]
        return p[0] == 4 or bool((self.has[p[2]] | (self.has[p[1]] if p[0] > 1 else 0)) & 16)

    def spell(self, node: int) -> tuple:
        """(operations, their arguments, the last one) in base symbols."""
        op, a, b, root = (np.zeros(32, np.int32) for _ in range(4))
        n = lib().spell(self.at, ctypes.c_int(int(node)), *(x.ctypes.data_as(ctypes.c_void_p) for x in (op, a, b)), ctypes.c_int(32), root.ctypes.data_as(ctypes.c_void_p))
        return (op[:n], a[:n], b[:n], int(root[0])) if n > 0 else None

    def text(self, p) -> str:
        def say(node):
            s = self.spell(node)
            if s is None:
                return "(too long)"
            op, a, b, root = s

            def go(i):
                return " ".join([BASE[op[i]], *(go(k) for k in ((a[i],) if ARITY[op[i]] == 1 else (a[i], b[i]) if ARITY[op[i]] == 2 else ()))])
            return go(root)
        way = [k for k, v in WAY.items() if v == p["way"]][0]
        return f"{way} {say(p['start']) + ' ; ' if p['way'] > 1 else ''}{say(p['body'])}"

    def free(self):
        lib().bag_free(self.at)
