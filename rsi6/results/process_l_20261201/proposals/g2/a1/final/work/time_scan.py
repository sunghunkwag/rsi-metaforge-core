import sys, time
sys.path.insert(0, "/home/claude/proposers/g2/a1"); sys.path.insert(0, "/home/claude/proposers/g2/a1/proposal/tools"); sys.path.insert(0, "/home/claude/proposers/g2/a1/proposal/work")
import numpy as np, bench, dev_model as dm
from test_fit import rand_answer
from test_search import fit
from rsi6.kernel.problem import Meter, view
for kind in sys.argv[1].split(","):
    model = fit(kind)
    for i in range(6):
        raw = bench.instance(kind, 1, 16 + i, Meter(float("inf")), False); P = view(raw)
        obj = dm.Objective.build(P, model); rng = np.random.default_rng(i)
        a = rand_answer(P, rng) if P.start_answer is None else np.array(P.start_answer)
        w = dm.Walk(P, obj, a, rng)
        t0 = time.process_time(); w0 = w.work
        for _ in range(20): w.scan(w.rows())
        t1 = time.process_time(); w1 = w.work
        tt = 0
        if obj.turnable:
            for _ in range(20): w.turns()
            tt = (time.process_time() - t1) / 20 * 1e6
        t2 = time.process_time()
        for _ in range(20): obj.value(w.a)
        tv = (time.process_time() - t2) / 20 * 1e6
        print(f"{kind:6s} n={P.n_vars:4d} m={P.n_opts:4d} scan {1e6*(t1-t0)/20:8.0f} us  cells {(w1-w0)/20:10.0f}  us/kcell {1e9*(t1-t0)/(w1-w0):6.2f}  turns {tt:6.0f} us value {tv:5.0f} us")
