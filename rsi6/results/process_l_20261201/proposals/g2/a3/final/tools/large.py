"""CPU on instances larger than the bench's: dense matching problems of 110 to 150 variables and tasks with
400 to 600 variables, incumbent beside proposal (8 training, 4 fresh problems).

    python proposal/tools/large.py proposal/learner.py
"""
import sys, time, json
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import importlib.util
import bench
from rsi6.kernel.problem import Meter, view
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod
new = load(sys.argv[1], "cand")
inc = load(os.path.join(bench.ROOT, "incumbent", "g1a_s2.py"), "inc")
version = json.load(open(os.path.join(bench.ROOT, "incumbent", "version.json")))

class BigQuad(bench.Quad):
    def __init__(self, rng, meter, fresh):
        n = int(rng.integers(110, 151))
        flow = rng.integers(0, 100, size=(n, n)).astype(float); far = rng.integers(1, 100, size=(n, n)).astype(float)
        np.fill_diagonal(far, 0.0); np.fill_diagonal(flow, 0.0)
        self.flow, self.far = flow, far
        self._ref, self._seed = None, int(rng.integers(1 << 30))
        bench.AssignProblem.__init__(self, n, n, hard=[False], capacity=np.ones(n, dtype=np.int64), var_var=(flow,), opt_opt=(far,), meter=meter)
    def score(self, a):
        chance = self.flow.sum() * self.far.sum() / (self.n_vars * (self.n_vars - 1))
        return float((chance - self.cost(np.asarray(a))) / chance)

class BigTasks(bench.Tasks):
    def __init__(self, rng, meter, fresh):
        import math
        n, m = int(rng.integers(400, 601)), int(rng.choice((10, 20)))
        size = rng.integers(5, 26, size=n).astype(float)
        self.cost = rng.integers(10, 51, size=(n, m)).astype(float)
        self.load = np.round(size[:, None] * rng.uniform(0.7, 1.3, size=(n, m)))
        self.room = np.full(m, 1.15 * size.sum() / m)
        domain = rng.random((n, m)) < 0.8
        domain[np.arange(n), rng.integers(m, size=n)] = True
        self._lb = float(np.where(domain, self.cost, np.inf).min(axis=1).sum())
        bench.AssignProblem.__init__(self, n, m, hard=[False, True], capacity=np.full(m, int(math.ceil(1.5 * n / m))),
                         var_attr=np.column_stack([size, self.cost.min(axis=1)]), var_opt=(self.cost, self.load),
                         opt_attr=self.room[:, None], domain=domain, meter=meter)

for cls in (BigQuad, BigTasks):
    for name, mod in (("inc", inc), ("new", new)):
        learner = mod.Learner(dict(version))
        meter = Meter(0.0)
        probs = [cls(np.random.default_rng([1, i]), meter, False) for i in range(8)]
        meter.limit = 40.0 * sum(P.construction_units() for P in probs)
        t0 = time.process_time()
        cap, _, rep = learner.acquire([view(P) for P in probs], np.random.default_rng(1), None)
        t1 = time.process_time()
        sc = []
        for i in range(4):
            P = cls(np.random.default_rng([1, 100 + i]), Meter(0.0), True)
            P.meter.limit = 2.0 * P.construction_units() + P.n_vars ** 2
            ans = learner.apply(cap, view(P), np.random.default_rng(i))
            sc.append(P.score(ans) if P.well_formed(ans) else 0.0)
        t2 = time.process_time()
        print(f"{cls.__name__:8s} {name} acquired {np.mean(sc):.4f}  cpu acquire {t1 - t0:.1f}s apply (4) {t2 - t1:.2f}s  model {rep.get('model', rep.get('model_failed'))}", flush=True)
