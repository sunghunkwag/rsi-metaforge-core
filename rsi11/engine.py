"""RSI-11 from Python: ``core/seek.c``, compiled on first use with the system's C compiler."""
from __future__ import annotations

import ctypes
import hashlib
import os
import subprocess
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "core" / "seek.c"
FLAGS = ["-O3", "-march=native", "-mprefer-vector-width=512", "-ffp-contract=off", "-fno-math-errno", "-fno-trapping-math",
         "-shared", "-fPIC", "-Wno-psabi"]
SYMBOLS = ["x", "1", "2", "pi", "neg", "inv", "sq", "sqrt", "exp", "log", "sin", "cos", "tanh", "asin", "add", "sub", "mul", "div", "w"]
ARITY = [0, 0, 0, 0] + [1] * 10 + [2] * 4 + [0]
VAR, ADD, SUB, MUL, DIV, WORD = 0, 14, 15, 16, 17, 18
_LIB = None


def _build() -> Path:
    cpu = next((line for line in open("/proc/cpuinfo") if line.startswith("flags")), "") if os.path.exists("/proc/cpuinfo") else ""
    tag = hashlib.sha256(SOURCE.read_bytes() + " ".join(FLAGS).encode() + cpu.encode()).hexdigest()[:16]
    out = Path(os.environ.get("RSI11_BUILD_DIR", HERE / "core" / "_build"))
    out.mkdir(parents=True, exist_ok=True)
    so = out / f"libseek_{tag}.so"
    if not so.exists():
        tmp = out / f"libseek_{tag}.{os.getpid()}.tmp"
        subprocess.run(["gcc", *FLAGS, "-o", str(tmp), str(SOURCE), "-lm"], check=True)
        os.replace(tmp, so)
    return so


def lib():
    global _LIB
    if _LIB is None:
        _LIB = ctypes.CDLL(str(_build()))
        _LIB.seek_sizeof.restype = ctypes.c_longlong
    return _LIB


MAXS, MAXA, MAXC, MAXI, NPRIM, MAXD, P = (int(lib().seek_sizeof(k)) for k in range(1, 8))
tongue_t = np.dtype([("nsym", "<i4"), ("arity", "<i4", MAXS), ("ni", "<i4", MAXS), ("op", "<i4", (MAXS, MAXI)), ("a", "<i4", (MAXS, MAXI)),
                     ("b", "<i4", (MAXS, MAXI)), ("cost", "<i4", (MAXS + 1, MAXA, MAXS)), ("var_cost", "<i4"), ("word_cost", "<i4"), ("again", "<i4")])
assert tongue_t.itemsize == int(lib().seek_sizeof(0)) and NPRIM == len(SYMBOLS)
_ptr = lambda a: a.ctypes.data_as(ctypes.c_void_p)


ROOM = 1_500_000                             # lists that a search may keep at each end


def seek(tongue: np.ndarray, X: np.ndarray, y: np.ndarray, budget: int, about=(), group=None, fine: float = 1e-7, share: float = 0.15) -> dict:
    """An expression that is the law of the table, found in the order of ``tongue``; ``units``: what it took. The last ``len(about)``
    columns of X are words; ``about[j]``: the set of variables (as bits) that word j speaks of. With ``group`` (one number a row) the two
    free numbers of the line may differ from group to group."""
    X, y = np.ascontiguousarray(X, dtype=np.float64), np.ascontiguousarray(y, dtype=np.float64)
    room, about = int(min(ROOM, max(1_000, budget * share))), np.array([*about, 0], dtype=np.int32)
    if group is not None:
        group = np.ascontiguousarray(group, dtype=np.int32)
        assert (group[:P] == np.arange(P) % 4).all()
    when, n = ctypes.c_longlong(0), ctypes.c_int(0)
    ans, line, stats, lev = np.zeros(400, np.int32), np.zeros(2), np.zeros(6, np.int64), np.zeros(2, np.int32)
    c0 = time.thread_time()
    r = lib().seek(_ptr(tongue), ctypes.c_int(len(y)), ctypes.c_int(X.shape[1] - len(about) + 1), ctypes.c_int(len(about) - 1), _ptr(about), _ptr(X), _ptr(y),
                   ctypes.c_int(0 if group is None else int(group.max()) + 1), None if group is None else _ptr(group), ctypes.c_double(fine), ctypes.c_longlong(int(budget)), ctypes.c_int(room), ctypes.c_int(room),
                   ctypes.c_double(share), ctypes.byref(when), _ptr(ans), ctypes.byref(n), _ptr(line), _ptr(lev), _ptr(stats))
    if r < 0:
        raise ValueError("the table cannot be searched")
    return {"found": bool(r), "units": int(when.value), "said": ans[:n.value].tolist(), "line": line.tolist(), "levels": lev.tolist(),
            "tried": int(stats[1]), "kept": int(stats[2]), "shells": int(stats[3]), "cpu": time.thread_time() - c0}


# ---------------------------------------------------------------- expressions as trees

A_LINE, A_NUMBER = -100, -101


def tree_of(said: list, arity, line, own: int = 99) -> tuple:
    """From reading order to a tree: ("x", j), ("w", j) for word j (columns from ``own`` on), ("line", a, b, tree) for a * tree + b,
    ("number", b), or (symbol, places...)."""
    def read(i):
        k = said[i]
        if k == A_LINE:
            t, i = read(i + 1)
            return ("line", line[0], line[1], t), i
        if k == A_NUMBER:
            return ("number", line[1]), i + 1
        if k < 0:
            return (("x", -1 - k) if -1 - k < own else ("w", -1 - k - own)), i + 1
        kids, i = [], i + 1
        for _ in range(arity[k]):
            t, i = read(i)
            kids.append(t)
        return (k, *kids), i
    return read(0)[0]


_F = {4: lambda a: -a, 5: lambda a: 1 / a, 6: lambda a: a * a, 7: np.sqrt, 8: np.exp, 9: np.log, 10: np.sin, 11: np.cos, 12: np.tanh, 13: np.arcsin,
      14: lambda a, b: a + b, 15: lambda a, b: a - b, 16: lambda a, b: a * b, 17: lambda a, b: a / b}


def value(tree: tuple, X: np.ndarray) -> np.ndarray:
    """The values of a tree of elementary symbols, in double precision."""
    s = tree[0]
    if s == "x":
        return X[:, tree[1]]
    if s == "number":
        return np.full(len(X), tree[1])
    if s in (1, 2, 3):
        return np.full(len(X), {1: 1.0, 2: 2.0, 3: np.pi}[s])
    with np.errstate(all="ignore"):
        if s == "line":
            return tree[1] * value(tree[3], X) + tree[2]
        return _F[s](*(value(t, X) for t in tree[1:]))


def write(tree: tuple, names=None) -> str:
    s = tree[0]
    if s == "x":
        return names[tree[1]] if names else f"x{tree[1] + 1}"
    if s == "w":
        return f"w{tree[1] + 1}"
    if s == "hole":
        return "ABCD"[tree[1]]
    if s == "number":
        return f"{tree[1]:.6g}"
    if s == "line":
        a, b, t = tree[1], tree[2], write(tree[3], names)
        a = "" if abs(a - 1) < 1e-9 else f"{a:.6g}*"
        return f"{a}{t}" if abs(b) < 1e-9 * max(1.0, abs(tree[1])) else f"({a}{t} {'+' if b > 0 else '-'} {abs(b):.6g})"
    if s in (1, 2, 3):
        return SYMBOLS[s]
    f, args = SYMBOLS[s], [write(t, names) for t in tree[1:]]
    if f in ("inv", "div", "sq") and _loose(args[-1], f == "sq"):
        args[-1] = f"({args[-1]})"
    return {"neg": "(-{0})", "inv": "(1/{0})", "sq": "{0}^2", "add": "({0} + {1})", "sub": "({0} - {1})", "mul": "{0}*{1}", "div": "({0}/{1})"}.get(f, f + "({0})").format(*args)


def _loose(text: str, power: bool) -> bool:
    """Does it need brackets under a fraction line, or (``power``) in front of an exponent: is there a product, a sign, or another exponent outside of all brackets?"""
    depth = 0
    for i, c in enumerate(text):
        depth += (c == "(") - (c == ")")
        if depth == 0 and (c == "*" or (power and (c == "^" or (c == "-" and i == 0)))):
            return True
    return False