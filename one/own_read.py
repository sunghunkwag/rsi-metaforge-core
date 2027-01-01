"""How the one hand comes on by its own practice, body by body: what it brings a tick beside its teacher in the same worlds, in the first and in the last third of its visits. argv: DIR [-v]"""
import json, sys, collections, numpy as np
rows = collections.defaultdict(list)
for l in open(sys.argv[1] + "/told.txt"):
    r = json.loads(l)
    if "broke" in r: print(r["f"], "broke", r["broke"][:100]); continue
    rows[r["f"][:-4]].append(r)
gain = []
for f, rs in sorted(rows.items()):
    a, b = (np.array([r[k] for r in rs]) for k in ("brings", "home")); k = max(len(rs) // 3, 1); off = [np.mean([r["off"][-1] for r in x]) for x in (rs[:k], rs[-k:])]; u = abs(b).mean() + 1e-9; gain.append((a[-k:].mean() - a[:k].mean()) / u)
    print(f"{f:36s} {len(rs):3d} visits | one {a[:k].mean():9.4g} -> {a[-k:].mean():9.4g} | its teacher {b.mean():9.4g} | off {off[0]:.3f} -> {off[1]:.3f} | judge {rs[-1]['told'][-1]:.2f} moved {np.mean(rs[-1]['kl']):.3f}" + (" | " + " ".join(f"{x:.3g}" for x in a) if "-v" in sys.argv else ""))
print("middle of the gains, in what the teacher brings:", round(float(np.median(gain)), 3), "visits", sum(map(len, rows.values())))
