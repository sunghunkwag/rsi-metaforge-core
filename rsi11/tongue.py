"""The tongue: what the system can say and how readily it says it. This is what improves itself.

A tongue is a list of *concepts* and a table of costs. A concept is an operation with up to four open places, put together from
elementary operations. The cost of a symbol in a place of another is the number of bits needed to name it there.

A tongue is learnt from nothing but the expressions that the system itself found to be laws (``learn``): they are written in
elementary symbols; the pair of a symbol and what stands in one of its places that shortens the whole record most becomes a new
symbol, if it saves more than it costs to define it; and again, until nothing is saved. So a concept can be made of concepts.
Then the costs are read off the shortened record.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from math import lgamma, log, log2

import numpy as np

from rsi11 import engine as E

LN2 = log(2.0)
TOP = "top"
LEAF = ("x", "w")                            # a variable; a word
TWINS = (E.ADD, E.MUL)                       # their two places are one kind of place


class Tongue:
    def __init__(self):
        self.bodies = []                     # concept k (symbol NPRIM + k): a tree of elementary symbols with ("hole", i)
        self.cost = {}                       # (parent, place) -> {symbol: bits}; missing ones cost `rare`
        self.default = {}                    # symbol -> bits, where the place has not been seen
        self.repeat = {}                     # number of variables -> chance that a variable that is named was named before
        self.word = {}                       # kind of place -> chance that what is named there is a word, where there are words
        self.rare = 30.0
        self.kinds = {}
        self.kind = "birth"

    # ------------------------------------------------------------ what it consists of
    @property
    def nsym(self) -> int:
        return E.NPRIM + len(self.bodies)

    def arity(self, k: int) -> int:
        return E.ARITY[k] if k < E.NPRIM else holes(self.bodies[k - E.NPRIM])

    def bits(self, parent, place: int, sym: int) -> float:
        if parent in TWINS:
            place = 0
        row = self.cost.get((parent, place))
        if row is None:
            return self.default.get(sym, self.rare)
        return row.get(sym, self.rare)

    def expand(self, tree: tuple) -> tuple:
        """The same expression in elementary symbols."""
        if tree[0] in ("x", "w", "hole", "number"):
            return tree
        if tree[0] == "line":
            return (*tree[:3], self.expand(tree[3]))
        kids = tuple(self.expand(t) for t in tree[1:])
        return (tree[0], *kids) if tree[0] < E.NPRIM else fill(self.bodies[tree[0] - E.NPRIM], kids)

    # ------------------------------------------------------------ for the search
    def compiled(self, d: int, words: int = 0) -> np.ndarray:
        """The tongue as the search reads it, for a table of d variables and some words; costs in half bits. Where there are no words,
        what would have been said with them is said otherwise."""
        T = np.zeros(1, dtype=E.tongue_t)
        n = self.nsym
        if n > E.MAXS:
            raise ValueError("too many symbols")
        T["nsym"] = n
        for k in range(n):
            T["arity"][0, k] = self.arity(k)
        for k, body in enumerate(self.bodies):
            prog = program(body)
            T["ni"][0, E.NPRIM + k] = len(prog)
            for i, (op, a, b) in enumerate(prog):
                T["op"][0, E.NPRIM + k, i], T["a"][0, E.NPRIM + k, i], T["b"][0, E.NPRIM + k, i] = op, a, b
        for p in range(n):
            for s in range(self.arity(p)):
                self._row(T["cost"][0, p, s], p, s, n, words)
        self._row(T["cost"][0, n, 0], TOP, 0, n, words)
        # naming a variable: which one, and whether it is one that was named before
        q = self.repeat.get(min(d, 4))
        which = lgamma(d + 1) / LN2 / d if q is not None else log2(d)
        new = which + (-log2(1 - q) if q is not None else 0.0)
        old = -log2(q) + log2((d + 1) / 2) if q is not None else new
        T["var_cost"] = int(round(2 * new))
        T["word_cost"] = int(round(2 * log2(words))) if words else 0
        T["again"] = int(max(0, round(2 * (old - new))))
        return T

    def _row(self, out, parent, place, n, words):
        b = [self.bits(parent, place, c) for c in range(n)]
        if words:
            q = self.word.get(self.kinds.get((parent, place)), 0.5)
            b[E.VAR], b[E.WORD] = b[E.VAR] - log2(1 - q), b[E.VAR] - log2(q)
        for c in range(n):
            out[c] = int(min(E.MAXC, max(1, round(2 * b[c]))))
        if not words:
            out[E.WORD] = 0


def birth() -> Tongue:
    """Every symbol as likely as every other, everywhere."""
    t = Tongue()
    t.default = {k: log2(E.NPRIM - 1) for k in range(E.NPRIM)}   # all but the word, which shares the chance of the variable
    return t


# ---------------------------------------------------------------- trees with open places

def holes(body: tuple) -> int:
    if body[0] == "hole":
        return 1
    return 0 if body[0] in LEAF else sum(holes(t) for t in body[1:])


def operations(body: tuple) -> int:
    return 0 if body[0] in ("hole", *LEAF) else 1 + sum(operations(t) for t in body[1:])


def fill(body: tuple, kids) -> tuple:
    if body[0] == "hole":
        return kids[body[1]]
    return (body[0], *(fill(t, kids) for t in body[1:]))


def renumber(body: tuple) -> tuple:
    n = [0]
    def go(t):
        if t[0] == "hole":
            n[0] += 1
            return ("hole", n[0] - 1)
        return (t[0], *(go(x) for x in t[1:]))
    return go(body)


def program(body: tuple) -> list:
    """The body's operations in order; arguments below the arity are the places, the others results so far."""
    k, out = holes(body), []
    def go(t):
        if t[0] == "hole":
            return t[1]
        args = [go(x) for x in t[1:]]
        out.append((t[0], args[0] if args else 0, args[1] if len(args) > 1 else 0))
        return k + len(out) - 1
    go(body)
    return out


# ---------------------------------------------------------------- what is worth remembering of a law

_PLAIN = [(1.0, (1,)), (2.0, (2,)), (3.141592653589793, (3,))]


def _plain(v: float):
    return next((t for c, t in _PLAIN if abs(v - c) < 1e-6 * c), None)


def habit(tree: tuple) -> tuple:
    """The form of a law without its free numbers: a number that only sets the scale or the origin of the whole is dropped, one that
    is 1, 2 or pi is written as such, and any other leaves the form it stood in."""
    return _tidy(_strip(tree, True, True))


def _strip(t: tuple, scale: bool, shift: bool) -> tuple:
    """`scale`: a factor here is a factor of the whole; `shift`: so is a term."""
    s = t[0]
    if s in LEAF or s in (1, 2, 3):
        return t
    if s == "number":
        return _plain(t[1]) or (1,)
    if s == "line":
        a, b, e = t[1], t[2], t[3]
        size = abs(b) / max(abs(a), 1e-300)
        if size < 1e-7 or shift:
            return e if scale or _plain(abs(a)) in (None, (1,)) else (E.MUL, _plain(abs(a)), e)
        if _plain(size):                                         # a * (e + q)
            inner = (E.ADD, e, _plain(size)) if b / a > 0 else (15, e, _plain(size))
            if not scale and abs(a + 1) < 1e-6 and b > 0:
                return (15, _plain(size), e)
            return inner if scale or _plain(abs(a)) in (None, (1,)) else (E.MUL, _plain(abs(a)), inner)
        if not scale and _plain(abs(b)):
            return (E.ADD, _plain(abs(b)), e) if a > 0 else (15, _plain(abs(b)), e)
        return e
    passes = s in (4, 5, 6, 7, 16, 17)                           # - 1/ ^2 sqrt * / hand a factor on
    return (s, *(_strip(k, scale and passes, shift and s in (4, 14, 15)) for k in t[1:]))


def _tidy(t: tuple) -> tuple:
    if t[0] in LEAF or len(t) == 1:
        return t
    k = [_tidy(x) for x in t[1:]]
    if t[0] == E.MUL and (1,) in k:
        return k[1] if k[0] == (1,) else k[0]
    if t[0] == 17 and k[1] == (1,):
        return k[0]
    if t[0] == 17 and k[0] == (1,):
        return (5, k[1])
    return (t[0], *k)


# ---------------------------------------------------------------- learning

def _order(tree: tuple) -> tuple:
    """The two places of + and * are one kind; the one that says more comes first."""
    if tree[0] in LEAF:
        return tree
    kids = [_order(t) for t in tree[1:]]
    if tree[0] in TWINS:
        kids.sort(key=lambda t: (t[0] in LEAF, -_size(t), repr(t)))
    return (tree[0], *kids)


def _size(t: tuple) -> int:
    return 1 if t[0] in LEAF else 1 + sum(_size(x) for x in t[1:])


def _pairs(tree: tuple, parent, place, out: Counter):
    s = E.VAR if tree[0] in LEAF else tree[0]                    # a word stands where a variable could stand; see ``word``
    out[(parent, 0 if parent in TWINS else place, s)] += 1
    if tree[0] not in LEAF:
        for i, t in enumerate(tree[1:]):
            _pairs(t, tree[0], i, out)


OWN, KIND, SPREAD = 4.0, 6.0, 0.5            # what a place's own habits have to outweigh: those of its kind; and theirs: the common ones


def kinds_of(bodies: list) -> dict:
    """The kind of every place: a place of a concept is, in the end, a place of the elementary operation it belongs to."""
    out = {(p, s): (p, 0 if p in TWINS else s) for p in range(E.NPRIM) for s in range(E.ARITY[p])}
    out[(TOP, 0)] = (TOP, 0)
    def walk(t, k, parent, place):
        if t[0] == "hole":
            out[(k, t[1])] = (parent, 0 if parent in TWINS else place)
        else:
            for i, x in enumerate(t[1:]):
                walk(x, k, t[0], i)
    for j, body in enumerate(bodies):
        walk(body, E.NPRIM + j, None, 0)
    return out


def _levels(counts: Counter, kind: dict):
    """The record's counts by place; by kind of place (a symbol counts once for every place of the kind that uses it, and fully where
    the place is the elementary one); and in common."""
    rows, kin, common = defaultdict(Counter), defaultdict(Counter), Counter()
    for (p, s, c), n in counts.items():
        rows[(p, s)][c] += n
    for place, row in rows.items():
        k = kind[place]
        for c, n in row.items():
            kin[k][c] += n if place == k else 1
    for k, row in kin.items():
        for c in row:
            common[c] += 1
    return rows, kin, common


def record_length(counts: Counter, kind: dict, nsym: int) -> float:
    """Bits for the whole record: every place is told by its own habits, over those of its kind, over the common ones."""
    rows, kin, common = _levels(counts, kind)
    a, N = SPREAD * nsym, sum(common.values())
    nats = lgamma(a + N) - lgamma(a) - sum(lgamma(SPREAD + n) - lgamma(SPREAD) for n in common.values())
    share = {}
    for k, row in kin.items():
        n = sum(row.values())
        nats += lgamma(KIND + n) - lgamma(KIND)
        for c, m in row.items():
            q = KIND * (common[c] + SPREAD) / (N + a)
            nats -= lgamma(q + m) - lgamma(q)
            share[(k, c)] = (m + q) / (n + KIND)
    for place, row in rows.items():
        k = kind[place]
        if place == k:
            continue
        n = sum(row.values())
        nats += lgamma(OWN + n) - lgamma(OWN)
        for c, m in row.items():
            q = OWN * share[(k, c)]
            nats -= lgamma(q + m) - lgamma(q)
    return nats / LN2


def _join(tree: tuple, p, s: int, c: int, new: int, arity_c: int) -> tuple:
    """Wherever c stands in place s of p, the two become the symbol `new`."""
    if tree[0] in LEAF:
        return tree
    kids = [_join(t, p, s, c, new, arity_c) for t in tree[1:]]
    if tree[0] == p:
        if p in TWINS:
            i = next((i for i in (0, 1) if kids[i][0] == c), None)
            if i is not None:
                return (new, *kids[i][1:], kids[1 - i])
        elif kids[s][0] == c:
            return (new, *kids[:s], *kids[s][1:], *kids[s + 1:])
    return (tree[0], *kids)


def learn(found: list, concepts: int = 60, definition: float = 1.0) -> Tongue:
    """`found`: (sentence in elementary symbols, number of variables, number of words) for every sentence that held."""
    T = Tongue()
    T.kind = "learnt"
    found = [(habit(t), d, w) for t, d, w in found]
    trees = [_order(t) for t, _, _ in found]
    if not trees:
        return birth()
    def count(ts):
        out = Counter()
        for t in ts:
            _pairs(t, TOP, 0, out)
        return out
    counts = count(trees)
    length = record_length(counts, kinds_of(T.bodies), T.nsym)
    told = 0.0                                                   # bits that the definitions took
    while len(T.bodies) < concepts:
        n = T.nsym
        options = [(m, k) for k, m in counts.items() if m >= 2 and k[0] != TOP and k[2] not in (E.VAR, E.WORD)]
        options.sort(key=lambda o: (-o[0], str(o[1])))
        best = None
        for m, (p, s, c) in options[:40]:
            body_p = T.bodies[p - E.NPRIM] if p >= E.NPRIM else (p, *(("hole", i) for i in range(E.ARITY[p])))
            body_c = T.bodies[c - E.NPRIM] if c >= E.NPRIM else (c, *(("hole", i) for i in range(E.ARITY[c])))
            kids = [("hole", 0)] * holes(body_p)
            kids[s] = body_c
            body = renumber(fill(body_p, kids))
            if not 1 <= holes(body) <= E.MAXA or operations(body) > E.MAXI:
                continue
            new = [_join(t, p, s, c, n, 0) for t in trees]
            cn = count(new)
            L = record_length(cn, kinds_of(T.bodies + [body]), n + 1) + told + definition * (2 * log2(n) + 1)
            if best is None or L < best[0]:
                best = (L, body, new, cn)
        if best is None or best[0] >= length:
            break
        told += definition * (2 * log2(n) + 1)
        T.bodies.append(best[1])
        length, trees, counts = best[0], best[2], best[3]
    # the costs
    n, kind = T.nsym, kinds_of(T.bodies)
    rows, kin, common = _levels(counts, kind)
    N, a = sum(common.values()), SPREAD * (n - 1)                # the word has no habits of its own: it shares the variable's chance
    base = {c: (common[c] + SPREAD) / (N + a) if c != E.WORD else 2.0 ** -T.rare for c in range(n)}
    share = {k: {c: (row[c] + KIND * base[c]) / (sum(row.values()) + KIND) for c in range(n)} for k, row in kin.items()}
    for place, k in kind.items():
        up, row = share.get(k, base), rows.get(place, Counter())
        t = sum(row.values())
        T.cost[place] = {c: -log2(up[c] if place == k else (row[c] + OWN * up[c]) / (t + OWN)) for c in range(n)}
    T.default = {c: -log2(base[c]) for c in range(n)}
    for size in range(1, 5):
        same, total = 1.0, 4.0
        for t, d, w in found:
            if min(d + w, 4) != size:
                continue
            m = _mentions(t)
            total += m; same += m - len(_named(t))
        T.repeat[size] = min(0.9, max(0.02, same / total))
    T.length, T.kinds = length, kind
    had, named = Counter(), Counter()                            # leaves in sentences for which there were words; and those that were words
    def leaves(t, p, s):
        if t[0] in LEAF:
            k = (p, 0 if p in TWINS else s)
            had[k] += 1; named[k] += t[0] == "w"
        else:
            for i, x in enumerate(t[1:]):
                leaves(x, t[0], i)
    for t, _, w in found:
        if w:
            leaves(t, TOP, 0)
    common = (sum(named.values()) + 2.0) / (sum(had.values()) + 4.0)
    T.word = {k: (named[k] + 4 * common) / (had[k] + 4) for k in set(kind.values())}
    return T


def _mentions(t: tuple) -> int:
    return 1 if t[0] in LEAF else sum(_mentions(x) for x in t[1:])


def _named(t: tuple) -> set:
    return {t} if t[0] in LEAF else {v for x in t[1:] for v in _named(x)}
