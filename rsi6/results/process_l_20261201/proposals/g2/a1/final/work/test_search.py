import os, sys, time
sys.path.insert(0, "/home/claude/proposers/g2/a1")
sys.path.insert(0, "/home/claude/proposers/g2/a1/proposal/tools")
sys.path.insert(0, "/home/claude/proposers/g2/a1/proposal/work")
import numpy as np
import bench
import learner_dev as dm
from test_fit import rand_answer
from rsi6.kernel.problem import Meter, view

def fit(kind, seed=1):
    rng = np.random.default_rng(0)
    probs = [view(bench.instance(kind, seed, i, Meter(float("inf")), True)) for i in range(16)]
    per = [(P, dm.term_list(P)) for P in probs]
    common = set(t[0] for t in per[0][1])
    for _, terms in per: common &= set(t[0] for t in terms)
    names = [t[0] for t in per[0][1] if t[0] in common]
    rows, tots = [], []
    for P, terms in per:
        idx = {t[0]: k for k, t in enumerate(terms)}
        for r in range(6):
            a = rand_answer(P, rng)
            if a is None or not P.well_formed(a): continue
            vals = dm.term_values(terms, a, P.n_vars, P.n_opts)
            rows.append([vals[idx[nm]] for nm in names]); tots.append(P.evaluate(a))
    res = dm.fit_groups(rows, tots, names, probs[0].n_groups, ~probs[0].detail)
    if any(v is None for v in res.values()): return None
    return {"n_groups": probs[0].n_groups, "groups": {str(g): part for g, part in res.items()}}

DEBUG = True
orig_step = dm.Walk.step
def checked_step(self):
    before = self.a.copy()
    ok = orig_step(self)
    if ok and DEBUG:
        true = self.obj.value(self.a)
        if np.abs(true - self.val).max() > 1e-6 * (1 + np.abs(true).max()):
            print("  DELTA MISMATCH", true, self.val)
            self.val = true
    return ok
dm.Walk.step = checked_step

if __name__ == "__main__":
    kinds = sys.argv[1].split(",")
    limits = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [1e6]
    for kind in kinds:
        model = fit(kind)
        print(kind, "model", model)
        if model is None: continue
        for limit in limits:
            sc0, sc1, cpu, moves = [], [], 0.0, 0
            for i in range(8):
                raw = bench.instance(kind, 1, 16 + i, Meter(float("inf")), False)
                P = view(raw)
                obj = dm.Objective.build(P, model)
                rng = np.random.default_rng(i)
                a = rand_answer(P, rng) if P.start_answer is None else np.array(P.start_answer)
                real = P.evaluate(a); pred = obj.predict(a)
                assert all(abs(pred[g] - real[g]) <= 1e-6 * (1 + abs(real[g])) for g in pred), (pred, real)
                t0 = time.process_time()
                w = dm.Walk(P, obj, a, rng)
                kick = max(2, P.n_vars // 16)
                best_a, best_v = dm.search(w, limit, kick, 12)
                cpu += time.process_time() - t0
                moves += w.moves
                real2 = P.evaluate(best_a); pred2 = obj.predict(best_a)
                bad = [g for g in pred2 if abs(pred2[g] - real2[g]) > 1e-6 * (1 + abs(real2[g]))]
                if bad: print("  PREDICTION MISMATCH", pred2, real2)
                sc0.append(raw.score(a) if P.well_formed(a) else 0); sc1.append(raw.score(best_a) if P.well_formed(best_a) else 0)
            print(f"  limit {limit:g}: start {np.mean(sc0):.4f} searched {np.mean(sc1):.4f} cpu/inst {cpu/8*1000:.1f} ms moves/inst {moves/8:.0f}")
