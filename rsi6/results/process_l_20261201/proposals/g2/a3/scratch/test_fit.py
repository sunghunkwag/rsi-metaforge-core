import sys, time
sys.path.insert(0, "/home/claude/proposers/g2/a3")
sys.path.insert(0, "/home/claude/proposers/g2/a3/scratch")
sys.path.insert(0, "/home/claude/proposers/g2/a3/proposal/tools")
sys.path.insert(0, "/home/claude/proposers/g2/a3/proposal")
import numpy as np
import objective as ob
import bench
import learner as L
from rsi6.kernel.problem import Meter, view

def key(t, P):
    return float(t[P.hard].sum()), float(t[~P.hard & ~P.detail].sum())

def samples(P, rng, k=6):
    out = []
    a = L._fill(P, rng)
    for r in range(k):
        b = a.copy()
        for _ in range(int(rng.integers(1, 3 * P.n_vars))):
            i, j = rng.integers(P.n_vars, size=2)
            kind = "reassign" if rng.random() < 0.5 else "swap"
            c = L._change(P, kind, int(i), int(j), b, rng)
            if c is not None: b = c
        out.append(b)
    return out

for kind in ("bins", "shop", "quad", "sack", "fix", "route", "tasks"):
    rng = np.random.default_rng(0)
    probs = [view(bench.instance(kind, 3, i, Meter(float("inf")), True)) for i in range(16)]
    specs = ob.term_specs(probs[0])
    rows, yh, ys, grp = [], [], [], []
    t0 = time.process_time()
    for g, P in enumerate(probs):
        terms = [ob.Term(P, s) for s in specs]
        for a in samples(P, rng):
            tot = P.evaluate(a)
            h, s = key(tot, P)
            rows.append(ob.features(terms, a)); yh.append(h); ys.append(s); grp.append(g)
    X, yh, ys, grp = np.array(rows), np.array(yh), np.array(ys), np.array(grp)
    t1 = time.process_time()
    mh = ob.fit(X, yh, grp) if probs[0].hard.any() else ([], np.zeros(0))
    msf = ob.fit(X, ys, grp)
    t2 = time.process_time()
    show = lambda m: None if m is None else [(specs[c], round(float(w), 6)) for c, w in zip(*m)]
    print(f"{kind:6s} hard {show(mh)}  soft {show(msf)}  hard>0 in {np.mean(yh > 0):.2f}  cpu feat {t1-t0:.3f} fit {t2-t1:.3f}")
