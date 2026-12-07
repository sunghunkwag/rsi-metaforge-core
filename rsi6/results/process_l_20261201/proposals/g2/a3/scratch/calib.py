import sys, time
sys.path.insert(0, "/home/claude/proposers/g2/a3")
sys.path.insert(0, "/home/claude/proposers/g2/a3/scratch")
sys.path.insert(0, "/home/claude/proposers/g2/a3/proposal/tools")
sys.path.insert(0, "/home/claude/proposers/g2/a3/proposal")
import numpy as np
import objective as ob
import bench
import learner as L
from rsi6.kernel.problem import Meter, view
MODELS = {"bins": ([(["over", "va", 0, 0], 1.0)], [(["count"], 1.0)]),
          "quad": ([], [(["quad", 0, 0], 1.0)]),
          "fix": ([(["over", "vo", 1, 0], 1.0)], [(["lin", 0], 1.0)]),
          "route": ([], [(["chain", 0], 1.0), (["close", 0], 1.0)]),
          "tasks": ([(["over", "vo", 1, 0], 1.0)], [(["lin", 0], 1.0)])}
rows_out = []
for kind, (mh, ms) in MODELS.items():
    specs = [s for s, _ in mh] + [s for s, _ in ms]
    ch = [w for _, w in mh] + [0.0] * len(ms)
    cs = [0.0] * len(mh) + [w for _, w in ms]
    for i in range(4):
        raw = bench.instance(kind, 1, 16 + i, Meter(float("inf")), False)
        P = view(raw)
        rng = np.random.default_rng(i)
        a = L._fill(P, rng)
        terms = [ob.Term(P, s) for s in specs]
        S = ob.Search(P, terms, ch, cs)
        S.reset(a)
        n, m = P.n_vars, P.n_opts
        for k in (1, 4, 16, 64):
            k = min(k, n)
            rows = np.sort(rng.choice(n, size=k, replace=False))
            t0 = time.perf_counter()
            for _ in range(50):
                S.best(rows)
            t = (time.perf_counter() - t0) / 50
            rows_out.append((kind, n, m, len(S.terms), k, t * 1e6, S.cost(k)))
        t0 = time.perf_counter()
        for _ in range(20):
            S.move(0, int(S.a[0]))
        tm = (time.perf_counter() - t0) / 20
        t0 = time.perf_counter()
        for _ in range(10):
            S.reset(a)
        tr = (time.perf_counter() - t0) / 10
        print(f"{kind:6s} n {n} m {m} move {tm*1e6:.0f}us (model {S.move_cost()}) reset {tr*1e6:.0f}us (model {S.reset_cost()})")
X = np.array([[1.0, r[4] * (r[1] + r[2]) * (r[3] + 3), r[4]] for r in rows_out])
y = np.array([r[5] for r in rows_out])
coef, *_ = np.linalg.lstsq(X, y, rcond=None)
print("time us ~ %.1f + %.5f * k(n+m)(terms+3) + %.2f * k" % tuple(coef))
for r in rows_out[::4]:
    print(r[0], r[1], r[2], r[3], r[4], f"{r[5]:.0f}us", f"pred {coef @ [1, r[4]*(r[1]+r[2])*(r[3]+3), r[4]]:.0f}")
