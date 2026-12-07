import sys
sys.path.insert(0, "/home/claude/proposers/g2/a3")
sys.path.insert(0, "/home/claude/proposers/g2/a3/scratch")
sys.path.insert(0, "/home/claude/proposers/g2/a3/proposal/tools")
import numpy as np
import importlib.util
spec = importlib.util.spec_from_file_location("dev", "/home/claude/proposers/g2/a3/scratch/dev.py")
dev = importlib.util.module_from_spec(spec); spec.loader.exec_module(dev)
import bench
from rsi6.kernel.problem import Meter, view, AssignProblem
# an asymmetric ordered tour to test reversal deltas, with chain and close of different weights
rng = np.random.default_rng(3)
class T(AssignProblem):
    def __init__(self, n):
        self.Dm = rng.uniform(0, 10, size=(n, n))
        super().__init__(n, n, hard=[False], ordered=True, capacity=np.ones(n, dtype=np.int64), opt_opt=(self.Dm,))
    def partial_totals(self, a):
        return np.array([0.0])
for n in (5, 9, 30):
    P = view(T(n))
    terms = [dev.Term(P, ["chain", 0]), dev.Term(P, ["close", 0])]
    S = dev.Search(P, terms, [0.0, 0.0], [1.3, 0.7])
    assert S.flips
    a = rng.permutation(n)
    S.reset(a)
    rows = np.arange(n)
    VH, VS, vm = S.reversals(rows)
    full = lambda b: 1.3 * terms[0].value(b) + 0.7 * terms[1].value(b)
    worst = 0
    for k in range(n):
        for l in range(k + 1, n):
            b = a.copy(); b[k:l+1] = b[k:l+1][::-1]
            worst = max(worst, abs(full(b) - full(a) - VS[k, l]))
    print(n, "worst reversal delta error", worst)
