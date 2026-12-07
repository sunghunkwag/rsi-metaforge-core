"""Five small layouts that neither the train kinds nor ``bench.py`` have, each with an objective that the
model of the objective can represent: positions of a round trip as options (``var_var`` distances, no
``opt_opt``), colouring (conflicts hard, colours in use soft), slots on a line, a cover of edges by nodes,
and machines whose largest load is the cost. Prints the incumbent's acquired score beside the proposal's
and the model the proposal found (2 seeds, 8 training and 6 fresh problems).

    python proposal/tools/layouts.py proposal/learner.py"""
import sys, time, json
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bench  # noqa: E402  (puts the folder of rsi6 on the path)
import numpy as np
import importlib.util
path = sys.argv[1]
spec = importlib.util.spec_from_file_location("cand", path)
dev = importlib.util.module_from_spec(spec); spec.loader.exec_module(dev)
spec2 = importlib.util.spec_from_file_location("inc", os.path.join(bench.ROOT, "incumbent", "g1a_s2.py"))
inc = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(inc)
from rsi6.kernel.problem import AssignProblem, Meter, view

class Cities(AssignProblem):
    """Cities take positions of a round trip (free variables); var_var: distances; no opt_opt."""
    def __init__(self, rng, meter):
        n = int(rng.integers(15, 30))
        pts = rng.uniform(0, 100, size=(n, 2))
        self.Dm = np.round(np.sqrt(((pts[:, None] - pts[None]) ** 2).sum(-1)))
        super().__init__(n, n, hard=[False], capacity=np.ones(n, dtype=np.int64), var_var=(self.Dm,), var_attr=pts, meter=meter)
    def partial_totals(self, a):
        pos = np.full(self.n_vars, -1); pos[a[a >= 0]] = np.flatnonzero(a >= 0)
        tot = 0.0
        for k in range(self.n_vars):
            i, j = pos[k], pos[(k + 1) % self.n_vars]
            if i >= 0 and j >= 0: tot += self.Dm[i, j]
        return np.array([tot])
    def score(self, a):
        return 1.0 / (1.0 + self.partial_totals(np.asarray(a))[0] / 1000.0)

class Colors(AssignProblem):
    """Nodes take colours; hard: edges with both ends alike; soft: colours in use."""
    def __init__(self, rng, meter):
        n = int(rng.integers(20, 40))
        A = (rng.random((n, n)) < 0.2).astype(float); A = np.triu(A, 1); A = A + A.T
        super().__init__(n, 8, hard=[True, False], var_var=(A,), var_attr=A.sum(1)[:, None], meter=meter)
        self.A = A
    def partial_totals(self, a):
        on = a >= 0
        same = (a[:, None] == a[None, :]) & on[:, None] & on[None, :]
        return np.array([float((self.A * same).sum() / 2), float(len(np.unique(a[on])))])
    def score(self, a):
        h, s = self.partial_totals(np.asarray(a))
        return 0.0 if h > 0 else 3.0 / s

class Line(AssignProblem):
    """Variables take distinct slots on a line; soft: weight times distance of slots."""
    def __init__(self, rng, meter):
        n = int(rng.integers(15, 30))
        W = rng.integers(0, 5, size=(n, n)).astype(float) * (rng.random((n, n)) < 0.3); W = W + W.T; np.fill_diagonal(W, 0)
        super().__init__(n, n, hard=[False], capacity=np.ones(n, dtype=np.int64), var_var=(W,), meter=meter)
        self.W = W
    def partial_totals(self, a):
        on = np.flatnonzero(a >= 0)
        return np.array([float((self.W[np.ix_(on, on)] * np.abs(a[on][:, None] - a[on][None, :])).sum() / 2)])
    def score(self, a):
        return 1.0 / (1.0 + self.partial_totals(np.asarray(a))[0] / (self.W.sum() * self.n_vars / 6 + 1))

version = json.load(open(os.path.join(bench.ROOT, "incumbent", "version.json")))
for cls in (Cities, Colors, Line):
    for name, mod in (("inc", inc), ("new", dev)):
        res = []
        t0 = time.process_time()
        for seed in (1, 2):
            learner = mod.Learner(dict(version))
            meter = Meter(0.0)
            probs = [cls(np.random.default_rng([seed, i]), meter) for i in range(8)]
            meter.limit = 40.0 * sum(P.construction_units() for P in probs)
            cap, _, rep = learner.acquire([view(P) for P in probs], np.random.default_rng(seed), None)
            sc = []
            for i in range(6):
                P = cls(np.random.default_rng([seed, 100 + i]), Meter(0.0))
                P.meter.limit = 2.0 * P.construction_units() + P.n_vars ** 2
                ans = learner.apply(cap, view(P), np.random.default_rng(i))
                sc.append(P.score(ans) if P.well_formed(ans) else 0.0)
            res.append(np.mean(sc))
        print(f"{cls.__name__:7s} {name} acquired {np.mean(res):.4f}  cpu {time.process_time() - t0:.1f}s  model {rep.get('model', rep.get('model_failed'))}")

class Cover(AssignProblem):
    """Nodes are left (0) or taken (1); hard: edges with both ends left; soft: weight of the taken nodes."""
    def __init__(self, rng, meter):
        n = int(rng.integers(20, 40))
        A = (rng.random((n, n)) < 0.15).astype(float); A = np.triu(A, 1); A = A + A.T
        self.w = rng.integers(1, 10, size=n).astype(float)
        super().__init__(n, 2, hard=[True, False], var_var=(A,), var_attr=self.w[:, None], meter=meter)
        self.A = A
    def partial_totals(self, a):
        on = a >= 0
        left = (a == 0) & on
        return np.array([float((self.A * (left[:, None] & left[None, :])).sum() / 2), float(self.w[a == 1].sum())])
    def score(self, a):
        h, s = self.partial_totals(np.asarray(a))
        return 0.0 if h > 0 else self.w.sum() * 0.3 / max(s, 1e-9)

for cls in (Cover,):
    for name, mod in (("inc", inc), ("new", dev)):
        res = []
        t0 = time.process_time()
        for seed in (1, 2):
            learner = mod.Learner(dict(version))
            meter = Meter(0.0)
            probs = [cls(np.random.default_rng([seed, i]), meter) for i in range(8)]
            meter.limit = 40.0 * sum(P.construction_units() for P in probs)
            cap, _, rep = learner.acquire([view(P) for P in probs], np.random.default_rng(seed), None)
            sc = []
            for i in range(6):
                P = cls(np.random.default_rng([seed, 100 + i]), Meter(0.0))
                P.meter.limit = 2.0 * P.construction_units() + P.n_vars ** 2
                ans = learner.apply(cap, view(P), np.random.default_rng(i))
                sc.append(P.score(ans) if P.well_formed(ans) else 0.0)
            res.append(np.mean(sc))
        print(f"{cls.__name__:7s} {name} acquired {np.mean(res):.4f}  cpu {time.process_time() - t0:.1f}s  model {rep.get('model', rep.get('model_failed'))}")

class Machines(AssignProblem):
    """Jobs go to machines (unrelated: a time per job and machine); soft: the largest load; detail: the sum."""
    def __init__(self, rng, meter):
        n, m = int(rng.integers(30, 60)), int(rng.choice((4, 6, 8)))
        base = rng.integers(5, 50, size=n).astype(float)
        self.T = np.round(base[:, None] * rng.uniform(0.7, 1.4, size=(n, m)))
        super().__init__(n, m, hard=[False, False], detail=[False, True], var_attr=base[:, None], var_opt=(self.T,), meter=meter)
    def partial_totals(self, a):
        on = np.flatnonzero(a >= 0)
        L = np.bincount(a[on], weights=self.T[on, a[on]], minlength=self.n_opts)
        return np.array([float(L.max()), float(L.sum())])
    def score(self, a):
        lb = max(self.T.min(axis=1).sum() / self.n_opts, self.T.min(axis=1).max())
        return lb / self.partial_totals(np.asarray(a))[0]

for cls in (Machines,):
    for name, mod in (("inc", inc), ("new", dev)):
        res = []
        t0 = time.process_time()
        for seed in (1, 2):
            learner = mod.Learner(dict(version))
            meter = Meter(0.0)
            probs = [cls(np.random.default_rng([seed, i]), meter) for i in range(8)]
            meter.limit = 40.0 * sum(P.construction_units() for P in probs)
            cap, _, rep = learner.acquire([view(P) for P in probs], np.random.default_rng(seed), None)
            sc = []
            for i in range(6):
                P = cls(np.random.default_rng([seed, 100 + i]), Meter(0.0))
                P.meter.limit = 2.0 * P.construction_units() + P.n_vars ** 2
                ans = learner.apply(cap, view(P), np.random.default_rng(i))
                sc.append(P.score(ans) if P.well_formed(ans) else 0.0)
            res.append(np.mean(sc))
        print(f"{cls.__name__:8s} {name} acquired {np.mean(res):.4f}  cpu {time.process_time() - t0:.1f}s  model {rep.get('model', rep.get('model_failed'))}")
