import sys, os
sys.path.insert(0, "/home/claude/proposers/g2/a3")
sys.path.insert(0, "/home/claude/proposers/g2/a3/scratch")
sys.path.insert(0, "/home/claude/proposers/g2/a3/proposal/tools")
import numpy as np
import objective as ob
import bench
from rsi6.kernel.problem import Meter, view

def check(kind, number=0):
    P = view(bench.instance(kind, 3, number, Meter(float("inf")), True))
    specs = ob.term_specs(P)
    terms = [ob.Term(P, s) for s in specs]
    rng = np.random.default_rng(1)
    ch = rng.standard_normal(len(terms)); cs = rng.standard_normal(len(terms))
    S = ob.Search(P, terms, ch, cs)
    import importlib
    sys.path.insert(0, "/home/claude/proposers/g2/a3/proposal")
    # a random well formed answer
    import learner as L
    a = L._fill(P, rng)
    for _ in range(3 * P.n_vars):
        i, j = rng.integers(P.n_vars, size=2)
        b = L._change(P, "swap", int(i), int(j), a, rng)
        if b is not None: a = b
    S.reset(a)
    rows = np.arange(P.n_vars)
    (RH, WH), (RS, WS) = S.deltas(rows)
    rm, sm = S.masks(rows)
    worst = 0.0
    full = lambda b: (sum(h * t.value(b) for t, h, s in S.terms), sum(s * t.value(b) for t, h, s in S.terms))
    H0, S0 = full(a)
    assert abs(H0 - S.H) < 1e-6 * (1 + abs(H0)), (H0, S.H)
    for _ in range(200):
        i = int(rng.integers(P.n_vars)); o = int(rng.integers(P.n_opts))
        if rm[i, o]:
            b = a.copy(); b[i] = o
            H1, S1 = full(b)
            worst = max(worst, abs(H1 - H0 - RH[i, o]) / (1 + abs(H0)), abs(S1 - S0 - RS[i, o]) / (1 + abs(S0)))
        j = int(rng.integers(P.n_vars))
        if sm[i, j]:
            b = a.copy(); b[i], b[j] = a[j], a[i]
            H1, S1 = full(b)
            worst = max(worst, abs(H1 - H0 - WH[i, j]) / (1 + abs(H0)), abs(S1 - S0 - WS[i, j]) / (1 + abs(S0)))
    # descend a little, checking the incremental state
    for _ in range(30):
        f = S.best(np.sort(rng.choice(P.n_vars, size=min(P.n_vars, 7), replace=False)))
        if f is None: break
        S.step(f)
    H2, S2 = full(S.a)
    drift = max(abs(H2 - S.H) / (1 + abs(H2)), abs(S2 - S.S) / (1 + abs(S2)))
    S3 = ob.Search(P, terms, ch, cs); S3.reset(S.a)
    (RH3, WH3), (RS3, WS3) = S3.deltas(rows)
    (RH4, WH4), (RS4, WS4) = S.deltas(rows)
    inc = max(np.abs(RH3 - RH4).max(), np.abs(WS3 - WS4).max()) / (1 + np.abs(RH3).max())
    print(f"{kind:6s} terms {len(terms):3d}  worst delta error {worst:.2e}  drift {drift:.2e}  incremental {inc:.2e} moves {S.moves}")

for kind in ("bins", "shop", "quad", "sack", "fix", "route", "tasks"):
    check(kind)
