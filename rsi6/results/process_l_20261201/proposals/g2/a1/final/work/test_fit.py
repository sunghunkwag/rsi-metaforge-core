import os, sys, time
sys.path.insert(0, "/home/claude/proposers/g2/a1")
sys.path.insert(0, "/home/claude/proposers/g2/a1/proposal/tools")
sys.path.insert(0, "/home/claude/proposers/g2/a1/proposal/work")
import numpy as np
import bench, dev_model as dm
from rsi6.kernel.problem import Meter, view

def rand_answer(P, rng):
    n, m = P.n_vars, P.n_opts
    cap, dom = P.capacity, P.domain
    if cap is None and dom is None:
        return rng.integers(m, size=n)
    if dom is None:
        slots = np.repeat(np.arange(m), np.minimum(cap, n))
        return rng.permutation(slots)[:n].astype(np.int64)
    a = np.full(n, -1, dtype=np.int64); used = np.zeros(m, dtype=np.int64)
    for i in rng.permutation(n):
        free = np.ones(m, bool) if cap is None else used < cap
        free &= dom[i]
        idx = np.flatnonzero(free)
        if len(idx) == 0: return None
        o = idx[rng.integers(len(idx))]; a[i] = o; used[o] += 1
    return a

def main_fit():
  for kind in sys.argv[1].split(","):
      rng = np.random.default_rng(0)
      t0 = time.process_time()
      rows, tots, names = [], [], None
      probs = [view(bench.instance(kind, 1, i, Meter(float("inf")), True)) for i in range(16)]
      allnames = None
      per = []
      for P in probs:
          terms = dm.term_list(P)
          nm = [t[0] for t in terms]
          per.append((P, terms))
          allnames = set(nm) if allnames is None else allnames & set(nm)
      names = [t[0] for t in per[0][1] if t[0] in allnames]
      for P, terms in per:
          idx = {t[0]: k for k, t in enumerate(terms)}
          for r in range(6):
              a = rand_answer(P, rng)
              if a is None or not P.well_formed(a): continue
              vals = dm.term_values(terms, a, P.n_vars, P.n_opts)
              rows.append([vals[idx[nm]] for nm in names]); tots.append(P.evaluate(a))
      cost = ~P.detail
      res = dm.fit_groups(rows, tots, names, P.n_groups, cost)
      print(kind, "terms", len(names), "rows", len(rows), "fit", res, "cpu %.2f" % (time.process_time() - t0))

if __name__ == '__main__':
    main_fit()
