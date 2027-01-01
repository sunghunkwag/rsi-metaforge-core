"""Does the judge's word tell in a visit what comes next? In the recorded looks (sixteen held hands from one place): the judge's word of where every hand has led after eight moments beside what comes in the eight moments after that, within every look. argv: PROGRAM HANDS_DIR LOOKS_DIR NAMES(.pkl).."""
import os, sys, pickle
if __name__ == "__main__":
    program, hands, looks, *names = sys.argv[1:]; sys.path.insert(0, program); sys.dont_write_bytecode = True
    import numpy as np
    from studies.liquid_mind import practice as P
    silu = lambda x: x / (1 + np.exp(-np.clip(x, -60, 60)))
    for f in names:
        k = pickle.load(open(f"{hands}/{f}", "rb")); rows = pickle.load(open(f"{looks}/{f}", "rb"))["looks"]; D, J, unit = len(k["know"]["mean"]) - P.CAME, len(k["loud"]), k["unit"]; know = P.Hand(D, J, np.random.default_rng(0), k["know"]); j = {n: np.array(x) for n, x in k["judge"].items()}; a, b, c = "abc" if "a.weight" in j else "024"
        judge = lambda x: (silu(silu(x @ j[a + ".weight"].T + j[a + ".bias"]) @ j[b + ".weight"].T + j[b + ".bias"]) @ j[c + ".weight"].T + j[c + ".bias"])[:, 0] * unit
        q, each = np.zeros(4), {}
        for r in rows[:: max(len(rows) // 400, 1)]:
            z = r["mean"][None] + r["off"]; n, ticks = len(z), float(r["ticks"][0]); h = np.repeat(r["hands"][:, None] / 4., 6, 1); g = r["g"]; late = np.zeros((n, 16)); e = np.exp(-ticks / P.LATELY)
            for t in range(16): late[:, t] = e * (late[:, t - 1] if t else 0) + (1 - e) * g[:, t] / ticks
            word = lambda t: judge(know.feel(np.concatenate([z[:, t], np.stack([g[:, t] / ticks, late[:, t]], 1) / unit], 1), np.concatenate([z[:, t] - z[:, t - 1], np.zeros((n, P.CAME))], 1) / ticks ** .5, np.full(n, .3), h, ticks, np.full(n, r["delay"])))
            fine = r["over"][:, :8].sum(1) == 0
            if fine.sum() < 4: continue
            v, after = word(7), (g[:, 8:] * P.FADE_ ** (ticks * np.arange(8))).sum(1); before = (g[:, :8] * P.FADE_ ** (ticks * np.arange(8))).sum(1); v, after, before = (x[fine] - x[fine].mean() for x in (v, after, before)); share = 1 - P.FADE_ ** (8 * ticks)
            q += v @ after, v @ v, after @ after, share * (v @ v); u = each.setdefault(r["visit"], np.zeros(4)); u += v @ after, v @ v, after @ after, share * (v @ v)
        w = np.array(list(each.values())); print(f"{f[:-4]:34s} r {q[0] / (q[1] * q[2] + 1e-30) ** .5:+.2f}  slope beside what a right judge would have {q[0] / (q[3] + 1e-30):+.2f} | by visit: r {np.percentile(w[:, 0] / (w[:, 1] * w[:, 2] + 1e-30) ** .5, [10, 50, 90]).round(2)} slope {np.percentile(w[:, 0] / (w[:, 3] + 1e-30), [10, 50, 90]).round(2)} in {len(w)} visits", flush=True)
