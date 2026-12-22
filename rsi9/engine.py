"""RSI-9, the engine: a learner for any stream of bytes, written as a few short programs.

A *learner* is a list of lines. A line is a program of ``core/ulm.c``'s little language: a plain
line is a slot (a way of looking at the past, under which statistics are kept), a line that begins
with ``!`` is a selector (a way of choosing how the slots are weighted). Every string is a program,
so nothing a learner writes can be malformed.

``Learner`` reads a text and can then be asked how likely a continuation is, or to write one.
``Streams`` measures learners on a batch of streams slot by slot, so that trying one more line costs
one line's work and not a whole learner's.
"""
from __future__ import annotations

import ctypes
import hashlib
import os
import subprocess
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "core" / "ulm.c"
TOKENS = "0123456789bpsAa+-*/%&|^<=>~mx?:hldr"
ALLOWED = bytes(1 if chr(i) in TOKENS else 0 for i in range(256))
MAX_SLOTS, MAX_SELECTORS, MAX_LINE = 15, 4, 24
RATE = 0.01                                  # the mixers' learning rate
BLANK = ("", "!")                            # the learner that knows no structure: one slot and one selector, both empty

_LIB = None


class Meter:
    """Computing spent, in modelled nanoseconds. Every job is given an amount of it and not a number
    of tries, so that improvers and learners of different size are compared at equal computing. The
    constants were measured once, on the machine of the development (``results/development``); the CPU
    time of every job is measured as well, on the machine that does it, and reported beside it."""

    def __init__(self):
        self.ns = 0.0

    def slot(self, size, line):
        self.ns += size * (90.0 + 4.0 * len(line))

    def selector(self, size, line):
        self.ns += size * (3.0 + 4.0 * len(line))

    def mix(self, size, selectors):
        self.ns += size * (60.0 + 85.0 * selectors)

    def meaning(self, size, line):
        self.ns += size * (6.0 + 5.0 * len(line))

    def read(self, size, slots, selectors):
        self.ns += size * (200.0 + 130.0 * slots + 200.0 * (selectors - 1))

    def copy(self, slots):
        self.ns += 0.3e6 * slots

    def ask(self, size, slots, selectors):
        self.ns += size * (350.0 + 90.0 * slots + 200.0 * (selectors - 1))


METER = Meter()


def _build() -> Path:
    digest = hashlib.sha256(SOURCE.read_bytes()).hexdigest()[:16]
    out = Path(os.environ.get("RSI9_BUILD_DIR", HERE / "core" / "_build"))
    out.mkdir(parents=True, exist_ok=True)
    so = out / f"libulm_{digest}.so"
    if not so.exists():
        tmp = out / f"libulm_{digest}.{os.getpid()}.tmp"
        flags = ["-O3", "-ffp-contract=off", "-fno-fast-math", "-shared", "-fPIC", "-march=" + os.environ.get("RSI9_MARCH", "native")]
        subprocess.run(["gcc", *flags, "-o", str(tmp), str(SOURCE), "-lm"], check=True)
        os.replace(tmp, so)
    return so


def lib():
    global _LIB
    if _LIB is None:
        L = ctypes.CDLL(str(_build()))
        P, I, S, D, F, U = ctypes.c_void_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_double, ctypes.c_float, ctypes.c_uint64
        sig = {
            "ulm_init": (None, []), "ulm_scratch_new": (P, []), "ulm_scratch_free": (None, [P]),
            "ulm_mixers_new": (P, [I]), "ulm_mixers_free": (None, [P]),
            "ulm_slot": (None, [P, S, P, P, I, P]), "ulm_selector": (None, [P, S, P, P, I, P, P]),
            "ulm_mix": (None, [P, P, ctypes.c_uint32, P, I, P, P, I, P, P, I, F, F, P, P, P]),
            "ulm_resonance": (None, [P, S, P, P, I, I, P, P, P]),
            "ulm_meaning": (U, [P, S, P, P, I]), "ulm_shorten": (None, [P, S, P, P, I, S]),
            "ulm_learner_new": (P, [P, I, P, I, F, F, I]), "ulm_learner_free": (None, [P]), "ulm_learner_copy": (P, [P]),
            "ulm_read": (D, [P, S, I]), "ulm_ask": (D, [P, S, I]),
            "ulm_write_from": (None, [P, S, I, I, I, S, F, U, S]),
        }
        for name, (res, args) in sig.items():
            f = getattr(L, name)
            f.restype, f.argtypes = res, args
        L.ulm_init()
        _LIB = L
    return _LIB


def split(lines) -> tuple[list[str], list[str]]:
    """A learner's slots and its selectors (without the mark)."""
    return [x for x in lines if not x.startswith("!")], [x[1:] for x in lines if x.startswith("!")]


def start_weight(slots: int) -> float:
    """The mixers' starting weight for a learner of that many slots."""
    return 1.5 / (slots + 1)


def clean(line: str) -> str:
    """A line with everything that is no instruction taken out."""
    body = "".join(c for c in line if c in TOKENS)[:MAX_LINE]
    return "!" + body if line.startswith("!") else body


class Learner:
    """A learner that reads a text and learns from it, symbol after symbol."""

    def __init__(self, lines, capacity: int = 1 << 18):
        slots, sels = split(lines)
        assert 1 <= len(slots) <= 16 and 1 <= len(sels) <= 8
        a = (ctypes.c_char_p * len(slots))(*[s.encode() for s in slots])
        b = (ctypes.c_char_p * len(sels))(*[s.encode() for s in sels])
        self._h = lib().ulm_learner_new(a, len(slots), b, len(sels), start_weight(len(slots)), RATE, capacity)
        self._size, self._room = (len(slots), len(sels)), capacity

    def copy(self) -> "Learner":
        """A second learner in the same state."""
        other = Learner.__new__(Learner)
        other._h, other._size, other._room = lib().ulm_learner_copy(self._h), self._size, self._room
        METER.copy(self._size[0])
        return other

    def read(self, data: bytes) -> float:
        """Read and learn; the code length of the data in bits."""
        METER.read(len(data), *self._size)
        self._room -= len(data)
        if self._room < 0:
            raise ValueError("more text than the learner has room for")
        return lib().ulm_read(self._h, data, len(data))

    def ask(self, data: bytes) -> float:
        """The code length of a continuation; nothing is learned."""
        METER.ask(len(data), *self._size)
        return lib().ulm_ask(self._h, data, len(data))

    def write(self, n: int, seed: int, start: str = "", temperature: float = 1.0) -> list[str]:
        """``n`` lines the learner finds likely to come next, each beginning with ``start``."""
        w = MAX_LINE + 1
        buf = ctypes.create_string_buffer(n * w)
        s = start.encode()
        lib().ulm_write_from(self._h, s, len(s), n, MAX_LINE, ALLOWED, temperature, int(seed) & (2**64 - 1), buf)
        raw = buf.raw
        out = [start + raw[i * w:(i + 1) * w].split(b"\0", 1)[0].decode() for i in range(n)]
        METER.ask(sum(len(x) + 1 for x in out), *self._size)
        return out

    def __del__(self):
        h, self._h = getattr(self, "_h", None), None
        if h:
            lib().ulm_learner_free(h)


_SCRATCH = None


def _scratch():
    global _SCRATCH
    if _SCRATCH is None:
        _SCRATCH = (lib().ulm_scratch_new(), lib().ulm_mixers_new(8))
    return _SCRATCH


class Streams:
    """A batch of streams, and what learners make of them."""

    def __init__(self, streams, groups=None):
        """``groups``: for each stream the number of its kind; scores by kind are means over its streams."""
        self.data = np.ascontiguousarray(np.concatenate([np.asarray(s, dtype=np.uint8) for s in streams]))
        self.len = np.array([len(s) for s in streams], dtype=np.int32)
        self.n = len(self.len)
        self.groups = np.arange(self.n) if groups is None else np.asarray(groups)
        self._slot, self._sel = {}, {}

    # -- programs on this batch
    def slot(self, prog: str) -> np.ndarray:
        METER.slot(self.data.size, prog)
        out = np.empty(self.data.size * 8, dtype=np.int16)
        lib().ulm_slot(_scratch()[0], prog.encode(), self.data.ctypes.data, self.len.ctypes.data, self.n, out.ctypes.data)
        return out

    def selector(self, prog: str):
        METER.selector(self.data.size, prog)
        s, r = np.empty(self.data.size, dtype=np.uint8), np.empty(self.data.size, dtype=np.int8)
        lib().ulm_selector(_scratch()[0], prog.encode(), self.data.ctypes.data, self.len.ctypes.data, self.n, s.ctypes.data, r.ctypes.data)
        return s, r

    def meaning(self, line: str) -> int:
        """Equal for two lines that do the same on these streams."""
        METER.meaning(self.data.size, line)
        body = line[1:] if line.startswith("!") else line
        m = lib().ulm_meaning(_scratch()[0], body.encode(), self.data.ctypes.data, self.len.ctypes.data, self.n)
        return m ^ 0x5A5A5A5A5A5A5A5A if line.startswith("!") else m

    def shorten(self, line: str) -> str:
        """The shortest line, found by deleting instructions, that does the same on these streams."""
        body = line[1:] if line.startswith("!") else line
        METER.meaning(self.data.size * (2 * len(body) + 1), body[:len(body) // 2 + 1])
        buf = ctypes.create_string_buffer(80)
        lib().ulm_shorten(_scratch()[0], body.encode(), self.data.ctypes.data, self.len.ctypes.data, self.n, buf)
        out = buf.value.decode()
        return "!" + out if line.startswith("!") else out

    # -- a learner on this batch
    def set(self, lines) -> np.ndarray:
        """Take a learner; the code length of every stream in bits."""
        slots, sels = split(lines)
        assert 1 <= len(slots) <= MAX_SLOTS and 1 <= len(sels) <= MAX_SELECTORS
        for p in slots:
            if p not in self._slot:
                self._slot[p] = self.slot(p)
        for p in sels:
            if p not in self._sel:
                self._sel[p] = self.selector(p)
        self.slots, self.sels = slots, sels
        self.X = np.zeros((self.data.size * 8, 16), dtype=np.int16)
        for i, p in enumerate(slots):
            self.X[:, i] = self._slot[p]
        self.R = [self._sel[p] for p in sels]
        self.error, self.room = np.empty(self.data.size * 8, dtype=np.float32), np.empty(self.data.size * 8, dtype=np.float32)
        self.base = self._mix(listen=True)
        return self.base

    def resonance(self, line: str, use: int = 1 << 30) -> np.ndarray:
        """How strongly a slot answers the learner's error, stream by stream (their first ``use`` bytes):
        the bits it would save, to first order, if it were heard with a small weight. It costs a
        fraction of a try. (A selector has no opinions of its own and does not resonate.)"""
        METER.slot(int(np.minimum(self.len, use).sum()), line)
        out = np.empty(self.n, dtype=np.float64)
        lib().ulm_resonance(_scratch()[0], line.encode(), self.data.ctypes.data, self.len.ctypes.data, self.n, use,
                            self.error.ctypes.data, self.room.ctypes.data, out.ctypes.data)
        return out

    def forget(self) -> None:
        """Drop the columns of programs that are not the learner's own."""
        self._slot = {p: self._slot[p] for p in self.slots}
        self._sel = {p: self._sel[p] for p in self.sels}

    def _mix(self, column=None, at: int = 15, R=None, listen: bool = False) -> np.ndarray:
        R = self.R if R is None else R
        METER.mix(self.data.size, len(R))
        mask = (1 << len(self.slots)) - 1
        n = len(self.slots) + (1 if column is not None and at >= len(self.slots) else 0)
        ps = (ctypes.c_void_p * len(R))(*[r[0].ctypes.data for r in R])
        pr = (ctypes.c_void_p * len(R))(*[r[1].ctypes.data for r in R])
        bits = np.empty(self.n, dtype=np.float64)
        lib().ulm_mix(_scratch()[1], self.X.ctypes.data, mask, None if column is None else column.ctypes.data, at, ps, pr, len(R),
                      self.data.ctypes.data, self.len.ctypes.data, self.n, start_weight(n), RATE, bits.ctypes.data,
                      self.error.ctypes.data if listen else None, self.room.ctypes.data if listen else None)
        return bits

    def added(self, line: str) -> np.ndarray:
        """The code lengths with one more line."""
        if line.startswith("!"):
            return self._mix(R=self.R + [self.selector(line[1:])])
        return self._mix(self.slot(line))

    def places(self, line: str):
        """Every learner that takes the line in: ``(place, code lengths)``. While there is room the
        line is added (place None); a full learner gives up one of its lines of the same sort."""
        if line.startswith("!"):
            col = self.selector(line[1:])
            if len(self.sels) < MAX_SELECTORS:
                return [(None, self._mix(R=self.R + [col]))]
            return [(j, self._mix(R=self.R[:j] + [col] + self.R[j + 1:])) for j in range(len(self.sels))]
        col = self.slot(line)
        if len(self.slots) < MAX_SLOTS:
            return [(None, self._mix(col))]
        return [(j, self._mix(col, at=j)) for j in range(len(self.slots))]


def placed(lines, line: str, at) -> tuple[str, ...]:
    """The learner with ``line`` in it: added (``at`` None) or in the place of its ``at``-th line of the same sort."""
    slots, sels = split(lines)
    if line.startswith("!"):
        sels = sels + [line[1:]] if at is None else sels[:at] + [line[1:]] + sels[at + 1:]
    else:
        slots = slots + [line] if at is None else slots[:at] + [line] + slots[at + 1:]
    return tuple(slots) + tuple("!" + s for s in sels)


def bits(lines, data) -> float:
    """The code length of one stream for a learner that starts from nothing."""
    d = np.asarray(data, dtype=np.uint8).tobytes()
    return Learner(lines, capacity=len(d) + 8).read(d)


def log_ratio(a, b) -> float:
    return float(np.log(a / b))
