"""Which columns of what it has heard mislead the hand? argv: PROGRAM NET RECORDS.pkl.."""
import sys, pickle
sys.path.insert(0, sys.argv[1]); import numpy as np; from studies.liquid_mind import craft as K
k = pickle.load(open(sys.argv[2], "rb")); net = K.Craft(k["net"]); ODD = "x1/size skew gx yx dr sign_still".split()
def off(rows, known, units):
    wires, e = net.wired(known), []
    for r in rows:
        g = K.Guide(net, 4, r["x"].shape[1], r["did"].shape[2], (1., -1.27), np.random.default_rng(0)); g.wires, g.units = wires, units
        for q in ("x", "was", "did", "came", "fresh", "clock", "best", "leans", "told", "still", "seen", "dt"): setattr(g, q, r[q])
        e.append(((g.does()[0] - r["label"]) ** 2).mean())
    return float(np.mean(e))
for path in sys.argv[3:]:
    every = pickle.load(open(path, "rb"))
    for name, v in sorted({q[:2] for q in every}):
        a, b = (every[name, v, w][0] for w in ("seldom", "teacherseldom")); rows = b[5::16]; A, B = (K.tell([r["sums"] for r in x if r["sums"] is not None][-1]) for x in (a, b)); print(name, "visit", v, "looks", int(a[-1]["sums"]["one"][0]), int(b[-1]["sums"]["one"][0]), "| its sums", round(off(rows, *B), 3), "those of the other visit", round(off(rows, *A), 3))
        def but(src, dst, cols, mean):
            """dst's sums with these columns of odd (and their sizes in even) out of src"""
            x, y = [np.copy(q) if q is not None else None for q in dst[0]], src[0]; wide = x[1].shape[1] - 6
            for c in cols: x[0][:, c] = y[0][:, c]; x[1][:, wide + c] = y[1][:, wide + c]
            u = dict(dst[1]); u.update(mean=src[1]["mean"]) if mean else None
            return tuple(x), u
        for c in list(range(6)) + [None]:
            cols = [c] if c is not None else list(range(6))
            for mean in (False, True): print(f"   {(ODD[c] if c is not None else 'all of them'):12s} {'and the mean' if mean else '            '} misled sums mended {off(rows, *but(B, A, cols, mean)):.3f} | good sums misled {off(rows, *but(A, B, cols, mean)):.3f}", end="")
            print()
        far = np.abs(A[1]["mean"] - B[1]["mean"]) / B[1]["spread"]; i = np.argsort(-far)[:8]; print("   the mean lies apart, in spreads:", [(int(j), round(float(far[j]), 1), round(float(A[1]["spread"][j] / B[1]["spread"][j]), 2)) for j in i])
