"""The repository's own earlier task on physical laws under its own conditions (``rsi6/environments/regression.py``: the SRSD-Feynman data): 256 given rows, no
asking for others, predictions for 128 query rows, scored by the coefficient of determination cut to [0, 1]. Here a mind has nothing but its tongue: it looks
for one sentence for the whole table. Where it finds none it predicts the mean of the observed values, which scores 0.

    python -m rsi11.passive DIR OUT.json        # DIR: what the jobs of a run left behind
"""
from __future__ import annotations

import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from rsi11 import engine as E, tongue as T

ENV = None


def load(record: dict) -> T.Tongue:
    """The tongue that ``run.record`` wrote down."""
    t = T.Tongue()
    if not record["cost"]:
        return T.birth()
    tup = lambda x: tuple(tup(k) if isinstance(k, list) else k for k in x)
    t.bodies = [tup(b) for b in record["bodies"]]
    for p, s, c, b in record["cost"]:
        t.cost.setdefault((p, s), {})[c] = b
    t.repeat = {int(k): v for k, v in record["repeat"].items()}
    t.word = {(p, s): v for p, s, v in record["word"]}
    t.kinds, t.kind = T.kinds_of(t.bodies), "learnt"
    t.default = {c: t.rare for c in range(t.nsym)}
    return t


def _one(job):
    key, tongue, units = job
    x, y, q, _ = ENV._load(key)
    x, q = x[:, np.ptp(x, 0) > 0], q[:, np.ptp(x, 0) > 0]
    # powers of ten, so that quantities like Planck's constant can be held in single precision
    unit = lambda a: 10.0 ** np.round(np.log10(np.median(np.abs(a), axis=0) + 1e-300)) if np.median(np.abs(a)) > 0 else 1.0
    ux, uy = np.array([unit(x[:, j]) for j in range(x.shape[1])]), unit(y)
    d = x.shape[1]
    r = E.seek(tongue.compiled(d), x / ux, y / uy, units)
    if not r["found"]:
        return key, 0.0, r["units"], None
    t = tongue.expand(E.tree_of(r["said"], [tongue.arity(k) for k in range(tongue.nsym)], r["line"], d))
    with np.errstate(all="ignore"):
        return key, ENV.score(key, E.value(t, q / ux) * uy), r["units"], E.write(t)


def score(tongue: T.Tongue, units: int) -> dict:
    global ENV
    if ENV is None:
        from rsi6.environments.regression import Regression
        ENV = Regression()
    with Pool() as p:
        rows = p.map(_one, [(k, tongue, units) for k in ENV.instance_ids()], chunksize=1)
    return {"mean": round(float(np.mean([r[1] for r in rows])), 4), "recovered": sum(r[1] > 0.999 for r in rows), "of": len(rows), "laws": [[r[0], round(r[1], 6), r[2], r[3]] for r in rows]}


def main():
    out, units = {}, 10_000_000
    out["birth"] = score(T.birth(), units)
    for f in sorted(Path(sys.argv[1]).rglob("seed_*/self.json")):
        d = json.loads(f.read_text())
        out[f"self seed {d['seed']}"] = score(load(d["days"][-1]["mind"]), units)
    for k, v in out.items():
        print(k, v["mean"], v["recovered"], "of", v["of"], flush=True)
    Path(sys.argv[2]).write_text(json.dumps({"units": units, "minds": out}))


if __name__ == "__main__":
    main()
