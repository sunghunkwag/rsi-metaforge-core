"""Tiny and constrained assignment problems (1 to 6 variables, 1 to 4 options, ordered or not, capacities,
domains, budgets down to 1 %), with exceptions let through (``STRICT``).

    python proposal/tools/edge.py proposal/learner.py

Acquires on one to five problems, then answers a fresh one untrained, with the capability and with every
control of ``Learner.controls``. Prints any answer that is not well formed and any exception.
"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench  # noqa: E402
import numpy as np  # noqa: E402
from rsi6.kernel.problem import AssignProblem, Meter, view  # noqa: E402

spec = importlib.util.spec_from_file_location("prop", sys.argv[1])
mod = importlib.util.module_from_spec(spec)
sys.modules["prop"] = mod
spec.loader.exec_module(mod)
mod.STRICT = True
with open(os.path.join(bench.ROOT, "incumbent", "version.json")) as handle:
    version = json.load(handle)

class Edge(AssignProblem):
    """Quadratic + linear + overflow terms with domains and capacities, ordered or not; sizes from 1 to 6."""
    def __init__(self, rng, n, m, ordered, cap, dom):
        self.F = rng.integers(0, 5, size=(n, n)).astype(float)
        self.D = rng.integers(0, 5, size=(m, m)).astype(float)
        self.V = rng.integers(0, 9, size=(n, m)).astype(float)
        self.w = rng.integers(1, 5, size=n).astype(float)
        self.room = np.full(m, max(1.0, self.w.sum() / max(m, 1)))
        capacity = np.full(m, int(np.ceil(1.5 * n / m))) if cap else None
        domain = None
        if dom:
            domain = rng.random((n, m)) < 0.7
            domain[np.arange(n), rng.integers(m, size=n)] = True
        super().__init__(n, m, hard=[False, True], ordered=ordered, capacity=capacity, var_attr=self.w[:, None],
                         opt_attr=self.room[:, None], var_var=(self.F,), opt_opt=(self.D,), var_opt=(self.V,), domain=domain)
    def partial_totals(self, a):
        on = np.flatnonzero(a >= 0)
        soft = float((self.F[np.ix_(on, on)] * self.D[np.ix_(a[on], a[on])]).sum() + self.V[on, a[on]].sum())
        load = np.bincount(a[on], weights=self.w[on], minlength=self.n_opts)
        return np.array([soft, float(np.maximum(load - self.room, 0).sum())])

bad = 0
for trial in range(40):
    rng = np.random.default_rng(trial)
    n = int(rng.integers(1, 7)); m = int(rng.integers(1, 5))
    ordered, cap, dom = bool(trial % 2), bool(trial % 3 == 0), bool(trial % 5 == 0)
    try:
        learner = mod.Learner(dict(version))
        meter = Meter(0.0)
        probs = [Edge(np.random.default_rng([trial, i]), n, m, ordered, cap, dom) for i in range(int(rng.integers(1, 6)))]
        for P in probs: P.meter = meter
        meter.limit = 40.0 * sum(P.construction_units() for P in probs) * float(rng.choice([1.0, 0.1, 0.01]))
        capab, memory, report = learner.acquire([view(P) for P in probs], np.random.default_rng(trial), None)
        json.dumps(capab); json.dumps(report)
        for c in (None, capab) + tuple(mod.Learner.controls(capab)):
            Pf = Edge(np.random.default_rng([trial, 99]), n, m, ordered, cap, dom)
            Pf.meter = Meter(2.0 * Pf.construction_units() + n * n)
            ans = learner.apply(c, view(Pf), np.random.default_rng(trial))
            if not (isinstance(ans, np.ndarray) and ans.dtype.kind in "iu" and Pf.well_formed(ans)):
                # a well-formed answer may not exist (domain and capacity): report only if one does
                print("not well formed", trial, n, m, ordered, cap, dom, ans)
    except Exception as e:
        import traceback; traceback.print_exc(); bad += 1
print("failures", bad)
