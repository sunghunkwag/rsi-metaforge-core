"""Questions that the published models of living cells do not answer: at which level does a substance settle?

A model says how fast substance A changes in all, as a formula. Held at given levels of everything else, A comes to rest where this rate is nothing. That level is the question; no model file has a formula for it. When A's
own rate is linear in A, its level can be written down, put into the rates of the other substances, and the next question is at which level B comes to rest when A has settled too: depth two. And so on, one substance after the
other, as far as the rates stay linear. A question is kept if the rate has one balance and always the same way round at 64 points where all other variables lie between 0.5 and 3 (core/inquire.c, ``one_balance``).

  python -m rsi14.data.levels curated BIOMODELS_DIR      ->  levels.json.xz           (the models that BioModels has curated)
  python -m rsi14.data.levels uncurated NONCURATED.zip   ->  levels_sealed.json.xz    (the others, without every question that is the same function as one in levels.json.xz)

The way through a model (which substance settles first) is drawn by lot, three times. Of questions that are the same function up to the names of their variables one is kept. Only counts are printed.
"""
from __future__ import annotations

import collections
import io
import json
import lzma
import multiprocessing as mp
import os
import sys
import zipfile
from pathlib import Path

import numpy as np

from rsi11.data import biology as B
from rsi12.data import build as D
from rsi14.engine import Law

HERE = Path(__file__).resolve().parent
DEEP, WAYS, TRIES = 9, 3, 12                                     # how deep; ways through a model; substances that are tried for the next step
LONG, LONGER = 1500, 5000                                        # symbols of a rate to begin with, and with others put in


def size(t) -> int:
    return 1 if t[0] in ("v", "n") else 1 + sum(size(k) for k in t[1:])


def has(t, s) -> bool:
    return t == ("v", s) if t[0] in ("v", "n") else any(has(k, s) for k in t[1:])


def put(t, s, g):
    return g if t == ("v", s) else t if t[0] in ("v", "n") else (t[0], *(put(k, s, g) for k in t[1:]))


def law(t):
    at = {v: j for j, v in enumerate(B._names(t, {}))}
    return Law(D._text(t, at), len(at)), at


def linear(l: Law, j: int) -> bool:
    """Is the formula a straight line in variable j?"""
    X = np.random.default_rng(1).uniform(0.5, 3, (4, 1, l.d)).repeat(4, 1)
    X[:, :, j] = [0.5, 1.3, 2.1, 2.9]
    f = l.values(X.reshape(16, -1)).reshape(4, 4)
    if not np.isfinite(f).all():
        return False
    e, top = f[:, 0] - f[:, 1], 1e-9 * np.abs(f).max(1)
    return bool((np.abs(f[:, 1] - f[:, 2] - e) <= top).all() and (np.abs(f[:, 2] - f[:, 3] - e) <= top).all())


def signature(text: str, d: int, j: int, sense: int):
    """The same for two questions that are the same function up to the names of their variables."""
    l, others, out = Law(text, d, solve=(j, sense)), [k for k in range(d) if k != j], [d - 1]
    for b, u in ((1.37, 2.11), (1.83, 1.19)):
        X = np.full((d, d), b)
        X[np.arange(d - 1), others] = u
        v = l.values(X)
        if not np.isfinite(v).all():
            return None
        out += [v[-1], *np.sort(v[:-1])]
    return tuple(float("%.6g" % z) for z in out)


def levels_of(job) -> tuple:
    """(model, its questions: depth, text, variables, substance, sense, is its rate linear in it?)"""
    model, source = job
    sys.setrecursionlimit(20000)
    np.seterr(all="ignore")
    out = []
    try:
        whole = D.quantities(source if isinstance(source, str) else io.BytesIO(source))
    except Exception:
        return model, out
    at_first = {n[12:]: t for n, t in whole if n.startswith("net rate of ") and size(t) <= LONG}
    at_first = {s: t for s, t in at_first.items() if has(t, s)}
    for way in range(WAYS):
        rng, net, depth, fresh = np.random.default_rng([D._lot_of(model) if hasattr(D, "_lot_of") else _number(model), way]), dict(at_first), 0, set()
        while net and depth < DEEP:
            names = [list(net)[k] for k in rng.permutation(len(net))]
            if depth:
                names.sort(key=lambda s: s not in fresh)         # one whose rate the last one has changed
            settled = None
            for s in names[:TRIES]:
                t = net[s]
                if size(t) > LONGER:
                    continue
                l, at = law(t)
                if s not in at or not 3 <= l.d <= 300:
                    continue
                sense = l.sense(at[s], rng.uniform(0.5, 3, (64, l.d)))
                if not sense:
                    continue
                straight = linear(l, at[s])
                if depth == 0 or s in fresh:
                    out.append((depth + 1, l.text, l.d, at[s], sense, straight))
                if straight:
                    settled = s
                    break
            if settled is None:
                break
            t, zero, one = net.pop(settled), ("n", 0.0), ("n", 1.0)
            level, fresh, left = B._plain(("/", put(t, settled, zero), ("-", put(t, settled, zero), put(t, settled, one)))), set(), {}
            for s, u in net.items():
                if has(u, settled):
                    try:
                        u = B._plain(put(u, settled, level))
                    except Exception:
                        continue
                    if size(u) > LONGER or not has(u, s):
                        continue
                    fresh.add(s)
                left[s] = u
            net, depth = left, depth + 1
            if not fresh:
                break
    return model, out


def _number(model: str) -> int:
    import hashlib
    return int(hashlib.sha256(("rsi14 levels:" + model).encode()).hexdigest()[:12], 16)


def _with_signature(job):
    np.seterr(all="ignore")
    depth, text, d, j, sense, straight = job
    return signature(text, d, j, sense)


def build(models: list, had=frozenset()) -> list:
    with mp.get_context("fork").Pool(int(os.environ.get("RSI14_CORES", os.cpu_count() or 1))) as p:
        found = p.map(levels_of, models, chunksize=1)
        flat = [(m, q) for m, o in sorted(found, key=lambda r: r[0]) for q in o]
        keys = p.map(_with_signature, [q for _, q in flat], chunksize=16)
    why, seen = collections.Counter(), {}
    for (m, (depth, text, d, j, sense, straight)), k in zip(flat, keys):
        if k is None or k in had:
            why["no value somewhere" if k is None else "also in the curated models"] += 1
        elif k in seen:
            seen[k]["models"].add(m)
            why["the same function again"] += 1
        else:
            seen[k] = {"text": text, "d": d, "solve": [j, sense], "depth": depth, "linear": straight, "models": {m}}
    out = [{**q, "models": sorted(q["models"])} for q in seen.values()]
    print(len(models), "models,", sum(bool(o) for _, o in found), "with questions;", len(out), "distinct questions; left out:", dict(why))
    n, s = collections.Counter(q["depth"] for q in out), collections.Counter(q["depth"] for q in out if q["linear"])
    print("by depth:", {k: n[k] for k in sorted(n)}, "; share whose rate is linear in the substance itself:", {k: round(s[k] / n[k], 2) for k in sorted(n)})
    d = np.array([q["d"] - 1 for q in out])
    print("variables:", {f"{a}-{b}": int(((d >= a) & (d <= b)).sum()) for a, b in ((2, 3), (4, 5), (6, 7), (8, 10), (11, 15), (16, 20), (21, 30), (31, 50), (51, 100), (101, 300))})
    return out


def save(name: str, rows: list) -> None:
    (HERE / name).write_bytes(lzma.compress(json.dumps(rows, separators=(",", ":")).encode(), preset=9 | lzma.PRESET_EXTREME))
    print(name, (HERE / name).stat().st_size, "bytes")


def load(name: str) -> list:
    return json.loads(lzma.decompress((HERE / name).read_bytes()))


if __name__ == "__main__":
    kind, source = sys.argv[1], Path(sys.argv[2])
    if kind == "curated":
        save("levels.json.xz", build([(f.parent.name, str(f)) for f in sorted((source / "final").glob("*/*_url.xml"))]))
    elif kind == "uncurated":
        had = {signature(q["text"], q["d"], *q["solve"]) for q in load("levels.json.xz")}
        with zipfile.ZipFile(source) as z:
            save("levels_sealed.json.xz", build([(n[:-4], z.read(n)) for n in sorted(z.namelist())], had))
    else:
        raise SystemExit(__doc__)
