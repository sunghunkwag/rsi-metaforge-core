"""Check the exact changes of every term of the model of the objective against recomputation.

    python proposal/tools/terms_check.py proposal/learner.py

Random small problems with every kind of exposed array (asymmetric matrices with diagonals, ordered or not,
capacities or not): for random answers, every term's ``reassign`` and ``swap`` matrices must equal the change
of its ``value`` when the change is made. Prints the largest error per term kind; ends with status 1 if one is
above 1e-8 (relative).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench  # noqa: E402
import numpy as np  # noqa: E402
from rsi6.kernel.problem import AssignProblem, Meter, view  # noqa: E402


class Toy(AssignProblem):
    def __init__(self, rng, ordered, small):
        n = int(rng.integers(5, 12))
        m = int(rng.integers(2, 4)) if small else int(rng.integers(n, n + 4))
        F = rng.integers(0, 6, size=(n, n)).astype(float) * (rng.random((n, n)) < 0.6)
        D = rng.integers(0, 9, size=(m, m)).astype(float)
        V = rng.integers(0, 9, size=(n, m)).astype(float)
        W = rng.integers(1, 5, size=(n, m)).astype(float)
        va = rng.integers(1, 9, size=(n, 2)).astype(float)
        oa = rng.integers(3, 12, size=(m, 2)).astype(float)
        super().__init__(n, m, hard=[False], ordered=ordered, var_attr=va, opt_attr=oa, var_var=(F,), opt_opt=(D,),
                         var_opt=(V, W))

    def partial_totals(self, a):
        return np.zeros(1)


def main(path):
    bench.load(path, "proposal_learner")
    module = sys.modules["proposal_learner"]
    worst = {}
    for trial in range(60):
        rng = np.random.default_rng(trial)
        P = view(Toy(rng, ordered=bool(trial % 2), small=bool(trial % 3 == 0)))
        n, m = P.n_vars, P.n_opts
        for t in module._terms(P):
            for _ in range(3):
                p = rng.integers(m, size=n)
                cnt = np.bincount(p, minlength=m)
                base = t.value(p, cnt)
                R = t.reassign(p, {} if False else cnt, {}) if False else t.reassign(p, cnt, {})
                W = t.swap(p, cnt, {}) if t.swaps else None
                err = 0.0
                for i in range(n):
                    for o in range(m):
                        if o == p[i]:
                            continue
                        q = p.copy()
                        q[i] = o
                        true = t.value(q, np.bincount(q, minlength=m)) - base
                        err = max(err, abs(true - R[i, o]) / (1.0 + abs(true)))
                    for j in range(n):
                        if j == i or p[i] == p[j]:
                            continue
                        q = p.copy()
                        q[i], q[j] = q[j], q[i]
                        true = t.value(q, np.bincount(q, minlength=m)) - base
                        got = 0.0 if W is None else W[i, j]
                        err = max(err, abs(true - got) / (1.0 + abs(true)))
                kind = type(t).__name__ + ("/sparse" if getattr(t, "sparse", False) else "")
                worst[kind] = max(worst.get(kind, 0.0), err)
    # reversals of stretches on a path model (open and closed), several at once: the claimed change against recomputation
    for trial in range(200):
        rng = np.random.default_rng(1000 + trial)
        n = int(rng.integers(4, 30))
        pts = rng.uniform(0, 100, size=(n, 2))
        D = np.sqrt(((pts[:, None, :] - pts[None, :, :]) ** 2).sum(axis=2))
        P = view(AssignProblem(n, n, hard=[False], ordered=True, capacity=np.ones(n, dtype=np.int64), opt_opt=(D,)))
        ring = bool(trial % 2)
        spec = {"hard": {}, "soft": {"chain0": 1.0, **({"ring0": 1.0} if ring else {})}}
        model = module.Model(P, spec)
        assert model.loop is not None
        p = rng.permutation(n)
        before = model.totals(p)[1]
        q = p.copy()
        made, change = module.Learner._reverse(model, q, 1e-9)
        after = model.totals(q)[1]
        err = abs((after - before) - change) / (1.0 + abs(change))
        worst["reversals"] = max(worst.get("reversals", 0.0), err)
        assert sorted(q.tolist()) == list(range(n))
    bad = 0
    for kind, err in sorted(worst.items()):
        print(f"{kind:14s} largest error {err:.2e}")
        bad += err > 1e-8
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
