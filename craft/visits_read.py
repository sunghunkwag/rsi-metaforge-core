"""What the ways bring beside today's, in spreads of a stretch, every body one witness (the mean of its visits), and with the price of the real moments (.45 a doubling). argv: DIRS.. [-v]"""
import sys, glob, os, re, pickle, numpy as np
ROWS, way, w = {}, {}, np.array([1, -1.27])
for d in [a for a in sys.argv[1:] if a != "-v"]:
    for p in sorted(glob.glob(d + "/*.pkl")):
        got = pickle.load(open(p, "rb"))["got"]; ways = sorted({a for a, _ in got}); vs = sorted({v for _, v in got if all(got.get((a, v)) is not None for a in ways)})
        for v in vs: ROWS.setdefault(re.sub(r'\.\d+$', '', os.path.basename(p)[:-4]), []).append({a: ((np.asarray(got[a, v][0]) @ w).reshape(8, -1).mean(1), float(got[a, v][3][0])) for a in ways})
names = sorted({a for r in ROWS.values() for x in r for a in x if a != "quick"})
for f, r in sorted(ROWS.items()):
    line = f"{f:34s} {len(r)} visits"
    for a in names:
        x = [q for q in r if a in q]
        if not x: line += f" | {a} -"; continue
        s = np.concatenate([np.r_[q["quick"][0], q[a][0]] for q in x]).std() + 1e-12; gain = np.mean([q[a][0].mean() - q["quick"][0].mean() for q in x]) / s; much = np.sum([q[a][1] for q in x]) / np.sum([q["quick"][1] for q in x]); way.setdefault(a, []).append((gain, much)); line += f" | {a} {gain:+.2f} at {much:.2f}"
    if "-v" in sys.argv: print(line)
for a, v in way.items(): x, m = np.array(v).T; left = x - .45 * np.log2(m); print(f"{a:20s} {x.mean():+.3f} ({x.std(ddof=1) / len(x) ** .5:.3f}) in {len(x)} bodies, ahead in {(x > 0).sum()} | real moments {np.exp(np.log(m).mean()):.2f} | what is left {left.mean():+.3f} ({left.std(ddof=1) / len(x) ** .5:.3f}), ahead in {(left > 0).sum()}")
