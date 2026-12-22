"""Reads the rate laws out of the curated models of BioModels (SBML files): the laws that people published for how fast the processes of living cells go.

Every kinetic law, assignment rule and rate rule is written as a formula over its symbols; function definitions are written out. A symbol of the
model (a substance, a parameter, a compartment) is a variable, and so is a number that is not a whole number up to ten or one half: which numbers a
modeller typed in and which got a name is no property of the law. Of laws that are the same function up to the names of their variables one is
kept; ``uses`` counts how often it was written, ``models`` in how many models. Left out: laws with fewer than 2 or more than 10 variables, and
those that cannot be worked out at all points where the variables lie between 1 and 3 (the reasons are printed).
"""
from __future__ import annotations

import collections
import hashlib
import itertools
import math
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

BINARY = {"divide": "/", "power": "^"}
UNARY = ("exp", "ln", "sin", "cos", "tan", "tanh", "abs")
APPLY = {"+": lambda a, b: a + b, "-": lambda a, b: a - b, "*": lambda a, b: a * b, "/": lambda a, b: a / b, "^": lambda a, b: np.power(np.asarray(a, float), b),
         "neg": lambda a: -a, "exp": np.exp, "ln": np.log, "sqrt": np.sqrt, "sin": np.sin, "cos": np.cos, "tan": np.tan, "tanh": np.tanh, "abs": np.abs}


class Skip(Exception):
    pass


def _tag(e) -> str:
    return e.tag.split("}")[-1]


def _number(e) -> float:
    kind = e.get("type", "real")
    if kind in ("e-notation", "rational"):
        parts = [(e.text or "").strip()] + [(c.tail or "").strip() for c in e]
        a, b = float(parts[0]), float(parts[-1])
        return a * 10 ** b if kind == "e-notation" else a / b
    return float("".join(e.itertext()).strip())


def _tree(e, given: dict, functions: dict, depth: int = 0) -> tuple:
    if depth > 40:
        raise Skip("too deep")
    down = lambda x: _tree(x, given, functions, depth + 1)
    n = _tag(e)
    if n == "math":
        if len(e) != 1:
            raise Skip("math")
        return down(e[0])
    if n == "semantics":
        return down(e[0])
    if n == "ci":
        name = (e.text or "").strip()
        return given.get(name, ("v", name))
    if n == "cn":
        return ("n", _number(e))
    if n == "pi":
        return ("n", 3.141592653589793)
    if n == "exponentiale":
        return ("n", 2.718281828459045)
    if n == "csymbol":
        if "time" in e.get("definitionURL", ""):
            return ("v", "time")
        if "avogadro" in e.get("definitionURL", ""):
            return ("n", 6.02214179e23)
        raise Skip("csymbol")
    if n != "apply":
        raise Skip(n)
    o, args = _tag(e[0]), list(e)[1:]
    if o == "ci":
        name = (e[0].text or "").strip()
        if name not in functions:
            raise Skip("function")
        names, body = functions[name]
        if len(names) != len(args):
            raise Skip("arguments")
        return _tree(body, dict(zip(names, map(down, args))), functions, depth + 1)
    base = next((down(x[0]) for x in args if _tag(x) in ("degree", "logbase")), None)
    rest = [down(x) for x in args if _tag(x) not in ("degree", "logbase")]
    if o == "root":
        return ("sqrt", rest[0]) if base is None or base == ("n", 2.0) else ("^", rest[0], ("/", ("n", 1.0), base))
    if o == "log":
        return ("/", ("ln", rest[0]), ("ln", base or ("n", 10.0)))
    if o == "minus":
        return ("neg", rest[0]) if len(rest) == 1 else ("-", *rest)
    if o in ("plus", "times"):
        if not rest:
            raise Skip("empty")
        t = rest[0]
        for x in rest[1:]:
            t = ("+" if o == "plus" else "*", t, x)
        return t
    if o in BINARY:
        return (BINARY[o], *rest)
    if o in UNARY:
        return (o, *rest)
    raise Skip(o)


def _laws(path: Path):
    root, functions = ET.parse(path).getroot(), {}
    for f in root.iter():
        if _tag(f) == "functionDefinition":
            for lam in (x for x in f.iter() if _tag(x) == "lambda"):
                k = list(lam)
                functions[f.get("id")] = ([(x[0].text or "").strip() for x in k[:-1]], k[-1])
                break
    for k in root.iter():
        if _tag(k) in ("kineticLaw", "assignmentRule", "rateRule"):
            m = [x for x in k if _tag(x) == "math"]
            if m:
                try:
                    yield _tree(m[0], {}, functions), None
                except (Skip, ValueError, RecursionError, IndexError, TypeError) as why:
                    yield None, str(why)


def _literal(v: float) -> tuple:
    return ("n", float(v)) if abs(v - round(v)) < 1e-12 and abs(v) <= 10 or v == 0.5 else ("v", "#%r" % v)


def _plain(t: tuple) -> tuple:
    if t[0] == "v":
        return t
    if t[0] == "n":
        return _literal(t[1])
    k = [_plain(x) for x in t[1:]]
    if all(x[0] == "n" for x in k):
        try:
            v = float(_value((t[0], *k), {}))
            if math.isfinite(v):
                return _literal(v)
        except Exception:
            pass
    return (t[0], *k)


def _value(t: tuple, given: dict):
    return given[t[1]] if t[0] == "v" else t[1] if t[0] == "n" else APPLY[t[0]](*(_value(x, given) for x in t[1:]))


def _names(t: tuple, out: dict) -> dict:
    if t[0] == "v":
        out.setdefault(t[1], len(out))
    elif t[0] != "n":
        for x in t[1:]:
            _names(x, out)
    return out


def _signature(t: tuple, names: list):
    """The same for two formulas if they are the same function up to the names (values where all, all but one, and all but two variables are alike);
    None if the formula has no value somewhere, or always the same one."""
    d = len(names)
    f = lambda X: np.broadcast_to(np.asarray(_value(t, {n: X[:, j] for j, n in enumerate(names)}), float), (len(X),))
    y = f(np.random.default_rng(1).uniform(1, 3, (64, d)))
    if not np.isfinite(y).all() or np.ptp(y) <= 1e-9 * np.abs(y).max():
        return None
    out = []
    for b, u, w in ((1.37, 2.11, 1.73), (1.83, 1.19, 2.57)):
        X, one = np.full((1, d), b), np.full((d, d), b)
        one[np.arange(d), np.arange(d)] = u
        pairs = list(itertools.permutations(range(d), 2))
        two = np.full((len(pairs), d), b)
        for i, (p, q) in enumerate(pairs):
            two[i, p], two[i, q] = u, w
        out += [f(X)[0], *sorted(f(one)), *sorted(f(two))]
    return (d, *(float("%.6g" % z) for z in out))


def _text(t: tuple, names: dict) -> str:
    if t[0] == "v":
        return names[t[1]]
    if t[0] == "n":
        s = repr(int(t[1]) if t[1] == int(t[1]) else t[1])
        return s if t[1] >= 0 else f"({s if t[1] != int(t[1]) else repr(t[1])})"
    if t[0] == "neg":
        return f"(-{_text(t[1], names)})"
    if len(t) == 2:
        return f"{'log' if t[0] == 'ln' else t[0]}({_text(t[1], names)})"
    return f"({_text(t[1], names)}{'**' if t[0] == '^' else t[0]}{_text(t[2], names)})"


def read(root: Path, most: int = 10) -> list:
    """The laws of all ``final/BIOMD*/BIOMD*_url.xml`` below ``root``, those that were written most often first."""
    np.seterr(all="ignore")
    seen, why = {}, collections.Counter()
    for f in sorted((root / "final").glob("*/*_url.xml")):
        for t, reason in _laws(f):
            if t is None:
                why[reason] += 1
                continue
            t = _plain(t)
            names = list(_names(t, {}))
            if not 2 <= len(names) <= 12:
                why["fewer than 2 or more than 12 variables"] += 1
                continue
            try:
                key = _signature(t, names)
            except Exception as e:
                why[type(e).__name__] += 1
                continue
            if key is None:
                why["no value somewhere, or always the same"] += 1
            elif key in seen:
                seen[key][0] += 1
                seen[key][1].add(f.parent.name)
            else:
                seen[key] = [1, {f.parent.name}, t, names]
    print("rate laws left out:", dict(why.most_common()))
    out = []
    for uses, models, t, names in sorted(seen.values(), key=lambda v: -v[0]):
        if len(names) <= most:
            text = _text(t, {v: f"v{i + 1}" for i, v in enumerate(names)})
            out.append({"collection": "biology", "name": "B" + hashlib.sha256(text.encode()).hexdigest()[:10], "lines": ["y=" + text],
                        "ranges": {f"v{i + 1}": [0.5, 3.0] for i in range(len(names))}, "uses": uses, "models": len(models)})
    return out
