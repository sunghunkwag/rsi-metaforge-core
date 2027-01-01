"""Which part of what it has heard misleads the hand? The sums of two visits of the same wires, part by part exchanged. argv: PROGRAM NET RECORDS.pkl"""
import sys, pickle
sys.path.insert(0, sys.argv[1]); import numpy as np; from studies.liquid_mind import craft as K
k = pickle.load(open(sys.argv[2], "rb")); net = K.Craft(k["net"]); every = pickle.load(open(sys.argv[3], "rb")); NAMES = "odd even tie rel oddj whole pays press turn".split(); print(k["lessons"], "lessons")
def off(rows, known, units):
    wires, e = net.wired(known), []
    for r in rows:
        g = K.Guide(net, 4, r["x"].shape[1], r["did"].shape[2], (1., -1.27), np.random.default_rng(0)); g.wires, g.units = wires, units
        for q in ("x", "was", "did", "came", "fresh", "clock", "best", "leans", "told", "still", "seen", "dt"): setattr(g, q, r[q])
        e.append(((g.does()[0] - r["label"]) ** 2).mean())
    return float(np.mean(e))
for name, v in sorted({q[:2] for q in every}):
    a, b = (every[name, v, w][0] for w in ("seldom", "teacherseldom")); rows = b[5::16]; A, B = (K.tell([r["sums"] for r in x if r["sums"] is not None][-1]) for x in (a, b)); print(name, "visit", v, "looks", int(a[-1]["sums"]["one"][0]), int(b[-1]["sums"]["one"][0]), "| where the teacher led: with its sums", round(off(rows, *B), 3), "with those of the other visit", round(off(rows, *A), 3))
    for i, n in enumerate(NAMES):
        if A[0][i] is None: continue
        x = list(A[0]); x[i] = B[0][i]; y = list(B[0]); y[i] = A[0][i]; print(f"   {n:6s} the misled sums with this part mended {off(rows, tuple(x), A[1]):.3f} | the good sums with this part misled {off(rows, tuple(y), B[1]):.3f} | apart {np.sqrt(((A[0][i] - B[0][i]) ** 2).mean()):.3f} of {np.sqrt((B[0][i] ** 2).mean()):.3f}")
    print(f"   units  the misled sums with this part mended {off(rows, A[0], B[1]):.3f} | the good sums with this part misled {off(rows, B[0], A[1]):.3f}")
    for n in ("spread", "mean", "size", "quick", "live"): u = dict(B[1]); u[n] = A[1][n]; print(f"      {n}: {off(rows, B[0], u):.3f}", end="")
    print()
