"""Are the mended sums the same in both forms, and the same as before where no life ends? argv: NAMES.. (looks laid aside or learned from)"""
import sys, os, pickle, numpy as np, torch
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [S + "one"]; torch.set_num_threads(1)
import sums90 as N, hand67 as h
RAW = ("x0", "mean", "off", "hands", "g", "alive", "over", "ticks")
for name in sys.argv[1:]:
    f = S + "one/held/looks/" + name + ".pkl"; f = f if os.path.exists(f) else S + "one/g67/looks/" + name + ".pkl"; rows = pickle.load(open(f, "rb"))["looks"]; rows = [rows[i] for i in np.random.default_rng(0).permutation(len(rows))[:60]]; k = {n: torch.from_numpy(np.stack([np.asarray(x[n], np.float64 if n not in ("alive", "over") else bool) for x in rows])) for n in RAW}; k["hands"] = k["hands"] / 4
    a = N.sums(*(k[n] for n in RAW)); b = [N.one(*(np.asarray(x[n]) / (4 if n == "hands" else 1) for n in RAW)) for x in rows]; c = [h.look(*(np.asarray(x[n]) / (4 if n == "hands" else 1) for n in RAW)) for x in rows]; whole = np.array([np.asarray(x["alive"]).all() for x in rows]); dead = np.array([not np.asarray(x["alive"]).any(0).all() for x in rows])
    def far(p, q, i): return max([float(np.nanmax(np.abs(p[i] - q[i])) / (np.nanmax(np.abs(q[i])) + 1e-30))] if i.any() else [0.])
    worst = {n: (far(a[n].numpy(), np.stack([x[n] for x in b]), np.ones(len(rows), bool)), far(np.stack([x[n] for x in b]), np.stack([x[n] for x in c]), whole), far(np.stack([x[n] for x in b]), np.stack([x[n] for x in c]), ~whole)) for n in h.KEYS}
    print(f"{name}: {whole.mean():.2f} of the looks without an end, {dead.mean():.2f} in which nobody lives at last | farthest apart, both forms {max(v[0] for v in worst.values()):.1e}, beside the old sums where no life ends {max(v[1] for v in worst.values()):.1e}, where one does " + " ".join(f"{n}:{v[2]:.2f}" for n, v in worst.items()))
