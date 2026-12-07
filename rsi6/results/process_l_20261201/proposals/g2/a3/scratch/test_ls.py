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
for kind, (mh, ms) in MODELS.items():
    specs = [s for s, _ in mh] + [s for s, _ in ms]
    ch = [w for _, w in mh] + [0.0] * len(ms)
    cs = [0.0] * len(mh) + [w for _, w in ms]
    before, after, its, cpu, cpu_eval, ns = [], [], [], 0.0, 0.0, []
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
        S.reset(a)
        k = 0
        while k < 5000:
            f = S.best()
            if f is None: break
            S.step(f); k += 1
        t1 = time.process_time()
        for _ in range(20): P.evaluate(S.a)
        t2 = time.process_time()
        cpu += t1 - t0; cpu_eval += (t2 - t1) / 20
        after.append(raw.score(S.a)); its.append(k); ns.append(P.n_vars)
    print(f"{kind:6s} before {np.mean(before):.4f} after {np.mean(after):.4f}  moves mean {np.mean(its):.0f} max {max(its)}  "
          f"cpu per instance {cpu/12*1000:.1f} ms  per move {cpu/max(sum(its),1)*1e6:.0f} us  one evaluation {cpu_eval/12*1e6:.0f} us  n {min(ns)}-{max(ns)}")
