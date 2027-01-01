"""How many directions are said the same through other wires, in worlds never seen (pooled movement within stretches, every world one voice; what is fainter than .1 says nothing), and how many are said at all. argv: FILES of common.py; env SLOTS=lo:hi numbers"""
import sys, os, pickle, numpy as np
lo, hi = map(int, os.environ.get("SLOTS", "32:128").split(":"))
for p in sys.argv[1:]:
    R = pickle.load(open(p, "rb")); line = []
    for l in (1, 2):
        w = {}
        for r in R: w.setdefault(r[0], []).append(r)
        T = off = 0
        for rs in w.values():
            n = 0; t = o = 0
            for r in rs:
                s = r[2]; a, b = (r[i][l][s][:, lo:hi].astype(float) for i in (5, 6)); a, b = a - a.mean(0), b - b.mean(0); t = t + a.T @ a + b.T @ b; o = o + (a - b).T @ (a - b); n += 2 * len(a)
            T, off = T + t / n / len(w), off + o / n / len(w)
        k = hi - lo; e = np.linalg.eigvalsh(T); q = e / e.sum(); rank = np.exp(-(q * np.log(np.maximum(q, 1e-12))).sum()); f = .1 * np.eye(k); same = k - np.trace(np.linalg.solve(T + f, off + f)); line.append(f"level {l}: common {same:5.1f} of {k}, said at all {rank:5.1f}, loudness {np.trace(T) / k:.2f}")
    print(os.path.basename(p).ljust(24), "   ".join(line))
