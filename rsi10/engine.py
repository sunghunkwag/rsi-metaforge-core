"""RSI-10, the engine: RSI-9's learner of byte streams, whose frame is written by the learner too.

A *learner* is a list of lines. A line is a program of ``core/ulm.c``'s little language: a plain
line is a slot (a way of looking at the past, under which statistics are kept), a line that begins
with ``!`` is a selector (a way of choosing how the slots are weighted), and a line that begins with
``#`` is a refiner (a context under which the final prediction is corrected). Every string is a
program, so nothing a learner writes can be malformed. How many lines of each sort a learner may
hold is its ``Frame``: RSI-9's was 31 slots, 4 selectors and no refiner (``CLOSED``); here it may
grow to 63, 8 and 4 (``OPEN``).

``Learner`` reads a text and can then be asked how likely a continuation is, or to write one.
``Streams`` measures learners on a batch of streams slot by slot, so that trying one more line costs
one line's work and not a whole learner's.
"""
from __future__ import annotations

import ctypes
import hashlib
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "core" / "ulm.c"
TOKENS = "0123456789bpsAa+-*/%&|^<=>~mx?:hldr"
ALLOWED = bytes(1 if chr(i) in TOKENS else 0 for i in range(256))
PARTS = 64                                   # as in ulm.c: room for so many slots, one of them on trial
MAX_SLOTS, MAX_SELECTORS, MAX_REFINERS, MAX_LINE = PARTS - 1, 8, 4, 24
RATE = 0.01                                  # the mixers' learning rate, for up to 31 slots (rate_for)
BLANK = ("", "!")                            # the learner that knows no structure: one slot and one selector, both empty


@dataclass(frozen=True)
class Frame:
    """How many lines of each sort a learner may hold."""
    slots: int = MAX_SLOTS
    selectors: int = MAX_SELECTORS
    refiners: int = MAX_REFINERS


OPEN, CLOSED = Frame(), Frame(31, 4, 0)      # RSI-10's frame, and RSI-9's

_LIB = None


class Meter:
    """Computing spent, in modelled nanoseconds. Every job is given an amount of it and not a number
    of tries, so that improvers and learners of different size are compared at equal computing. The
    constants were measured on the machine of the development on 2026-12-22 (``experiments/meter.py``),
    which ran at about the speed of GitHub's runners; RSI-9's were measured on the same machine when it
    was about 1.4 times faster. The CPU time of every job is measured as well and reported beside it."""

    def __init__(self):
        self.ns = 0.0

    def slot(self, size, line):
        self.ns += size * (119.0 + 5.3 * len(line))

    def selector(self, size, line):
        self.ns += size * (4.0 + 5.3 * len(line))

    def refiner(self, size, line):
        self.ns += size * (4.0 + 5.3 * len(line))

    def mix(self, size, selectors, chunks=2, refiners=0):
        self.ns += size * (112.0 + 145.5 * selectors + 34.0 * selectors * (chunks - 2) + 150.0 * refiners)

    def meaning(self, size, line):
        self.ns += size * (8.0 + 6.6 * len(line))

    def read(self, size, slots, selectors, refiners=0):
        self.ns += size * (100.0 + 220.0 * slots + 230.0 * (selectors - 1) + 300.0 * refiners)

    def copy(self, slots, refiners=0):
        self.ns += 0.35e6 * slots + 0.9e6 * refiners

    def ask(self, size, slots, selectors, refiners=0):
        self.ns += size * (150.0 + 150.0 * slots + 157.0 * (selectors - 1) + 240.0 * refiners)

    def copy_columns(self, size):
        self.ns += size * 160.0

    def council(self, size, parts, inside, brief):
        self.ns += size * (8.0 * parts + 0.4 * inside * parts + 0.2 * brief * brief)


def chunks(slots: int) -> int:
    """Lanes of 16 that a learner of so many slots (and one more on trial) mixes."""
    return max(2, (slots + 1 + 15) // 16)


METER = Meter()


def _build() -> Path:
    digest = hashlib.sha256(SOURCE.read_bytes()).hexdigest()[:16]
    out = Path(os.environ.get("RSI9_BUILD_DIR", HERE / "core" / "_build"))
    out.mkdir(parents=True, exist_ok=True)
    so = out / f"libulm_{digest}.so"
    if not so.exists():
        tmp = so.with_suffix(f".{os.getpid()}.tmp")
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
            "ulm_slot": (None, [P, S, P, P, I, P]), "ulm_selector": (None, [P, S, P, P, I, P, P]), "ulm_refiner": (None, [P, S, P, P, I, P]),
            "ulm_mix": (None, [P, P, ctypes.c_uint64, P, I, P, P, I, P, I, P, P, I, F, F, P, P, P, P]),
            "ulm_council": (I, [P, I, I, I, I, P, I, I, P, P, P, P, P, D, D, I, P, P, P, P]),
            "ulm_meaning": (U, [P, S, P, P, I]), "ulm_shorten": (None, [P, S, P, P, I, S]),
            "ulm_learner_new": (P, [P, I, P, I, P, I, F, F, I]), "ulm_learner_free": (None, [P]), "ulm_learner_copy": (P, [P]),
            "ulm_read": (D, [P, S, I]), "ulm_ask": (D, [P, S, I]),
            "ulm_write_from": (None, [P, S, I, I, I, S, F, U, S]),
        }
        for name, (res, args) in sig.items():
            f = getattr(L, name)
            f.restype, f.argtypes = res, args
        L.ulm_init()
        _LIB = L
    return _LIB


def sort_of(line: str) -> str:
    """The mark of a line's sort: "" a slot, "!" a selector, "#" a refiner."""
    return line[:1] if line[:1] in ("!", "#") else ""


def split(lines) -> tuple[list[str], list[str]]:
    """A learner's slots and its selectors (without the mark); its refiners are ``refiners(lines)``."""
    return [x for x in lines if sort_of(x) == ""], [x[1:] for x in lines if x.startswith("!")]


def refiners(lines) -> list[str]:
    """A learner's refiners, without the mark."""
    return [x[1:] for x in lines if x.startswith("#")]


def of_sort(lines, mark: str) -> list[str]:
    """A learner's lines of one sort, with their mark."""
    return [x for x in lines if sort_of(x) == mark]


def join(slots, sels, refs=()) -> tuple[str, ...]:
    return tuple(slots) + tuple("!" + x for x in sels) + tuple("#" + x for x in refs)


def start_weight(slots: int) -> float:
    """The mixers' starting weight for a learner of that many slots."""
    return 1.5 / (slots + 1)


def rate_for(slots: int) -> float:
    """The mixers' learning rate: RSI-9's for up to 31 slots, and smaller in proportion for more (a designer's rule)."""
    return RATE * min(1.0, 32.0 / (slots + 1))


def clean(line: str) -> str:
    """A line with everything that is no instruction taken out."""
    body = "".join(c for c in line if c in TOKENS)[:MAX_LINE]
    return "!" + body if line.startswith("!") else body


class Learner:
    """A learner that reads a text and learns from it, symbol after symbol."""

    def __init__(self, lines, capacity: int = 1 << 18):
        slots, sels = split(lines)
        refs = refiners(lines)
        assert 1 <= len(slots) <= MAX_SLOTS and 1 <= len(sels) <= MAX_SELECTORS and len(refs) <= MAX_REFINERS
        a = (ctypes.c_char_p * len(slots))(*[s.encode() for s in slots])
        b = (ctypes.c_char_p * len(sels))(*[s.encode() for s in sels])
        c = (ctypes.c_char_p * max(1, len(refs)))(*[s.encode() for s in refs])
        self._h = lib().ulm_learner_new(a, len(slots), b, len(sels), c, len(refs), start_weight(len(slots)), rate_for(len(slots)), capacity)
        self._size, self._room = (len(slots), len(sels), len(refs)), capacity

    def copy(self) -> "Learner":
        """A second learner in the same state."""
        other = Learner.__new__(Learner)
        other._h, other._size, other._room = lib().ulm_learner_copy(self._h), self._size, self._room
        METER.copy(self._size[0], self._size[2])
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

    def write(self, n: int, seed: int, start: str = "", temperature: float = 1.0, allowed: bytes = ALLOWED) -> list[str]:
        """``n`` lines the learner finds likely to come next, each beginning with ``start``; ``allowed``: the characters
        it may write (the instructions, and the words of its language)."""
        w = MAX_LINE + 1
        buf = ctypes.create_string_buffer(n * w)
        s = start.encode()
        lib().ulm_write_from(self._h, s, len(s), n, MAX_LINE, allowed, temperature, int(seed) & (2**64 - 1), buf)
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
        _SCRATCH = (lib().ulm_scratch_new(), lib().ulm_mixers_new(2 * MAX_SELECTORS))          # a trial may hold one line more than a frame
    return _SCRATCH


class Streams:
    """A batch of streams, and what learners make of them."""

    def __init__(self, streams, groups=None):
        """``groups``: for each stream the number of its kind; scores by kind are means over its streams."""
        self.data = np.ascontiguousarray(np.concatenate([np.asarray(s, dtype=np.uint8) for s in streams]))
        self.len = np.array([len(s) for s in streams], dtype=np.int32)
        self.n = len(self.len)
        self.groups = np.arange(self.n) if groups is None else np.asarray(groups)
        self._slot, self._sel, self._ref = {}, {}, {}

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

    def refiner(self, prog: str) -> np.ndarray:
        METER.refiner(self.data.size, prog)
        out = np.empty(self.data.size, dtype=np.uint32)
        lib().ulm_refiner(_scratch()[0], prog.encode(), self.data.ctypes.data, self.len.ctypes.data, self.n, out.ctypes.data)
        return out

    def meaning(self, line: str) -> int:
        """Equal for two lines that do the same on these streams."""
        METER.meaning(self.data.size, line)
        mark = sort_of(line)
        m = lib().ulm_meaning(_scratch()[0], line[len(mark):].encode(), self.data.ctypes.data, self.len.ctypes.data, self.n)
        return m ^ {"": 0, "!": 0x5A5A5A5A5A5A5A5A, "#": 0x3C3C3C3C3C3C3C3C}[mark]

    def shorten(self, line: str) -> str:
        """The shortest line, found by deleting instructions, that does the same on these streams."""
        mark = sort_of(line)
        body = line[len(mark):]
        METER.meaning(self.data.size * (2 * len(body) + 1), body[:len(body) // 2 + 1])
        buf = ctypes.create_string_buffer(80)
        lib().ulm_shorten(_scratch()[0], body.encode(), self.data.ctypes.data, self.len.ctypes.data, self.n, buf)
        return mark + buf.value.decode()

    # -- a learner on this batch
    def _column(self, prog: str) -> np.ndarray:
        if prog not in self._slot:
            self._slot[prog] = self.slot(prog)
        return self._slot[prog]

    def set(self, lines) -> np.ndarray:
        """Take a learner; the code length of every stream in bits."""
        self.slots, self.sels, self.refs, self.X = [], [], [], np.zeros((self.data.size * 8, PARTS), dtype=np.int16)
        self.adopt(self.trial(lines))
        return self.base

    def trial(self, lines) -> dict:
        """What another learner would be on this batch: its code lengths are ``["base"]``. The learner at
        hand stays, until the trial is adopted. A slot that is at the same place in both costs nothing."""
        slots, sels = split(lines)
        refs = refiners(lines)
        assert 1 <= len(slots) <= MAX_SLOTS and 1 <= len(sels) <= MAX_SELECTORS and len(refs) <= MAX_REFINERS
        X = self.X.copy()
        METER.copy_columns(self.data.size)
        for i, p in enumerate(slots):
            if i >= len(self.slots) or self.slots[i] != p:
                X[:, i] = self._column(p)
        for p in sels:
            if p not in self._sel:
                self._sel[p] = self.selector(p)
        for p in refs:
            if p not in self._ref:
                self._ref[p] = self.refiner(p)
        t = {"slots": slots, "sels": sels, "refs": refs, "X": X, "R": [self._sel[p] for p in sels], "Q": [self._ref[p] for p in refs],
             **{k: np.empty(self.data.size * 8, dtype=np.float32) for k in ("error", "room", "said")}}
        t["base"] = self._mix(of=t)
        return t

    def adopt(self, trial: dict) -> None:
        for k, v in trial.items():
            setattr(self, k, v)

    def opinions(self, prog: str, use: int) -> np.ndarray:
        """A slot's opinions on the first ``use`` bytes of every stream, 8 a byte, stream after stream."""
        c, at = self._column(prog), np.concatenate([[0], np.cumsum(self.len)]) * 8
        if self.n == 1:
            return c[:8 * use]
        return np.concatenate([c[a:min(b, a + 8 * use)] for a, b in zip(at[:-1], at[1:])])

    def council(self, columns, prices, inside: int, use: int, weight, moves: int, brief: int = 40, most: int = MAX_SLOTS):
        """The learner's own slots (the first ``inside`` of ``columns``) and slots that would join it, each
        given by its opinions on the first ``use`` bytes of every stream, agree on a team: see
        ``ulm_council``. Nothing passes between them but inner products of their opinions, weighed by what
        the learner said, how it erred and how much is still open. Returns the moves, (who joins, who
        leaves or -1, bits saved by all moves so far), and what every newcomer would save alone."""
        n = len(columns)
        METER.council(int(np.minimum(self.len, use).sum()), n, inside, min(brief, n - inside))
        cols = (ctypes.c_void_p * n)(*[c.ctypes.data for c in columns])
        weight, prices = np.asarray(weight, dtype=np.float64), np.asarray(prices, dtype=np.float64)
        joined, left, value = np.empty(moves, dtype=np.int32), np.empty(moves, dtype=np.int32), np.empty(moves, dtype=np.float64)
        alone = np.empty(n, dtype=np.float64)
        m = lib().ulm_council(cols, n, inside, most, brief, self.len.ctypes.data, self.n, use, self.error.ctypes.data, self.room.ctypes.data,
                              self.said.ctypes.data, weight.ctypes.data, prices.ctypes.data, 1.0 / rate_for(most), start_weight(most), moves,
                              joined.ctypes.data, left.ctypes.data, value.ctypes.data, alone.ctypes.data)
        return [(int(a), int(b), float(v)) for a, b, v in zip(joined[:m], left[:m], value[:m])], alone[inside:]

    def forget(self) -> None:
        """Drop the columns of programs that are not the learner's own."""
        self._slot = {p: self._slot[p] for p in self.slots}
        self._sel = {p: self._sel[p] for p in self.sels}
        self._ref = {p: self._ref[p] for p in self.refs}

    def _mix(self, column=None, at: int = PARTS - 1, R=None, Q=None, of: dict | None = None) -> np.ndarray:
        """The code lengths of the learner at hand, with a further column at place ``at`` or with other
        selectors or refiners; or those of a trial, whose error, room and said are written."""
        if of:
            X, slots, R, Q = of["X"], of["slots"], of["R"], of["Q"]
        else:
            X, slots, R, Q = self.X, self.slots, self.R if R is None else R, self.Q if Q is None else Q
        n = len(slots) + (1 if column is not None and at >= len(slots) else 0)
        METER.mix(self.data.size, len(R), chunks(n), len(Q))
        mask = (1 << len(slots)) - 1
        ps = (ctypes.c_void_p * len(R))(*[r[0].ctypes.data for r in R])
        pr = (ctypes.c_void_p * len(R))(*[r[1].ctypes.data for r in R])
        pq = (ctypes.c_void_p * max(1, len(Q)))(*[q.ctypes.data for q in Q])
        bits = np.empty(self.n, dtype=np.float64)
        lib().ulm_mix(_scratch()[1], X.ctypes.data, mask, None if column is None else column.ctypes.data, at, ps, pr, len(R), pq, len(Q),
                      self.data.ctypes.data, self.len.ctypes.data, self.n, start_weight(n), rate_for(n), bits.ctypes.data,
                      *(of[k].ctypes.data if of else None for k in ("error", "room", "said")))
        return bits

    def added(self, line: str) -> np.ndarray:
        """The code lengths with one more line."""
        if line.startswith("!"):
            return self._mix(R=self.R + [self.selector(line[1:])])
        if line.startswith("#"):
            return self._mix(Q=self.Q + [self.refiner(line[1:])])
        return self._mix(self.slot(line))

    def places(self, line: str, frame: Frame = OPEN):
        """Every learner that takes the line in: ``(place, code lengths)``. While the frame has room the
        line is added (place None); a full learner gives up one of its lines of the same sort."""
        if line.startswith("!"):
            col = self.selector(line[1:])
            if len(self.sels) < frame.selectors:
                return [(None, self._mix(R=self.R + [col]))]
            return [(j, self._mix(R=self.R[:j] + [col] + self.R[j + 1:])) for j in range(len(self.sels))]
        if line.startswith("#"):
            col = self.refiner(line[1:])
            if len(self.refs) < frame.refiners:
                return [(None, self._mix(Q=self.Q + [col]))]
            return [(j, self._mix(Q=self.Q[:j] + [col] + self.Q[j + 1:])) for j in range(len(self.refs))]
        col = self.slot(line)
        if len(self.slots) < frame.slots:
            return [(None, self._mix(col))]
        return [(j, self._mix(col, at=j)) for j in range(len(self.slots))]


def placed(lines, line: str, at) -> tuple[str, ...]:
    """The learner with ``line`` in it: added (``at`` None) or in the place of its ``at``-th line of the same sort."""
    parts = {m: [x[len(m):] for x in of_sort(lines, m)] for m in ("", "!", "#")}
    m = sort_of(line)
    own, body = parts[m], line[len(m):]
    parts[m] = own + [body] if at is None else own[:at] + [body] + own[at + 1:]
    return join(parts[""], parts["!"], parts["#"])


def bits(lines, data) -> float:
    """The code length of one stream for a learner that starts from nothing."""
    d = np.asarray(data, dtype=np.uint8).tobytes()
    return Learner(lines, capacity=len(d) + 8).read(d)


def log_ratio(a, b) -> float:
    return float(np.log(a / b))
