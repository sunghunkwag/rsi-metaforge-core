import sys, time
sys.path.insert(0, "/home/claude/proposers/g2/a3")
sys.path.insert(0, "/home/claude/proposers/g2/a3/scratch")
sys.path.insert(0, "/home/claude/proposers/g2/a3/proposal/tools")
sys.path.insert(0, "/home/claude/proposers/g2/a3/proposal")
import numpy as np
import objective as ob
import bench
import learner as L
from rsi6.learner import learner as base
from rsi6.kernel.problem import Meter, view
import json
version = json.load(open("/home/claude/proposers/g2/a3/incumbent/version.json"))
v = base.versions.validate(version)
MODELS = {"bins": ([(["over", "va", 0, 0], 1.0)], [(["count"], 1.0)]),
          "quad": ([], [(["quad", 0, 0], 1.0)]),
          "fix": ([(["over", "vo", 1, 0], 1.0)], [(["lin", 0], 1.0)]),
          "route": ([], [(["chain", 0], 1.0), (["close", 0], 1.0)]),
          "tasks": ([(["over", "vo", 1, 0], 1.0)], [(["lin", 0], 1.0)])}
mult = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
chunkarg = sys.argv[2] if len(sys.argv) > 2 else "64"
for kind, (mh, ms) in MODELS.items():
    specs = [s for s, _ in mh] + [s for s, _ in ms]
    ch = [w for _, w in mh] + [0.0] * len(ms)
    cs = [0.0] * len(mh) + [w for _, w in ms]
    before, after, cpu, works = [], [], 0.0, []
    for i in range(12):
        raw = bench.instance(kind, 1, 16 + i, Meter(float("inf")), False)
        P = view(raw)
        lay = base.Layout(P, v)
        q = L.Quick(P, lay)
        rng = np.random.default_rng(i)
        if P.start_answer is not None:
            a = P.start_answer.copy()
        elif q.valid:
            _, a = q.run(lay.prior(v), rng)
        else:
            _, a = base.construct(P, lay, lay.prior(v), rng, 1)
        before.append(raw.score(a))
        t0 = time.process_time()
        terms = [ob.Term(P, s) for s in specs]
        S = ob.Search(P, terms, ch, cs)
        budget = mult * 150000.0 * P.n_vars
        chunk = P.n_vars if chunkarg == "all" else min(P.n_vars, int(chunkarg))
        best_a, best_k, spent = ob.improve(S, a, rng, budget, chunk)
        t1 = time.process_time()
        cpu += t1 - t0
        works.append(spent)
        after.append(raw.score(best_a))
    print(f"{kind:6s} x{mult} chunk {chunkarg}: before {np.mean(before):.4f} after {np.mean(after):.4f} cpu per instance {cpu/12*1000:.1f} ms  "
          f"work/ms {np.mean(works)/(cpu/12*1000):.0f}")
