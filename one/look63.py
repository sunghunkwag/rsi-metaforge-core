"""Does the program hear the same sums as the learner? argv: NAMES.."""
import sys, os, pickle, importlib.util, numpy as np
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [S + "one"]
import torch; torch.set_num_threads(1); import sums90 as N
k = importlib.util.spec_from_file_location("craft63", S + "ways/next63/studies/liquid_mind/craft.py"); C = importlib.util.module_from_spec(k); k.loader.exec_module(C)
for name in sys.argv[1:]:
    f = S + "one/held/looks/" + name + ".pkl"; f = f if os.path.exists(f) else S + "one/g67/looks/" + name + ".pkl"; rows = pickle.load(open(f, "rb"))["looks"]; rows = [rows[i] for i in np.random.default_rng(1).permutation(len(rows))[:80]]; worst = {}
    for r in rows:
        a = N.one(*(np.asarray(r[n]) / (4 if n == "hands" else 1) for n in ("x0", "mean", "off", "hands", "g", "alive", "over", "ticks"))); alive = np.asarray(r["alive"], bool); sees = np.asarray(r["mean"], float) + np.asarray(r["off"], float); sees = np.where(alive[..., None], sees, 7.)
        b = C.look(r["x0"], sees, np.asarray(r["hands"]) / 4, np.asarray(r["g"], float), r["over"], alive[:, 0], r["ticks"])
        for q in a: worst[q] = max(worst.get(q, 0), float(np.abs(a[q] - b[q]).max() / (np.abs(a[q]).max() + 1e-12)))
    print(name, "T" in b, "farthest apart", max(worst.items(), key=lambda v: v[1]), flush=True)
