"""Changes as programs (rsi14/core/change.c), and the ones that are made by hand.

A program is written in reading order: its way of running (once | until | for w | from v to w), the start, and the body. ``f`` is the given thing with the first variable at what follows, ``g`` with the second, ``ff`` with both.
"""
from __future__ import annotations

import ctypes

import numpy as np

from rsi14.byhand.common import N
from rsi14.engine import lib

LEAF = {"z": -30, "s": -29, "h": -28, "w": -27, "v": -26, "0": -25, "y": -24}
ONE, TWO = 1, 2
OP1 = {"neg": 4, "inv": 5, "sq": 6, "sqrt": 7, "exp": 8, "log": 9, "sin": 10, "cos": 11, "tanh": 12, "asin": 13, "f": 40, "g": 41}
OP2 = {"+": 14, "-": 15, "*": 16, "/": 17, "ff": 42}
HOW = {"once": 0, "until": 1, "for w": 2, "from v to w": 3}
NB = 32
body_t = np.dtype([("n", "i4"), ("root", "i4"), ("op", "i4", NB), ("a", "i4", NB), ("b", "i4", NB)])
prog_t = np.dtype([("loop", "i4"), ("start", body_t), ("body", body_t)])

# by hand: {kind: (act, symbol)}, or (what is worked out first and then called y, act, symbol)
HAND = {
    "root": (("until", "1", "* z sqrt / w f z"), ("until", "1", "* z sqrt / w f z")),
    "level": (("until", "1", "+ z - w f z"), ("until", "1", "+ z - w f z")),
    "level of what falls": (("until", "1", "+ z - f z w"), ("until", "1", "+ z - f z w")),
    "root of what falls": (("until", "1", "* z sqrt / f z w"), ("until", "1", "* z sqrt / f z w")),
    "follow": (("once", "0", "/ - f h f 0 h"), ("for w", "v", "+ z * h g z")),
    "clock": (("until", "v", "* z / v ff w z"), ("once", "0", "/ - ff + w h y v h"), ("for w", "v", "+ z * h ff s z")),      # from which start is it v after w? a step on from there
    "sum": (("once", "0", "/ - f + w h f w h"), ("from v to w", "0", "+ z * h f s")),
}


def body(text: str) -> np.ndarray:
    out, at, words = np.zeros((), body_t), [0], text.split()

    def go() -> int:
        t = words[at[0]]
        at[0] += 1
        op = LEAF.get(t, {"1": ONE, "2": TWO}.get(t, OP1.get(t, OP2.get(t))))
        a = go() if t in OP1 or t in OP2 else 0
        b = go() if t in OP2 else 0
        k = int(out["n"])
        out["op"][k], out["a"][k], out["b"][k], out["n"] = op, a, b, k + 1
        return k
    out["root"] = go()
    assert at[0] == len(words), text
    return out


def prog(p: tuple) -> np.ndarray:
    out = np.zeros((), prog_t)
    out["loop"], out["start"], out["body"] = HOW[p[0]], body(p[1]), body(p[2])
    return out


def use(names=(), after: float = 4000, fresh: float = 1, hand: dict = HAND) -> None:
    """From now on every inquiry can make these changes, a first one as soon as `after` units were spent on a question in vain, and another one when those that were made are expected to take `fresh` times as
    much as a question of that size takes."""
    size = lib().change_sizeof
    size.restype = ctypes.c_longlong
    size, buf = size(), b""
    for n in names:
        none = np.zeros((), prog_t)
        none["loop"] = -1
        b = (none.tobytes() if len(hand[n]) == 2 else b"") + b"".join(prog(p).tobytes() for p in hand[n])
        buf += b + bytes(size - len(b))
    lib().changes_set(ctypes.c_int(len(names)), buf or b"\0", ctypes.c_double(after), ctypes.c_double(fresh))


def used() -> np.ndarray:
    """[change][looked at, fitting, taken up]"""
    out = np.zeros(32, np.int64)
    lib().changes_used(out.ctypes.data_as(ctypes.c_void_p))
    return out.reshape(8, 4)[:, :3]


def loops() -> np.ndarray:
    """Loops over an answer, their rounds; values of G, the rounds that they took."""
    out = np.zeros(4, np.int64)
    lib().loops_used(out.ctypes.data_as(ctypes.c_void_p))
    return out


def values(law, c: int, i: int, j: int, x: np.ndarray) -> tuple:
    """For tests: G of change number c for variable i (and j) at 16 rows of values x [variable, 16]: (values, how far off they may be, units)."""
    y, e, x, P = np.zeros(16), np.zeros(16), np.ascontiguousarray(x, float), ctypes.POINTER(ctypes.c_double)
    f = lib().change_values
    f.restype = ctypes.c_longlong
    u = f(ctypes.byref(law.c), c, i, j, x.ctypes.data_as(P), y.ctypes.data_as(P), e.ctypes.data_as(P))
    return y, e, int(u)
