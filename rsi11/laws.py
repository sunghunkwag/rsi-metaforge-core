"""The laws: tables of numbers for the system, formulas for the examiner.

A law of ``data/laws.json`` is a published equation over named variables. The system is given a table: 256 rows in which the
variables were drawn at random from the published ranges, with the value of the law. Another 128 rows are kept back; a law
counts as found only if what the system says gives their values. The system is never shown a formula, a name or a unit, and
the order of the variables is shuffled.

The ``sealed`` half is refused unless the registered test asks (``RSI11_REGISTERED=1``).
"""
from __future__ import annotations

import hashlib
import itertools
import json
import os
import re
from functools import lru_cache
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OBSERVED, KEPT_BACK, MAXD = 256, 128, 10
NAMES = {"sin": np.sin, "cos": np.cos, "tan": np.tan, "tanh": np.tanh, "exp": np.exp, "sqrt": np.sqrt, "log": np.log, "ln": np.log,
         "arcsin": np.arcsin, "asin": np.arcsin, "arccos": np.arccos, "acos": np.arccos, "abs": np.abs, "pow": np.power, "div": np.divide,
         "mul": np.multiply, "add": np.add, "sub": np.subtract, "cot": lambda x: 1 / np.tan(x), "n2": np.square, "n3": lambda x: x ** 3, "n4": lambda x: x ** 4,
         "inv": lambda x: 1 / x, "neg": np.negative, "pi": np.pi, "e": np.e}


_WORLD = {"__builtins__": {}, **NAMES}


class Law:
    def __init__(self, entry: dict):
        self.collection, self.name, self.half = entry["collection"], entry["name"], entry["half"]
        self.key = f"{self.collection}/{self.name}"
        self.text = entry["lines"][0].split("=", 1)[1].strip() if entry["lines"] else ""
        words = [w for w in dict.fromkeys(re.findall(r"[A-Za-z_]\w*", self.text)) if w not in NAMES or w in entry["ranges"]]
        ranges = entry["ranges"] or {w: [1.0, 5.0] for w in words}          # none is published for the dynamics: the usual one of the physics
        self.variables = [w for w in ranges if w in words]
        self.ranges = np.array([ranges[w] for w in self.variables], dtype=float).reshape(-1, 2)
        self.unknown = [w for w in words if w not in ranges]
        self.code = compile(self.text, self.key, "eval") if self.text else None

    @property
    def d(self) -> int:
        return len(self.variables)

    def __call__(self, X) -> np.ndarray:
        with np.errstate(all="ignore"):
            return self.of(X, range(self.d))

    def of(self, X, columns) -> np.ndarray:
        """Its value, with variable i in column ``columns[i]`` of X."""
        y = eval(self.code, _WORLD, {v: X[:, j] for v, j in zip(self.variables, columns)})
        return y if isinstance(y, np.ndarray) and y.shape == (len(X),) else np.broadcast_to(np.asarray(y, dtype=float), (len(X),)).copy()

    def table(self, seed: int = 0) -> tuple | None:
        """256 + 128 rows, or None if the law cannot be sampled."""
        if self.code is None or self.unknown or not 1 <= self.d <= MAXD:
            return None
        h = int.from_bytes(hashlib.sha256(f"{self.key}/{seed}".encode()).digest()[:8], "little")
        rng = np.random.default_rng(h)
        order = rng.permutation(self.d)
        n, xs, ys = OBSERVED + KEPT_BACK, [], []
        for _ in range(60):
            X = rng.uniform(self.ranges[:, 0], self.ranges[:, 1], size=(2 * n, self.d))
            y = self(X)
            ok = np.isfinite(y) & (np.abs(y) < 1e12)
            xs.append(X[ok]); ys.append(y[ok])
            if sum(map(len, ys)) >= n:
                break
        X, y = np.concatenate(xs), np.concatenate(ys)
        if len(y) < n or np.ptp(y[:n]) == 0:
            return None
        return X[:n][:, order].copy(), y[:n].copy()


@lru_cache(None)
def _all() -> dict:
    return {law.key: law for law in map(Law, json.loads((HERE / "data" / "laws.json").read_text()))}


def pool(half: str, collection: str | None = None) -> list:
    if half == "sealed" and os.environ.get("RSI11_REGISTERED") != "1":
        raise PermissionError("the sealed laws are for the registered test only")
    return [x for x in _all().values() if x.half == half and (collection is None or x.collection == collection) and x.table() is not None]


# ---------------------------------------------------------------- when two laws are the same thing under other names

def _turn(law: Law, at: float) -> np.ndarray:
    """How much the law answers to each variable where all variables are equal: the same up to order for the same form."""
    x0, h = np.full(law.d, at), 1e-5
    X = np.concatenate([x0 + h * np.eye(law.d), x0 - h * np.eye(law.d)])
    y = law(X)
    g = (y[:law.d] - y[law.d:]) / (2 * h)
    n = np.linalg.norm(g)
    return g / n if np.isfinite(n) and n > 0 else np.full(law.d, np.nan)


def same_form(a: Law, b: Law) -> bool:
    """True if b is a after renaming the variables, up to a straight line in the value, its square, inverse or logarithm."""
    if a.d != b.d:
        return False
    for at in (1.3, 2.1, 0.7):
        ga, gb = _turn(a, at), _turn(b, at)
        if np.isfinite(ga).all() and np.isfinite(gb).all():
            break
    else:
        return False
    if not np.allclose(np.sort(np.abs(ga)), np.sort(np.abs(gb)), atol=1e-5):
        return False
    rng = np.random.default_rng(5)
    X = rng.uniform(0.6, 2.4, size=(80, a.d))
    ya = a(X)
    options = [[j for j in range(b.d) if abs(abs(gb[j]) - abs(ga[i])) < 2e-5] for i in range(a.d)]
    count = 0
    for perm in itertools.product(*options):
        if len(set(perm)) < a.d:
            continue
        count += 1
        if count > 20000:
            break
        Y = np.empty_like(X); Y[:, list(perm)] = X
        yb = b(Y)
        ok = np.isfinite(ya) & np.isfinite(yb)
        if ok.sum() < 20:
            continue
        with np.errstate(all="ignore"):
            guises = [yb, yb ** 2, 1 / yb, 1 / yb ** 2, np.log(np.abs(yb))]
            for u in (ya, ya ** 2, 1 / ya, np.log(np.abs(ya))):
                for v in guises:
                    k = ok & np.isfinite(u) & np.isfinite(v)
                    if k.sum() < 20:
                        continue
                    p, q = u[k] - u[k].mean(), v[k] - v[k].mean()
                    s = (p @ p) * (q @ q)
                    if s > 0 and 1 - (p @ q) ** 2 / s < 1e-9:
                        return True
    return False


# ---------------------------------------------------------------- the published formula as a tree (for the arm that is taught, and for reports)

def tree_of(law: Law) -> tuple:
    """The formula in the system's elementary symbols, variables numbered as in the table that the system sees."""
    import ast

    h = int.from_bytes(hashlib.sha256(f"{law.key}/0".encode()).digest()[:8], "little")
    order = list(np.random.default_rng(h).permutation(law.d))
    place = {v: ("x", order.index(j)) for j, v in enumerate(law.variables)}
    one = {"sin": 10, "cos": 11, "tanh": 12, "exp": 8, "sqrt": 7, "log": 9, "ln": 9, "arcsin": 13, "asin": 13, "neg": 4, "inv": 5, "n2": 6}

    def number(v):
        for c, t in ((1, (1,)), (2, (2,)), (np.pi, (3,))):
            if abs(v - c) < 1e-9:
                return t
        return ("number", float(v))

    def power(t, k):
        if k == 1: return t
        if k == 2: return (6, t)
        if k == 0.5: return (7, t)
        if k < 0: return (5, power(t, -k))
        if k == int(k): return (16, power(t, k - 1), t) if k % 2 else (6, power(t, k / 2))
        return (8, (16, number(k), (9, t)))

    def go(n):
        if isinstance(n, ast.Constant): return number(n.value)
        if isinstance(n, ast.Name): return place[n.id] if n.id in place else number(float(NAMES[n.id]))
        if isinstance(n, ast.UnaryOp):
            return (4, go(n.operand)) if isinstance(n.op, ast.USub) else go(n.operand)
        if isinstance(n, ast.BinOp):
            if isinstance(n.op, ast.Pow):
                try:
                    return power(go(n.left), float(eval(compile(ast.Expression(n.right), "", "eval"), {"__builtins__": {}})))
                except NameError:
                    return (8, (16, go(n.right), (9, go(n.left))))
            return ({ast.Add: 14, ast.Sub: 15, ast.Mult: 16, ast.Div: 17}[type(n.op)], go(n.left), go(n.right))
        f, a = n.func.id, n.args
        if f == "pow": return go(ast.BinOp(a[0], ast.Pow(), a[1]))
        if f in ("div", "mul", "add", "sub"): return ({"div": 17, "mul": 16, "add": 14, "sub": 15}[f], go(a[0]), go(a[1]))
        if f in ("arccos", "acos"): return (15, (17, (3,), (2,)), (13, go(a[0])))
        if f == "abs": return (7, (6, go(a[0])))
        if f == "tan": return (17, (10, go(a[0])), (11, go(a[0])))
        if f == "cot": return (17, (11, go(a[0])), (10, go(a[0])))
        if f in ("n3", "n4"): return power(go(a[0]), int(f[1]))
        return (one[f], go(a[0]))

    return go(ast.parse(law.text, mode="eval").body)


def ask(law: Law, seed: int = 0):
    """The law as something that can be asked, and the ranges in which it can be; variables in the order of the table."""
    h = int.from_bytes(hashlib.sha256(f"{law.key}/{seed}".encode()).digest()[:8], "little")
    order = np.random.default_rng(h).permutation(law.d)
    columns = np.argsort(order).tolist()
    return (lambda X: law.of(X, columns)), law.ranges[order]
