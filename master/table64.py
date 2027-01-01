"""argv: FILES.pkl.. ; what every way brings beside the first one in the same visits, in spreads of a stretch of 64 moments; every body one witness"""
import sys, pickle, numpy as np
rows = {}
for f in sys.argv[1:]:
    r = pickle.load(open(f, "rb")); g = r["got"]; ways = list(dict.fromkeys(k[0] for k in g)); vs = sorted({k[1] for k in g}); st = lambda w, v: np.asarray(g[w, v][0]).reshape(-1, 64).sum(1)
    s = np.sqrt(np.mean([np.var(np.concatenate([st(w, v) for v in vs])) for w in ways])) + 1e-9; rows[r["name"]] = {w: [(st(w, v).mean() - st(ways[0], v).mean()) / s for v in vs] for w in ways[1:]}
    print(f"{r['name']:38s} {ways[0]} {np.mean([st(ways[0], v).mean() for v in vs]) / 64:8.3g} | " + " | ".join(f"{w} {np.mean([st(w, v).mean() for v in vs]) / 64:8.3g} {np.mean(x):+.2f} ({' '.join(f'{y:+.1f}' for y in x)})" for w, x in rows[r["name"]].items()))
ways = list(dict.fromkeys(w for x in rows.values() for w in x))
for w in ways:
    m = np.array([np.mean(x[w]) for x in rows.values() if w in x]); print(f"{w}: {m.mean():+.3f} ({m.std(ddof=1) / len(m) ** .5 if len(m) > 1 else 0:.3f}) in {len(m)} bodies, ahead in {(m > 0).sum()}, middle {np.median(m):+.2f}")
if "both" in ways and "swayed" in ways:
    m = np.array([np.mean(x["both"]) - max(np.mean(x["swayed"]), -9) for x in rows.values() if "both" in x and "swayed" in x]); print(f"both beside swayed: {m.mean():+.3f} ({m.std(ddof=1) / max(len(m), 2) ** .5 if len(m) > 1 else 0:.3f}) in {len(m)}, ahead in {(m > 0).sum()}")
