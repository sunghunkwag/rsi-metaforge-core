"""Exactness of every delta of dev.Search against full recomputation, on every bench layout."""
import sys
sys.path.insert(0, "/home/claude/proposers/g2/a3")
sys.path.insert(0, "/home/claude/proposers/g2/a3/proposal/tools")
import numpy as np
import importlib.util
spec = importlib.util.spec_from_file_location("dev", "/home/claude/proposers/g2/a3/scratch/dev.py")
dev = importlib.util.module_from_spec(spec); spec.loader.exec_module(dev)
import bench
from rsi6.kernel.problem import Meter, view

def check(kind, number=0):
    P = view(bench.instance(kind, 3, number, Meter(float("inf")), True))
    specs = dev.term_specs(P)
    terms = [dev.Term(P, s) for s in specs]
    rng = np.random.default_rng(1)
    ch = rng.standard_normal(len(terms)); cs = rng.standard_normal(len(terms))
    S = dev.Search(P, terms, ch, cs)
    a = dev._scatter(P, rng)
    S.reset(a)
    rows = np.sort(rng.choice(P.n_vars, size=min(P.n_vars, 9), replace=False))
    full = lambda b: (sum(h * t.value(b) for t, h, s in S.terms), sum(s * t.value(b) for t, h, s in S.terms))
    worst = 0.0
    H0, S0 = full(a)
    if S.flips:
        VH, VS, vm = S.reversals(rows)
        for r, k in enumerate(rows):
            for l in range(k + 1, P.n_vars):
                b = a.copy(); b[k:l+1] = b[k:l+1][::-1]
                H1, S1 = full(b)
                worst = max(worst, abs(H1 - H0 - VH[r, l]) / (1 + abs(H0)), abs(S1 - S0 - VS[r, l]) / (1 + abs(S0)))
    else:
        (RH, WH), (RS, WS) = S.deltas(rows)
        rm, sm = S.masks(rows)
        for r, i in enumerate(rows):
            for o in range(P.n_opts):
                if rm[r, o]:
                    b = a.copy(); b[i] = o
                    H1, S1 = full(b)
                    worst = max(worst, abs(H1 - H0 - RH[r, o]) / (1 + abs(H0)), abs(S1 - S0 - RS[r, o]) / (1 + abs(S0)))
            for j in range(P.n_vars):
                if sm[r, j]:
                    b = a.copy(); b[i], b[j] = a[j], a[i]
                    H1, S1 = full(b)
                    worst = max(worst, abs(H1 - H0 - WH[r, j]) / (1 + abs(H0)), abs(S1 - S0 - WS[r, j]) / (1 + abs(S0)))
    b, bk = S.improve(a, rng, 2e6)
    H2, S2 = full(b)
    drift = max(abs(H2 - bk[0]) / (1 + abs(H2)), abs(S2 - bk[1]) / (1 + abs(S2)))
    print(f"{kind:6s} terms {len(terms):3d} flips {S.flips}  worst delta error {worst:.1e}  final drift {drift:.1e}  well formed {P.well_formed(b)}")

for kind in ("bins", "shop", "quad", "sack", "fix", "route", "tasks"):
    check(kind)
