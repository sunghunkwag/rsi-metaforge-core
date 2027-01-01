"""Whether the same looks are told alike in all three ways in which they are summed: hand67.look (numpy, one by one), shaken.sums (many at once, in single precision), and as in a pack, where sights are single precision. argv: PROGRAM LOOKS.pkl.."""
import sys, pickle
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [sys.argv[1], S + "one"]; sys.dont_write_bytecode = True
import numpy as np, torch, hand73 as H, shaken73
torch.set_num_threads(1)
NAMES = ["own", "spread", "quick", "kurt", "live", "there"] + [f"part{i}" for i in range(6)] + [f"|odd{i}|" for i in range(6)]
for f in sys.argv[2:]:
    r = pickle.load(open(f, "rb")); D, J, rows = r["D"], r["J"], r["looks"]; v = np.array([k["visit"] for k in rows]); pick = [np.flatnonzero(v == q)[:6] for q in np.unique(v)[:6]]; new = []
    sh = shaken73.Shaken(f); told = {"a": [], "b": [], "c": []}
    for p in pick:
        one = [H.h.look(x["x0"], x["mean"], x["off"], x["hands"] / 4, x["g"], x["alive"], x["over"], x["ticks"]) for x in (rows[i] for i in p)]; a = {q: torch.from_numpy(np.stack([o[q] for o in one])).sum(0, keepdim=True) for q in H.KEYS}; b = {q: sh.all[q][torch.from_numpy(p)].sum(0, keepdim=True) for q in H.KEYS}; three = []
        for i in p:
            x = rows[i]; sees = (x["mean"].astype(np.float64) + x["off"]).astype(np.float32).astype(np.float64); alive = np.asarray(x["alive"], float); m = (sees * alive[..., None]).sum(0) / np.maximum(alive.sum(0), 1)[:, None]; three.append(H.h.look(x["x0"], m, (sees - m) * alive[..., None], x["hands"] / 4, x["g"], alive, x["over"], x["ticks"]))
        c = {q: torch.from_numpy(np.stack([o[q] for o in three])).sum(0, keepdim=True) for q in H.KEYS}
        for n, s in (("a", a), ("b", b), ("c", c)): *t, u = H.told_before(s, D, J); told[n].append([t[1][0].numpy(), t[0][0].numpy(), t[2][0].numpy(), t[3][0].numpy(), u["live"][0].numpy()])
    for n in "bc":
        e = np.stack([np.abs(x[0] - y[0]) for x, y in zip(told["a"], told[n])]); live = np.stack([x[4] for x in told["a"]]) > 0; big = [(k, float(e[~live][:, k].mean()) if (~live).any() else 0., float(e[live][:, k].mean())) for k in range(e.shape[2])]
        print(f"{f.split('/')[-1][:-4][-22:]:22s} {'many at once' if n == 'b' else 'as in a pack':12s} still readings {(~live).mean():.2f} | even parts that differ (mean over still, over moving): " + " ".join(f"{NAMES[k]} {p:.2f},{q:.2f}" for k, p, q in big if max(p, q) > .03) + f" | odd {max(np.abs(x[1] - y[1]).max() for x, y in zip(told['a'], told[n])):.2f} ties {max(np.abs(x[2] - y[2]).max() for x, y in zip(told['a'], told[n])):.2f} rel {max(np.abs(x[3] - y[3]).max() for x, y in zip(told['a'], told[n])):.2f}")
