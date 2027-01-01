import sys, os, time; S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [sys.argv[1], S + "one"]; sys.dont_write_bytecode = True
import numpy as np, even76 as v
for path in sys.argv[3:]:
    f = os.path.basename(path); t0 = time.time(); D, J, (a, *halves), n = v.home(f"{S}one/g67/looks/{f}"); out, noise = v.changes(D, J, a, halves, float(sys.argv[2])); w = a[0]["tie"].transpose(1, 0, 2); column = np.sort(np.abs(w), 0); nn = v.norm
    like = np.array([[nn(column[:, :, i] - column[:, :, j]) / (nn(column[:, :, i]) + nn(column[:, :, j])) for j in range(J)] for i in range(J)]); print(f, D, J, n, f"{time.time() - t0:.0f} s", len(out)); print(np.round(like, 2))
    for c in out[:10]: print("  ", f"{c[0]:.2f}", {k: round(x, 2) for k, x in c[1].items()}, " ".join(f"{'+' if g > 0 else '-'}{j}" for j, g in zip(c[4], c[5])), "|", " ".join(f"{'+' if g > 0 else '-'}{j}" for j, g in zip(c[2], c[3]))[:110])
