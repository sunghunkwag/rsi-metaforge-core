"""The world: whole quantities of published models of living cells (rsi12/data/), and who may ask about which.

  life     quantities of curated models: what the system gathers its experience on
  screen   quantities of other curated models: on which the system itself chooses between the minds that it made
  sealed   quantities of models that are not curated, none of which is also in a curated model: the panels of the gates. Nobody had read them when the plan was committed. They
           come in twelve parts, by model; every gate takes parts of its own
The parts are read only in a registered run (RSI12_REGISTERED=1).
  physics  the equations of physics and dynamics that RSI-11 used (rsi11/data/laws.json), each in its published ranges: another field, which no mind here meets while it learns
"""
from __future__ import annotations

import ast
import functools
import hashlib
import os

import numpy as np

from rsi12.data import build
from rsi12.engine import Law

PARTS = 12


def _lot(*what) -> int:
    return int(hashlib.sha256(":".join(map(str, ("rsi12", *what))).encode()).hexdigest()[:12], 16)


def _postfix(e: ast.AST, at: dict) -> str:
    """A Python expression in the way of the data files."""
    go = lambda x: _postfix(x, at)
    if isinstance(e, ast.Expression):
        return go(e.body)
    if isinstance(e, ast.Constant):
        return "#%r" % float(e.value)
    if isinstance(e, ast.Name):
        return str(at[e.id]) if e.id in at else {"pi": "#3.141592653589793", "e": "#2.718281828459045"}[e.id]
    if isinstance(e, ast.UnaryOp):
        return go(e.operand) + ("" if isinstance(e.op, ast.UAdd) else " neg")
    if isinstance(e, ast.BinOp):
        return f"{go(e.left)} {go(e.right)} {({ast.Add: '+', ast.Sub: '-', ast.Mult: '*', ast.Div: '/', ast.Pow: '^'})[type(e.op)]}"
    f, x = e.func.id, " ".join(go(a) for a in e.args)
    return f"#1.0 {x} tan /" if f == "cot" else f"{x} {({'log': 'ln', 'ln': 'ln', 'arcsin': 'asin', 'arccos': 'acos'}).get(f, f)}"


@functools.lru_cache(None)
def rows(name: str) -> list:
    if name == "physics":
        from rsi11 import laws as L
        out = []
        for x in L._all().values():
            if x.collection in ("physics", "dynamics"):
                at = {v: j for j, v in enumerate(x.variables)}
                out.append({"name": x.name, "models": [x.key], "d": x.d, "text": _postfix(ast.parse(x.text, mode="eval"), at), "low": x.ranges[:, 0].tolist(), "high": x.ranges[:, 1].tolist()})
        return out
    return build.load(name + ".json.xz")


@functools.lru_cache(None)
def law(pool: str, k: int) -> Law:
    q = rows(pool)[k]
    return Law(q["text"], q["d"], q.get("low", 0.5), q.get("high", 3.0))


@functools.lru_cache(None)
def _models(name: str) -> list:
    """The numbers of the quantities of every model, models in the order of a lot. A quantity that several models have is counted with the first of them (there is no quantity twice)."""
    out = {}
    for k, q in enumerate(rows(name)):
        out.setdefault(q["models"][0], []).append(k)
    return [out[m] for m in sorted(out, key=lambda m: _lot("model", m))]


@functools.lru_cache(None)
def curated() -> dict:
    """life and screen: three quarters and one quarter, by model."""
    life, screen = [], []
    for f in _models("curated"):
        (screen if 3 * len(screen) < len(life) else life).extend(f)
    return {"life": np.array(sorted(life)), "screen": np.array(sorted(screen))}


@functools.lru_cache(None)
def sealed(part: int) -> np.ndarray:
    if os.environ.get("RSI12_REGISTERED") != "1":
        raise PermissionError("the sealed parts are for a registered run")
    return _parts()[part]


@functools.lru_cache(None)
def _parts() -> list:
    """Twelve parts of about the same size, by model, the largest models first."""
    out = [[] for _ in range(PARTS)]
    for f in sorted(_models("uncurated"), key=len, reverse=True):
        min(out, key=len).extend(f)
    return [np.array(sorted(p)) for p in out]


def model_of(pool: str, k: int) -> str:
    return rows(pool)[k]["models"][0]
