"""Three questions that the published rate laws of living cells do not answer: where does the substance settle, how much is there after a time, how much goes through in all?

A model file says how fast one process goes. Here one substance that the process uses up (or makes) and on which its rate depends sits in a vessel: it comes in at a constant rate u and flows out in proportion, k * A, so that it
changes by f(A) = u - k * A - v(A, ..) (or + v). Asked is

  level   where A comes to rest: the A at which f is nothing                           solve = [j, 1 or -1]
  course  how much A there is a time t after there was a; t is the last variable       solve = [j, 2]        variable j is the start a
  total   the integral of v over A from a to b; b is the last variable                  solve = [j, 3]        variable j is a

  dose    the course under an inflow that fades, u * exp(-c * t), as from a dose that was taken: how much A there is a time t after there was a     solve = [j, 4]        (a file of its own; the formula's last variable is the clock)

  python -m rsi14.data.vessel curated BIOMODELS_DIR     ->  vessel.json.xz
  python -m rsi14.data.vessel dose BIOMODELS_DIR        ->  dose.json.xz

Everything else is as in rsi12/data/build.py: a symbol of the model is a variable, and so is a number that is not a whole number up to ten or one half; laws with 2 to 10 variables; of questions that are the same function up to the names of their
variables one is kept; left out (and counted) is what has no value at one of 64 points where all variables lie between 0.5 and 3, and a level that is not the only one or not always the same way round. Only counts are printed.
"""
from __future__ import annotations

import collections
import io
import json
import multiprocessing as mp
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

from rsi11.data import biology as B
from rsi12.data import build as D
from rsi14.data.levels import load, save
from rsi14.engine import Law

ASK = {"course": 2, "total": 3, "dose": 4}
DOSE = False


def processes(source) -> list:
    """[(rate as a formula, its variables, substance, 1: made, -1: used up)] of one model."""
    root, functions, out = ET.parse(source).getroot(), {}, []
    for f in root.iter():
        if B._tag(f) == "functionDefinition":
            lam = next((x for x in f.iter() if B._tag(x) == "lambda"), None)
            if lam is not None:
                k = list(lam)
                functions[f.get("id")] = ([(x[0].text or "").strip() for x in k[:-1]], k[-1])
    still = {s.get("id") for s in root.iter() if B._tag(s) == "species" and "true" in (s.get("boundaryCondition"), s.get("constant"))}
    for r in (x for x in root.iter() if B._tag(x) == "reaction"):
        law = next((x for x in r.iter() if B._tag(x) == "kineticLaw"), None)
        v = None if law is None else D._formula(law, {}, functions)
        if v is None:
            continue
        v = B._plain(v)
        names = list(B._names(v, {}))
        if not 2 <= len(names) <= 10 or D._size(v) > 400:
            continue
        side = collections.Counter()
        for s, sign in (("listOfReactants", -1), ("listOfProducts", 1)):
            for ref in (x for l in r if B._tag(l) == s for x in l if B._tag(x) == "speciesReference"):
                side[ref.get("species")] += sign
        out += [(v, names, s, 1 if n > 0 else -1) for s, n in side.items() if n and s in names and s not in still]
    return out


def signature(l: Law, j: int):
    """The same for two questions that are the same function up to the names of their variables (a start and an end keep their places)."""
    fixed = [] if l.solve[1] in (1, -1) else [j, l.d - 1]
    others, out = [k for k in range(l.d) if k != j and k not in fixed], [l.solve[1] if fixed else 1, l.d]
    for b, u in ((1.37, 2.11), (1.83, 1.19)):
        X = np.full((l.d + 1, l.d), b)
        if fixed:
            X[:, fixed[1]] = 2.39
        for i, k in enumerate(others + fixed):
            X[i, k] = u
        v = l.values(X[:len(others) + len(fixed) + 1])
        if not np.isfinite(v).all():
            return None
        out += [v[-1], *np.sort(v[:len(others)]), *v[len(others):-1]]
    return tuple(float("%.6g" % z) for z in out)


def questions_of(job) -> tuple:
    model, source = job
    sys.setrecursionlimit(20000)
    np.seterr(all="ignore")
    out, why = [], collections.Counter()
    try:
        found = processes(source if isinstance(source, str) else io.BytesIO(source))
    except Exception as e:
        return model, out, {"model: " + type(e).__name__: 1}
    met = set()
    for v, names, s, sign in found:
        m, j = len(names), names.index(s)
        at = {n: i for i, n in enumerate(names)}
        rate = D._text(v, at)
        if (rate, j, sign) in met:
            continue
        met.add((rate, j, sign))
        f = f"{m} {m + 1} {j} * - {rate} {'+' if sign > 0 else '-'}"
        X = np.random.default_rng(1).uniform(0.5, 3, (64, m + 3))
        sense = Law(f, m + 2).sense(j, X[:, :m + 2])
        three = ("level", f, m + 2, (j, sense)), ("course", f, m + 3, (j, 2)), ("total", rate, m + 1, (j, 3))
        fading = f"{m} {m + 2} {m + 3} * neg exp * {m + 1} {j} * - {rate} {'+' if sign > 0 else '-'}"
        for ask, text, d, solve in ((("dose", fading, m + 4, (j, 4)),) if DOSE else three):
            if ask == "level" and not sense:
                why["level: none, several, or not always the same way round"] += 1
                continue
            l = Law(text, d, solve=solve)
            y = l.values(X[:, :d])
            if not np.isfinite(y).all() or np.ptp(y) <= 1e-9 * np.abs(y).max():
                why[ask + ": no value somewhere"] += 1
                continue
            k = signature(l, j)
            if k is None:
                why[ask + ": no value somewhere"] += 1
                continue
            out.append((k, {"text": text, "d": d, "solve": list(solve), "ask": ask, "process": "makes" if sign > 0 else "uses up"}))
    return model, out, dict(why)


def build(models: list, had=frozenset()) -> list:
    with mp.get_context("fork").Pool(int(os.environ.get("RSI14_CORES", os.cpu_count() or 1))) as p:
        found = sorted(p.map(questions_of, models, chunksize=1), key=lambda r: r[0])
    why, seen = collections.Counter(), {}
    for m, qs, w in found:
        why.update(w)
        for k, q in qs:
            if k in had:
                why["also in the curated models"] += 1
            elif k in seen:
                seen[k]["models"].add(m)
                why["the same function again"] += 1
            else:
                seen[k] = {**q, "models": {m}}
    out = [{**q, "models": sorted(q["models"])} for q in seen.values()]
    print(len(models), "models,", sum(bool(q) for _, q, _ in found), "with questions;", len(out), "distinct questions; left out:", dict(why))
    for a in ("dose",) if DOSE else ("level", "course", "total"):
        d = [q["d"] - (a == "level") for q in out if q["ask"] == a]
        print(a, len(d), "variables:", dict(sorted(collections.Counter(d).items())))
    return out


if __name__ == "__main__":
    kind, source = sys.argv[1], Path(sys.argv[2])
    if kind not in ("curated", "dose"):
        raise SystemExit(__doc__)
    DOSE = kind == "dose"
    save("dose.json.xz" if DOSE else "vessel.json.xz", build([(f.parent.name, str(f)) for f in sorted((source / "final").glob("*/*_url.xml"))]))
