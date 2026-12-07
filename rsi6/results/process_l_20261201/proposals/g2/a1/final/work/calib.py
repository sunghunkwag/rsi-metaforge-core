"""Measured CPU of the search on the model against its work count, per layout."""
import sys, time
sys.path.insert(0, "/home/claude/proposers/g2/a1"); sys.path.insert(0, "/home/claude/proposers/g2/a1/proposal/tools"); sys.path.insert(0, "/home/claude/proposers/g2/a1/proposal/work")
import numpy as np, bench
import importlib.util
spec = importlib.util.spec_from_file_location("cand", sys.argv[1]); dm = importlib.util.module_from_spec(spec); spec.loader.exec_module(dm)
from test_search import fit
from rsi6.kernel.problem import Meter, view
for kind in sys.argv[2].split(","):
    model = fit(kind)
    tot_t = tot_w = 0.0; steps = 0
    for i in range(8):
        raw = bench.instance(kind, 1, 16 + i, Meter(float("inf")), False); P = view(raw)
        obj = dm.Objective.build(P, model); rng = np.random.default_rng(i)
        a = dm.random_answer(P, rng) if P.start_answer is None else np.array(P.start_answer)
        w = dm.Walk(P, obj, a, rng)
        t0 = time.process_time()
        dm.search(w, dm.apply_cost(P), max(2, int(round(dm.KICK * P.n_vars))), dm.STALL)
        tot_t += time.process_time() - t0; tot_w += w.work; steps += w.moves
    print(f"{kind:6s} measured {1e6*tot_t/8:9.0f} us  counted {tot_w/8:9.0f}  ratio {1e6*tot_t/tot_w:5.2f}  moves {steps/8:.0f}  budget {np.mean([dm.apply_cost(view(bench.instance(kind,1,16+i,Meter(1e9),False))) for i in range(8)]):9.0f}")
