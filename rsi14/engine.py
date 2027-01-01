"""RSI-14 from Python: ``core/inquire.c`` (which holds ``core/wholes.c``, ``core/recall.c`` and the search of RSI-12), compiled on first use with the system's C compiler."""
from __future__ import annotations

import ctypes
import functools
import hashlib
import itertools
import json
import os
import subprocess
from pathlib import Path

import numpy as np

from rsi11 import engine as E, tongue as T

HERE = Path(__file__).resolve().parent
SOURCES = [*(HERE / "core" / f for f in ("inquire.c", "vessel.c", "wholes.c", "recall.c", "perfect.c", "change.c", "price.c")), HERE.parent / "rsi12" / "core" / "seek.c"]
PERFECT = os.environ.get("RSI14_PERFECT") == "1"                 # the core with the oracles of core/perfect.c: for rsi14/perfect/ alone
FLAGS = [*E.FLAGS, *(["-DPERFECT", "-DOPENMOST=60"] if PERFECT else [])]
_LIB = None


def _build() -> Path:
    cpu = next((line for line in open("/proc/cpuinfo") if line.startswith("flags")), "") if os.path.exists("/proc/cpuinfo") else ""
    tag = hashlib.sha256(b"".join(s.read_bytes() for s in SOURCES) + " ".join(FLAGS).encode() + cpu.encode()).hexdigest()[:16]
    out = Path(os.environ.get("RSI14_BUILD_DIR", HERE / "core" / "_build"))
    out.mkdir(parents=True, exist_ok=True)
    so = out / f"libinquire_{tag}.so"
    if not so.exists():
        tmp = out / f"libinquire_{tag}.{os.getpid()}.tmp"
        subprocess.run(["gcc", *FLAGS, "-o", str(tmp), str(SOURCES[0]), "-lm"], check=True)
        os.replace(tmp, so)
    return so


def lib():
    global _LIB
    if _LIB is None:
        _LIB = ctypes.CDLL(str(_build()))
        _LIB.inquire_sizeof.restype = ctypes.c_longlong
    return _LIB


TREE, MIND, RECORD, MAXN, MAXP, NPLACE, NSAY, NLOOK, NMENU, SAYMOST, NCLASS, NSTEP, MAXV, R, ASK, SEARCH, FORM, LOOKP = (int(lib().inquire_sizeof(k)) for k in range(18))
NSEEK = NSAY + NLOOK                                             # acts that are no rules
PARTS = MAXP + 1                                                 # what a rule leaves: G and what stands at the places
MENU = [(0, ()), (0, (0,)), (0, (1,)), (0, (2,)), (0, (3,)), (0, (0, 1)), (0, (0, 2)), (0, (0, 3)), (0, (1, 2)), (0, (1, 3)), (0, (2, 3)),
        (1, (0,)), (1, (1,)), (1, (2,)), (1, (3,)), (1, (0, 1)), (1, (0, 2)), (1, (0, 3)), (1, (1, 2)), (1, (1, 3)), (1, (2, 3)), (2, (0,)), (2, (1,)), (2, (2,)),
        (3, (0,)), (3, (1,)), (3, (2,)), (3, (3,)), (3, (0, 1)), (3, (0, 2)), (3, (0, 3)), (3, (1, 2)), (3, (1, 3)), (3, (2, 3)),
        (4, ()), (4, (0,)), (4, (1,)), (4, (2,)), (4, (3,)), (4, (0, 1)), (4, (0, 2)), (4, (0, 3)), (4, (1, 2)), (4, (1, 3)), (4, (2, 3)), (5, ())]
PLACES = ["0", "1", "2", "inf"]
CLASSES = ["1", "2", "3", "4", "5-6", "7-9", "10-14", "15-24", "25-49", "50+"]
tree_t = np.dtype([("n", "<i4"), ("root", "<i4"), ("root2", "<i4"), ("np", "<i4"), ("own", "<i4"), ("place", "<i4", MAXP), ("op", "<i4", MAXN), ("a", "<i4", MAXN), ("b", "<i4", MAXN),
                   ("on", "<i4", MAXN), ("num", "<f8", 2 * MAXN)], align=True)
_P, _I = ctypes.c_void_p, ctypes.c_int


class _Law(ctypes.Structure):
    _fields_ = [("n", _I), ("d", _I), ("root", _I), ("solve", _I), ("sense", _I), ("code", _P), ("num", _P)]


class _Store(ctypes.Structure):
    _fields_ = [("n", _I), ("mem", _P), ("at", _P), ("bits", _I), ("table", _P), ("next", _P)]


class _Mind(ctypes.Structure):
    _fields_ = [("nrules", _I), ("rule", _P), ("say", _P * (SAYMOST + 1)), ("look", _P * (LOOKP + 1)), ("npair", _I), ("pair", _P), ("nmore", _I), ("more", _P), ("rate", _P), ("doing", _P), ("patience", _P),
                ("dear", _P), ("menu", _P), ("toil", _P), ("enough", _P), ("whole", _Store * 2), ("curious", ctypes.c_double), ("nitem", _I), ("item", _P), ("itemw", _P), ("invent", ctypes.c_double), ("relates", ctypes.c_longlong), ("shake", _P)]


class _Record(ctypes.Structure):
    _fields_ = [("done", _P), ("menus", _P), ("toll", _P), ("origin", _P), ("found", _P), ("left", _P), ("mostfound", _I), ("nfound", _I), ("sent", _P), ("sent_d", _P), ("mostsent", _I), ("nsent", _I),
                ("study", _P), ("moststudy", _I), ("nstudy", _I), ("recalled", _P), ("mostrecalled", _I), ("nrecalled", _I), ("wholes", _P), ("mostwholes", ctypes.c_longlong), ("nwholes", ctypes.c_longlong),
                ("items", _P), ("mostitems", _I), ("nitems", _I), ("open", _P), ("mostopen", ctypes.c_longlong), ("nopen", ctypes.c_longlong), ("trial", _P), ("mosttrial", _I), ("ntrial", _I)]


assert tree_t.itemsize == TREE and ctypes.sizeof(_Mind) == MIND and ctypes.sizeof(_Record) == RECORD and len(MENU) == NMENU

NUMBERS = 1_000_000                                              # core/inquire.c
OPS = {"+": 2, "-": 3, "*": 4, "/": 5, "^": 6, "neg": 7, "exp": 8, "ln": 9, "sqrt": 10, "sin": 11, "cos": 12, "tan": 13, "tanh": 14, "abs": 15, "asin": 16, "acos": 17}


class Law:
    """A quantity that can be asked for. ``text``: its formula, operations behind what they are done with; a whole number is a variable, #v a number. ``solve``: (variable, sense): what is asked for is the value of
    this variable at which the formula is nothing."""

    def __init__(self, text: str, d: int, low=0.5, high=3.0, solve=(-1, 0)):
        code, num, had, st = [], [], {}, []                      # what the formula says twice is worked out once
        for w in text.split():
            if w in OPS:
                y = st.pop() if OPS[w] <= OPS["^"] else 0
                x = st.pop()
                k = (OPS[w], *(sorted((x, y)) if w in "+*" else (x, y)))
                if k not in had:
                    had[k] = len(code)
                    code.append(k)
                st.append(had[k])
            elif w[0] == "#":
                v = float(w[1:])
                if v not in num:
                    num.append(v)
                st.append(-NUMBERS - num.index(v))
            else:
                st.append(-1 - int(w))
        self.text, self.d = text, d
        self.code, self.num = np.array(code or [(0, 0, 0)], np.int32), np.repeat(np.array(num or [0.0], float), R)
        self.low, self.high = (np.array(np.broadcast_to(np.asarray(v, float), d), order="C") for v in (low, high))      # where it is asked and examined
        self.solve = tuple(solve)
        self.c = _Law(len(code), d, st[0], *self.solve, self.code.ctypes.data, self.num.ctypes.data)

    def __reduce__(self):
        return Law, (self.text, self.d, self.low, self.high, self.solve)

    def values(self, x: np.ndarray) -> np.ndarray:
        """At points (rows) of all variables."""
        x, out = np.asarray(x, float), []
        for b in range(0, len(x), R):
            z = np.ascontiguousarray(np.resize(x[b:b + R], (R, self.d)).T)
            y = np.zeros(R)
            lib().world_values(ctypes.byref(self.c), z.ctypes.data_as(_P), y.ctypes.data_as(_P))
            out.append(y[:len(x) - b])
        return np.concatenate(out)

    def sense(self, j: int, x: np.ndarray) -> int:
        """1 or -1 if the formula has one balance in variable j at all of these points, else 0."""
        z = np.ascontiguousarray(np.asarray(x, float).T)
        return int(lib().one_balance(ctypes.byref(self.c), j, z.ctypes.data_as(_P), len(x)))


PATIENCE = np.log(10 / (10 + np.array([0, 1, 2.5, 5.5, 11.5, 24])))


# ---------------------------------------------------------------- what can be said about two variables

UNARY, BINARY = range(4, 14), (E.ADD, E.SUB, E.MUL, E.DIV)
MOST_PAIRS = 256


@functools.lru_cache(None)
def _pairs() -> tuple:
    """Every expression of at most five elementary symbols that names two variables, once each: as records for the core, and as lists of (symbol above, place, symbol)."""
    X = np.random.default_rng(23).uniform(0.6, 2.9, (6, 2))
    new = {1: [(("x", 0), X[:, 0]), (("x", 1), X[:, 1]), ((1,), np.ones(6)), ((2,), np.full(6, 2.0))]}
    seen = {tuple("%.9g" % z for z in v) for _, v in new[1]}
    def add(size, t, v):
        if np.isfinite(v).all() and np.abs(v).max() < 1e12:
            k = tuple("%.9g" % z for z in v)
            if k not in seen:
                seen.add(k)
                new[size].append((t, v))
    with np.errstate(all="ignore"):
        for size in range(2, 6):
            new[size] = []
            for t, v in new[size - 1]:
                for o in UNARY:
                    add(size, (o, t), E._F[o](v))
            for left in range(1, size - 1):
                for (a, u), (b, w) in itertools.product(new[left], new[size - 1 - left]):
                    for o in BINARY:
                        add(size, (o, a, b), E._F[o](u, w))
    def names(t):
        return {t[1]} if t[0] == "x" else set().union(*(names(k) for k in t[1:])) if len(t) > 1 else set()
    keep = [t for size in range(3, 6) for t, _ in new[size] if names(t) == {0, 1}]
    rec, said = np.zeros(len(keep), tree_t), np.full((len(keep), 5, 3), -1, np.int32)
    for i, t in enumerate(keep):
        r, n = rec[i], [0, 0]
        def go(t, above, place):
            kids = [] if t[0] == "x" else [go(k, t[0], s) for s, k in enumerate(t[1:])]
            said[i, n[1]] = (above, place, E.VAR if t[0] == "x" else t[0])
            n[1] += 1
            j = n[0]
            r["op"][j], r["a"][j], r["b"][j] = (-1, t[1], 0) if t[0] == "x" else (t[0], *(kids + [0, 0])[:2])
            n[0] += 1
            return j
        r["root"] = go(t, -1, 0)
        r["n"], r["own"], r["root2"] = n[0], 2, -1
    return rec, said


def proposals(tongue) -> np.ndarray:
    """What the tongue says first about two variables (a sentence costs what its symbols cost where they stand)."""
    rec, said = _pairs()
    bits = np.zeros((E.NPRIM + 1, 2, E.NPRIM))
    for p in range(-1, E.NPRIM):
        for s in range(2):
            for c in range(E.NPRIM):
                bits[p, s, c] = tongue.bits(T.TOP if p < 0 else p, s, c)
    cost = np.where(said[:, :, 2] >= 0, bits[said[:, :, 0], np.maximum(said[:, :, 1], 0), said[:, :, 2]], 0).sum(1)
    return rec[np.argsort(cost, kind="stable")[:MOST_PAIRS]]


def _numbers(pair: np.ndarray) -> np.ndarray:
    at = {r.tobytes(): i for i, r in enumerate(_pairs()[0])}
    return np.array([at[r.tobytes()] for r in pair], np.int32)


class Mind:
    """What the system knows, and so what it changes: the tongue, the library of rules, what every act is expected to save (``rate``, ``doing``), which looks it takes (``menu``), how hard questions are
    (``toil``, ``enough``), and what was found out before (``wholes``: forms.Memory.packed(), before and since the last pause). Without arguments: the mind of birth, which knows no rule and
    nothing that was found out, and expects the same of every act."""

    TABLES = ("rate", "doing", "patience", "dear", "menu", "toil", "enough")

    def __init__(self, tongue=None, rules=None, wholes=(None, None), **kw):
        self.tongue = tongue or T.birth()
        self.rules = np.ascontiguousarray(rules) if rules is not None and len(rules) else np.zeros(0, tree_t)
        n = len(self.rules)
        self.acts = n + NSEEK
        rate = np.zeros((1 + n * PARTS, NCLASS, self.acts))
        rate[:, :, :n] = -1e9
        dear = np.full((NCLASS, self.acts), 4.0)
        dear[:, n:n + NSAY] = SEARCH + 2.0 ** (8 + 2 * np.arange(NSAY))
        dear[:, n + NSAY:] = SEARCH + 2.0 ** (8 + 2 * np.arange(NLOOK))
        menu = np.array([1 / 6 if not p else (1 / 24 if len(p) == 1 else 1 / 36) * (1.5 if o and len(p) == 1 else 1.0) for o, p in MENU])     # at birth: as often one variable as another
        basic = dict(rate=rate, doing=np.zeros((3, NCLASS, self.acts, NSTEP)), patience=PATIENCE, dear=dear, menu=np.broadcast_to(menu / menu.sum(), (3, NCLASS, NMENU)),
                     toil=np.r_[64.0, 3000.0 * 4.0 ** np.minimum(np.arange(MAXV), 60)], enough=np.full(NCLASS, 0.25))
        for k, v in basic.items():                               # in single precision, so that a mind that was written down is the same mind
            setattr(self, k, np.array(kw.get(k, v) if kw.get(k) is not None else v, dtype=np.float32, order="C").astype(float))
        self.curious = 0.2
        self.wholes = tuple(wholes)
        if "_say" in kw:
            self._say, self._look = kw["_say"], kw["_look"]
        else:
            self._say = [None] + [self.tongue.compiled(d, 0) for d in range(1, SAYMOST + 1)]
            self._look = [self.tongue.compiled(1, w) for w in range(LOOKP + 1)]
        self._pair = kw["_pair"] if "_pair" in kw else proposals(self.tongue)

    def pack(self) -> dict:
        """What has to be written down to have the same mind again (``unpack``), without what it remembers: plain arrays."""
        say = np.concatenate([*self._say[1:], *self._look])
        used = np.flatnonzero(say.view(np.int32).reshape(len(say), -1).any(0))           # most of a tongue's table is empty
        return {"rules": self.rules, "bodies": np.array(json.dumps(self.tongue.bodies)), "tongue_at": used.astype(np.int32),
                "tongue": say.view(np.int32).reshape(len(say), -1)[:, used].astype(np.int16), "pair": _numbers(self._pair), **{k: getattr(self, k).astype(np.float32) for k in self.TABLES}}

    @classmethod
    def unpack(cls, z, wholes=(None, None)) -> "Mind":
        full = np.zeros((SAYMOST + LOOKP + 1, E.tongue_t.itemsize // 4), np.int32)
        full[:, z["tongue_at"]] = z["tongue"]
        said = [np.ascontiguousarray(row).view(E.tongue_t) for row in full]
        t = T.Tongue()
        tup = lambda x: tuple(tup(k) if isinstance(k, list) else k for k in x)
        t.bodies = [tup(b) for b in json.loads(str(z["bodies"]))]
        return cls(t, z["rules"], wholes, _say=[None] + said[:SAYMOST], _look=said[SAYMOST:], _pair=_pairs()[0][z["pair"]], **{k: z[k] for k in cls.TABLES})

    def c(self, shake=None, curious: float = 0.0) -> _Mind:
        from rsi14 import joins
        m, room, more = _Mind(), self.rules if len(self.rules) else np.zeros(1, tree_t), joins.proposals()
        shake = None if shake is None else np.ascontiguousarray(shake, dtype=float)
        self._held = (room, shake)                               # keep what the structure points to
        m.nrules, m.rule, m.curious, m.relates = len(self.rules), room.ctypes.data, curious, int(getattr(self, "relates", 0))
        if len(getattr(self, "items", ())):
            m.nitem, m.item, m.itemw = len(self.items), self.items.ctypes.data, self.itemw.ctypes.data
        m.invent = float(getattr(self, "invent", 1.0)) if curious else 0.0
        for k in self.TABLES:
            setattr(m, k, getattr(self, k).ctypes.data)
        if shake is not None:
            m.shake = shake.ctypes.data
        for d in range(1, SAYMOST + 1):
            m.say[d] = self._say[d].ctypes.data
        for w in range(LOOKP + 1):
            m.look[w] = self._look[w].ctypes.data
        m.npair, m.pair, m.nmore, m.more = len(self._pair), self._pair.ctypes.data, len(more), more.ctypes.data
        for k, w in enumerate(self.wholes):
            if w:
                m.whole[k] = _Store(w["n"], w["mem"].ctypes.data, w["at"].ctypes.data, w["bits"], w["table"].ctypes.data, w["next"].ctypes.data)
        return m


_ROOM = {}


def _room(n: int) -> np.ndarray:
    """The same memory again and again: it is large and mostly not used."""
    if n not in _ROOM:
        _ROOM[n] = np.empty(n)
    return _ROOM[n]


def inquire(law: Law, mind: Mind, purse: float, seed: int = 0, shake=None, record: bool = False, text: bool = False, most: dict | None = None) -> dict:
    """One inquiry. ``right``: 1 found out and right at 128 fresh points, 0 not found out, -1 found out and wrong. With ``record``: everything that the archive takes."""
    m = mind.c(shake, mind.curious if record else 0.0)
    n, A, r = len(mind.rules), None, None
    if record:
        size = {"study": 60, "trial": 200, "found": 64, "sent": 400, "recalled": 1000, "wholes": 1_000_000, "open": 0, **(most or {})}
        A = dict(done=np.zeros((3, NCLASS, mind.acts, NSTEP, 2)), menus=np.zeros((3, NCLASS, NMENU, 2)), toll=np.zeros((NCLASS, 4)), origin=np.zeros((max(1, n), PARTS, NCLASS, 3)),
                 found=np.zeros(size["found"], tree_t), left=np.zeros(size["found"], np.int32), sent=np.zeros(size["sent"], tree_t), sent_d=np.zeros(size["sent"], np.int32),
                 study=np.zeros((size["study"], 4 + (PARTS + 1) * n), np.float32), trial=np.zeros((size["trial"], 8)), recalled=np.zeros(size["recalled"], np.int32))
        if size["wholes"]:
            A["wholes"] = _room(size["wholes"])
        A["items"] = np.zeros((4000, 26), np.float32)
        if size["open"]:
            A["open"] = _room(size["open"] + 1)
        r = _Record(**{k: v.ctypes.data for k, v in A.items()})
        r.mostfound, r.mostsent, r.moststudy, r.mosttrial = size["found"], size["sent"], size["study"], size["trial"]
        r.mostrecalled, r.mostwholes, r.mostopen, r.mostitems = size["recalled"], size["wholes"], size["open"], 4000
    say = np.zeros(400_000 if text else 1)
    res = np.zeros(8, np.int64)
    ptr = lambda a: a.ctypes.data_as(_P)
    ok = lib().inquire(ctypes.byref(law.c), ctypes.byref(m), ptr(law.low), ptr(law.high), ctypes.c_longlong(int(purse)), ctypes.c_uint64(int(seed)), ctypes.byref(r) if record else None,
                       ptr(say) if text else None, len(say), ptr(res))
    if ok == -2:
        raise ValueError("the quantity cannot be asked for")
    out = dict(zip(("units", "asked", "questions", "_len", "variables", "again", "world", "cpu"), map(int, res)), right=ok)
    if record:
        out.update(done=A["done"], menus=A["menus"], toll=A["toll"], origin=A["origin"][:n], found=A["found"][:r.nfound].copy(), left=A["left"][:r.nfound].copy(), sent=A["sent"][:r.nsent].copy(),
                   sent_d=A["sent_d"][:r.nsent].copy(), study=A["study"][:r.nstudy].copy(), trial=A["trial"][:r.ntrial].copy(), recalled=A["recalled"][:r.nrecalled].copy(), items=A["items"][:r.nitems].copy(),
                   wholes=A["wholes"][:r.nwholes].copy() if size["wholes"] else np.zeros(0), open=A["open"][:r.nopen].copy() if size["open"] else np.zeros(0))
    if text and ok:
        out["answer"] = _answer(say[:out["_len"]].tolist(), [0])
    return out


# ---------------------------------------------------------------- rules, sentences and answers as trees

def tree(t, i=None) -> tuple:
    """A rule or a sentence as a tree of rsi11's elementary symbols: ("x", j) a variable (of a rule: the one that it is about), ("w", 0) what stays the same, ("w", 1 + k) the quantity with the
    variable held at the rule's place k."""
    i = int(t["root"]) if i is None else i
    o, a, b = int(t["op"][i]), int(t["a"][i]), int(t["b"][i])
    if o == -1:
        return ("x", a)
    if o in (-2, -3):
        return ("w", 0 if o == -2 else 1 + a)
    if o == -4:
        return ("line", float(t["num"][2 * i]), float(t["num"][2 * i + 1]), tree(t, a))
    if o == -5:
        return ("number", float(t["num"][2 * i]))
    return (o, *(tree(t, k) for k in (a, b)[:E.ARITY[o]]))


def places(t) -> tuple:
    return tuple(int(p) for p in t["place"][:int(t["np"])])


def show(t) -> str:
    """A rule in writing: Q[p] is the quantity with x held at p, G what stays the same when x changes (or, where that is said, when another variable changes). A join: the quantity is the same
    with x at a place and y at what is said."""
    if t["own"] == 2:
        J = f"Q[x={PLACES[int(t['place'][0])]}, y={E.write(tree(t), ['x', 'y'])}]"
        put = lambda s: ("x", 2) if s[0] == "w" else s if s[0] in ("x", "number") or len(s) == 1 else (s[0], *map(put, s[1:]))
        return J if t["root2"] < 0 else E.write(put(tree(t, int(t["root2"]))), ["x", "y", J])
    names = {0: "G", **{1 + k: f"Q[{PLACES[p]}]" for k, p in enumerate(places(t))}}
    def go(s):
        return ("x", 0) if s[0] == "x" else ("x", 1 + s[1]) if s[0] == "w" else s if s[0] == "number" or len(s) == 1 else ("line", s[1], s[2], go(s[3])) if s[0] == "line" else (s[0], *map(go, s[1:]))
    text = E.write(go(tree(t)), ["x", *(names[k] for k in range(1 + int(t["np"])))])
    return text if t["own"] == 1 else text + ("  (nothing is left over)" if t["own"] == 3 else "  (another changes)")


def _answer(v: list, at: list) -> tuple:
    """What the core wrote down: ("number", v), ("said", tree) or ("rule", variable, tree, places.., parts..)."""
    k = int(v[at[0]])
    if k == 4:
        n, m, root = (int(x) for x in v[at[0] + 1:at[0] + 4])
        a, b, who = v[at[0] + 4], v[at[0] + 5], [int(x) for x in v[at[0] + 6:at[0] + 6 + n]]
        at[0] += 6 + n
        node, done = [v[at[0] + 4 * j:at[0] + 4 * j + 4] for j in range(m)], []
        at[0] += 4 * m
        for o, x, y, z in node:
            o, x, y = int(o), int(x), int(y)
            done.append(("x", who[x]) if o == -1 else ("number", z) if o == -5 else (o, done[x]) if E.ARITY[o] == 1 else (o, done[x], done[y]))
        return ("line", a, b, done[root])
    if k == 0:
        at[0] += 2
        return ("number", v[at[0] - 1])
    i, np_, n, root, root2 = (int(x) for x in v[at[0] + 1:at[0] + 6])
    node = [v[at[0] + 6 + 5 * j:at[0] + 11 + 5 * j] for j in range(n)]
    at[0] += 6 + 5 * n
    def go(j):
        o, a, b, p, q = node[j]
        o, a, b = int(o), int(a), int(b)
        if o == -1:
            return ("x", a if k in (1, 3) else i)
        if o in (-2, -3):
            return ("part", 0 if o == -2 else 1 + a)
        if o == -4:
            return ("line", p, q, go(a))
        if o == -5:
            return ("number", p)
        return (o, *(go(c) for c in (a, b)[:E.ARITY[o]]))
    body = go(root)
    if k == 1:
        return body
    if k == 3:                                                   # a join: in what is left, y stands for both
        j = int(v[at[0]])
        at[0] += 1
        both = lambda t: ("x", i if t[1] == 0 else j) if t[0] == "x" else t if len(t) == 1 else (t[0], *map(both, t[1:]))
        def put(t, e):
            return e if t == ("x", j) else t if t[0] in ("x", "number") or len(t) == 1 else ("line", t[1], t[2], put(t[3], e)) if t[0] == "line" else (t[0], *(put(c, e) for c in t[1:]))
        inner = put(_answer(v, at), both(body))
        if root2 < 0:
            return inner
        def full(t):
            return inner if t[0] == "part" else ("x", i if t[1] == 0 else j) if t[0] == "x" else t if len(t) == 1 or t[0] == "number" else (t[0], *map(full, t[1:]))
        return full(go(root2))
    parts = [_answer(v, at) for _ in range(1 + np_)]
    def fill(t):
        return parts[t[1]] if t[0] == "part" else t if t[0] in ("x", "number") or len(t) == 1 else ("line", t[1], t[2], fill(t[3])) if t[0] == "line" else (t[0], *map(fill, t[1:]))
    return fill(body)


def write(answer: tuple, names=None) -> str:
    return E.write(answer, names)
