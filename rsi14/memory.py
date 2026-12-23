"""What was found out is known for good (core/wholes.c, core/recall.c).

A *form* is an expression over places: what a question was found out to be, whatever its variables were called. ``Memory`` holds one of each: two forms are one if they are the same up to the names of
their places, a factor and a term, and the shorter one is kept. ``packed`` lays them out as the core reads them; to look one up costs the same with ten of them and with a hundred thousand."""
from __future__ import annotations

import ctypes

import numpy as np

from rsi11 import engine as E
from rsi14 import engine as N

_P = ctypes.c_void_p
HEAD = np.dtype([("n", "<i4"), ("len", "<i4"), ("root", "<i4"), ("rounds", "<i4"), ("flat", "<i4"), ("used", "<i4"), ("size", "<i8"), ("key", "<u8"), ("diag", "<f8", 4), ("top", "<f8"), ("cost", "<f8"),
                 ("op", "<i4"), ("a", "<i4"), ("b", "<i4"), ("num", "<i4"), ("print", "<i4"), ("class", "<i4"), ("turn", "<i4"), ("told", "<i4")], align=True)
assert HEAD.itemsize == N.FORM


def make(n: int, root: int, nodes: np.ndarray, seen=None) -> np.ndarray | None:
    """The form as the core reads it: one block of bytes; None if it is of no use. ``nodes``: rows of operation, two arguments, number. ``seen``: the values that it was seen to have when it was asked for
    its print (4 where all places are alike, then 2 for every place)."""
    f = N.lib().form_make
    f.restype = ctypes.c_longlong
    op, a, b = (np.ascontiguousarray(nodes[:, k], dtype=np.int32) for k in range(3))
    num = np.ascontiguousarray(nodes[:, 3], dtype=float)
    seen = None if seen is None else np.ascontiguousarray(seen, dtype=float)
    ptr = lambda z: None if z is None else z.ctypes.data_as(_P)
    call = lambda block, size: f(n, len(nodes), root, ptr(op), ptr(a), ptr(b), ptr(num), ptr(seen), ptr(block), ctypes.c_longlong(size))
    size = call(None, 0)
    if not size:
        return None
    room = np.zeros(size + 64, np.uint8)
    block = room[(-room.ctypes.data) % 64:][:size]
    size = call(block, size)
    return block[:size].copy() if size else None


def head(block: np.ndarray):
    return block[:HEAD.itemsize].view(HEAD)[0]


def nodes(block: np.ndarray) -> np.ndarray:
    h = head(block)
    m, part = int(h["len"]), lambda k, t: np.frombuffer(block, t, int(h["len"]), int(h[k]))
    out = np.zeros((m, 4))
    out[:, 0], out[:, 1], out[:, 2], out[:, 3] = part("op", "<i4"), part("a", "<i4"), part("b", "<i4"), part("num", "<f8")
    return out


def seen(block: np.ndarray) -> np.ndarray:
    h = head(block)
    return np.r_[h["diag"], np.frombuffer(block, "<f8", 2 * int(h["n"]), int(h["print"]))]


def alike(block: np.ndarray) -> tuple:
    """The same for two forms that are the same up to the names of their places, a factor and a term."""
    out = np.zeros(2, np.uint64)
    N.lib().form_alike(block.ctypes.data_as(_P), out.ctypes.data_as(_P))
    return int(head(block)["n"]), int(out[0]), int(out[1])


def show(block: np.ndarray, names=None, most: int = 400) -> str:
    """A form in writing."""
    z, at = nodes(block), []
    for o, a, b, v in z:
        o, a, b = int(o), int(a), int(b)
        at.append(("x", a) if o == -1 else ("number", v) if o == -5 else (o, at[a]) if E.ARITY[o] == 1 else (o, at[a], at[b]))
        if o >= 0 and _size(at[-1], most) > most:
            return "(too long to write)"
    n = int(head(block)["n"])
    return E.write(at[int(head(block)["root"])], names or [chr(97 + k) if n <= 26 else f"a{k}" for k in range(n)])


def _size(t, most: int) -> int:
    """Symbols of an expression, counted no further than ``most``."""
    n, todo = 0, [t]
    while todo and n <= most:
        t = todo.pop()
        n += 1
        if t[0] not in ("x", "number"):
            todo += t[1:]
    return n


def read(buffer: np.ndarray) -> list:
    """What an inquiry wrote down: (n, root, units, nodes, seen) of everything that it found out."""
    out, at = [], 0
    while at < len(buffer):
        n, m, root, units = (int(x) for x in buffer[at:at + 4])
        out.append((n, root, float(units), buffer[at + 9 + 2 * n:at + 9 + 2 * n + 4 * m].reshape(-1, 4), buffer[at + 5:at + 9 + 2 * n]))
        at += 9 + 2 * n + 4 * m
    return out


class Memory:
    """``forms``: what a form is alike to -> [block, units that it took, how often it was found out, how often it was known again]."""

    def __init__(self):
        self.forms = {}

    def __len__(self) -> int:
        return len(self.forms)

    def add(self, n: int, root: int, units: float, nodes_: np.ndarray, seen_=None, times: int = 1, again: int = 0) -> None:
        block = make(n, root, nodes_, seen_)
        if block is not None:
            self._put(alike(block), [block, units, times, again])

    def _put(self, g: tuple, f: list) -> None:
        if g not in self.forms:
            self.forms[g] = list(f)
            return
        m = self.forms[g]
        m[1], m[2], m[3] = max(m[1], f[1]), m[2] + f[2], m[3] + f[3]
        if head(f[0])["cost"] < head(m[0])["cost"]:
            m[0] = f[0]

    def merge(self, other: "Memory") -> "Memory":
        for g, f in other.forms.items():
            self._put(g, f)
        return self

    def copy(self) -> "Memory":
        out = Memory()
        out.forms = {g: list(f) for g, f in self.forms.items()}  # a block is never changed
        return out

    __deepcopy__ = lambda self, _: self.copy()

    def packed(self) -> dict | None:
        """For the core: the blocks one after the other, and a table from their keys to them. ``order``: what they are alike to."""
        order = list(self.forms)
        if not order:
            return None
        blocks = [self.forms[g][0] for g in order]
        at = np.r_[0, np.cumsum([(len(b) + 63) // 64 * 64 for b in blocks])].astype(np.int64)
        room = np.zeros(at[-1] + 64, np.uint8)
        mem = room[(-room.ctypes.data) % 64:][:at[-1]]
        for b, a in zip(blocks, at):
            mem[a:a + len(b)] = b
        bits = max(4, int(np.ceil(np.log2(len(blocks) * 3))))
        table, next_, last, mask = np.full(1 << bits, -1, np.int32), np.full(len(blocks), -1, np.int32), {}, (1 << bits) - 1
        for k, b in enumerate(blocks):
            key = int(head(b)["key"])
            if key in last:
                next_[last[key]] = k
            else:
                i = (key >> 7) & mask
                while table[i] >= 0:
                    i = (i + 1) & mask
                table[i] = k
            last[key] = k
        return dict(n=len(blocks), mem=mem, at=at[:-1].copy(), bits=bits, table=table, next=next_, order=order)

    def pack(self) -> dict:
        """To be written down: plain arrays, prefixed m_."""
        f = list(self.forms.values())
        h = np.array([tuple(head(b)[k] for k in ("n", "len", "root")) for b, *_ in f], np.int32).reshape(-1, 3)
        z = np.concatenate([nodes(b) for b, *_ in f]) if f else np.zeros((0, 4))
        return dict(m_head=h, m_units=np.array([x[1] for x in f], np.float32), m_times=np.array([x[2:4] for x in f], np.int32).reshape(-1, 2), m_op=z[:, 0].astype(np.int8), m_arg=z[:, 1:3].astype(np.int16),
                    m_num=z[z[:, 0] == -5, 3], m_seen=np.concatenate([seen(b) for b, *_ in f]) if f else np.zeros(0))

    @classmethod
    def unpack(cls, z) -> "Memory":
        out, p, q = cls(), 0, 0
        all_ = np.zeros((len(z["m_op"]), 4))
        all_[:, 0], all_[:, 1:3] = z["m_op"], z["m_arg"]
        all_[z["m_op"] == -5, 3] = z["m_num"]
        for (n, m, root), units, (times, again) in zip(z["m_head"].tolist(), z["m_units"].tolist(), z["m_times"].tolist()):
            out.add(n, root, units, all_[p:p + m], z["m_seen"][q:q + 4 + 2 * n], times, again)
            p, q = p + m, q + 4 + 2 * n
        return out


def jumbled(block: np.ndarray, rng) -> np.ndarray | None:
    """A form of the same shape, by lot: every operation another one of as many operands, what stands at the ends dealt out anew."""
    z, h = nodes(block), head(block)
    ends = np.flatnonzero(z[:, 0] < 0)
    z[ends] = z[rng.permutation(ends)]
    for i in np.flatnonzero(z[:, 0] >= 0):
        z[i, 0] = rng.choice(N.UNARY if E.ARITY[int(z[i, 0])] == 1 else N.BINARY)
    with np.errstate(all="ignore"):
        return make(int(h["n"]), int(h["root"]), z)
