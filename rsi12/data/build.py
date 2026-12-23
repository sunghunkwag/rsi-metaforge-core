"""Whole quantities of published models of living cells: how fast every substance changes in all, and every other quantity that a model gives a formula for.

A model says how fast each process goes, and defines other quantities by formulas (rules, functions). Here all of that is written out: the net rate of a substance is the sum over
all processes that make or use it, with the rates, rules and functions put in. So one quantity can depend on two or on three hundred variables. A symbol of the
model (a substance, a parameter, a compartment) is a variable, and so is a number that is not a whole number up to ten or one half. Of quantities that are the same function up to
the names of their variables one is kept. Left out (and counted): quantities with fewer than 2 or more than 300 variables or more than 4000 symbols, and those that
have no value at one of 64 points where all variables lie between 0.5 and 3, or always the same one.

  python -m rsi12.data.build curated BIOMODELS_DIR        ->  curated.json.xz      (the models that BioModels has curated)
  python -m rsi12.data.build uncurated NONCURATED.zip     ->  uncurated.json.xz    (the others, without every quantity that is also in curated.json.xz)

Only counts are printed. See SOURCES.md.
"""
from __future__ import annotations

import collections
import io
import json
import lzma
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import numpy as np

from rsi11.data import biology as B

HERE = Path(__file__).resolve().parent
BAD = (B.Skip, ValueError, RecursionError, IndexError, TypeError)


def _put(t, given, depth=0):
    if depth > 60:
        raise B.Skip("circular")
    if t[0] == "v":
        return _put(given[t[1]], given, depth + 1) if t[1] in given else t
    return t if t[0] == "n" else (t[0], *(_put(k, given, depth) for k in t[1:]))


def _size(t) -> int:
    return 1 if t[0] in ("v", "n") else 1 + sum(_size(k) for k in t[1:])


def _formula(e, given, functions):
    m = next((x for x in e if B._tag(x) == "math"), None)
    if m is None:
        return None
    try:
        return B._tree(m, given, functions)
    except BAD:
        return None


def quantities(source) -> list:
    """[(name, formula)] of one model."""
    root, functions = ET.parse(source).getroot(), {}
    for f in root.iter():
        if B._tag(f) == "functionDefinition":
            lam = next((x for x in f.iter() if B._tag(x) == "lambda"), None)
            if lam is not None:
                k = list(lam)
                functions[f.get("id")] = ([(x[0].text or "").strip() for x in k[:-1]], k[-1])
    model = next(x for x in root.iter() if B._tag(x) == "model")
    substances = {s.get("id"): s for s in model.iter() if B._tag(s) == "species"}
    rules, rates, net = {}, {}, collections.defaultdict(list)
    for k in model.iter():
        if B._tag(k) in ("assignmentRule", "rateRule") and any(B._tag(x) == "math" for x in k):
            (rules if B._tag(k) == "assignmentRule" else rates)[k.get("variable")] = _formula(k, {}, functions)
    for i, r in enumerate(x for x in model.iter() if B._tag(x) == "reaction"):
        law = next((x for x in r.iter() if B._tag(x) == "kineticLaw"), None)
        own = {} if law is None else {p.get("id"): ("v", f"{p.get('id')}@{i}") for p in law.iter() if B._tag(p) in ("parameter", "localParameter")}
        rate = None if law is None else _formula(law, own, functions)
        for side, sign in (("listOfReactants", -1), ("listOfProducts", 1)):
            for ref in (x for l in r if B._tag(l) == side for x in l if B._tag(x) == "speciesReference"):
                try:
                    n = float(ref.get("stoichiometry", "1"))
                except ValueError:
                    n = None
                if any(B._tag(c) == "stoichiometryMath" for c in ref):
                    n = None
                net[ref.get("species")].append((sign, n, rate))
    rules, out = {k: v for k, v in rules.items() if v is not None}, []
    for s, terms in net.items():
        e = substances.get(s)
        if e is None or e.get("boundaryCondition") == "true" or e.get("constant") == "true" or s in rules or any(v is None or n is None for _, n, v in terms):
            continue
        times, t = collections.OrderedDict(), None
        for sign, n, v in terms:
            times[v] = times.get(v, 0) + sign * n
        for v, n in times.items():
            if n:
                a = v if abs(n) == 1 else ("*", ("n", abs(n)), v)
                t = (("neg", a) if n < 0 else a) if t is None else (("+" if n > 0 else "-"), t, a)
        if t is not None:
            out.append(("net rate of " + s, t))
    out += [("rate rule " + k, v) for k, v in rates.items() if v is not None] + [("rule " + k, v) for k, v in rules.items()]
    whole = []
    for name, t in out:
        try:
            whole.append((name, B._plain(_put(t, rules))))
        except (B.Skip, RecursionError):
            pass
    return whole


def _signature(t, names):
    """The same for two quantities that are the same function up to the names of their variables; a word if the quantity is of no use."""
    d = len(names)
    f = lambda X: np.broadcast_to(np.asarray(B._value(t, {n: X[:, j] for j, n in enumerate(names)}), float), (len(X),))
    y = f(np.random.default_rng(1).uniform(0.5, 3, (64, d)))
    if not np.isfinite(y).all():
        return "no value somewhere"
    if np.ptp(y) <= 1e-9 * np.abs(y).max():
        return "always the same value"
    out = [d]
    for b, u in ((1.37, 2.11), (1.83, 1.19)):
        X = np.full((d + 1, d), b)
        X[np.arange(d), np.arange(d)] = u
        v = f(X)
        out += [v[-1], *np.sort(v[:-1])]
    return tuple(float("%.6g" % z) for z in out)


def _text(t, at) -> str:
    out = []
    def go(t):
        if t[0] == "v":
            out.append(str(at[t[1]]))
        elif t[0] == "n":
            out.append("#%r" % float(t[1]))
        else:
            for k in t[1:]:
                go(k)
            out.append(t[0])
    go(t)
    return " ".join(out)


def signature_of(text: str, d: int):
    """The signature of a quantity that is written in the file's way."""
    from rsi12.engine import OPS
    st = []
    for w in text.split():
        if w[0] == "#":
            st.append(("n", float(w[1:])))
        elif w in OPS:
            k = 2 if w in "+-*/^" else 1
            args = st[-k:]
            del st[-k:]
            st.append((w, *args))
        else:
            st.append(("v", int(w)))
    return _signature(st[0], list(range(d)))


def build(models, had=frozenset()):
    """``models``: (name, source) of every model."""
    np.seterr(all="ignore")
    why, seen, read = collections.Counter(), {}, 0
    for model, source in models:
        try:
            whole = quantities(source)
        except Exception as e:
            why["model: " + type(e).__name__] += 1
            continue
        read += bool(whole)
        for name, t in whole:
            n, names = _size(t), list(B._names(t, {}))
            if n > 4000 or not 2 <= len(names) <= 300:
                why["more than 4000 symbols" if n > 4000 else "fewer than 2 or more than 300 variables"] += 1
                continue
            try:
                k = _signature(t, names)
            except Exception as e:
                k = "value: " + type(e).__name__
            if isinstance(k, str) or k in had:
                why[k if isinstance(k, str) else "also in the curated models"] += 1
                continue
            if k in seen:
                seen[k]["models"].add(model)
            else:
                seen[k] = {"name": name, "models": {model}, "d": len(names), "symbols": n, "text": _text(t, {v: j for j, v in enumerate(names)})}
    out = [{**q, "models": sorted(q["models"])} for q in seen.values()]
    print(read, "models with quantities;", len(out), "distinct quantities; left out:", dict(why))
    d = np.array([q["d"] for q in out])
    print("variables:", {f"{a}-{b}": int(((d >= a) & (d <= b)).sum()) for a, b in ((2, 3), (4, 5), (6, 7), (8, 10), (11, 15), (16, 20), (21, 30), (31, 50), (51, 100), (101, 300))})
    return out


def save(name: str, rows: list) -> None:
    (HERE / name).write_bytes(lzma.compress(json.dumps(rows, separators=(",", ":")).encode(), preset=9 | lzma.PRESET_EXTREME))
    print(name, (HERE / name).stat().st_size, "bytes")


def load(name: str) -> list:
    return json.loads(lzma.decompress((HERE / name).read_bytes()))


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    kind, source = sys.argv[1], Path(sys.argv[2])
    if kind == "curated":
        save("curated.json.xz", build((f.parent.name, str(f)) for f in sorted((source / "final").glob("*/*_url.xml"))))
    elif kind == "uncurated":
        np.seterr(all="ignore")
        had = {signature_of(q["text"], q["d"]) for q in load("curated.json.xz")}
        with zipfile.ZipFile(source) as z:
            save("uncurated.json.xz", build(((n[:-4], io.BytesIO(z.read(n))) for n in sorted(z.namelist())), had))
    else:
        raise SystemExit(__doc__)
