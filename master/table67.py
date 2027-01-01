"""argv: BASEDIRS(,) SPANDIR ; what the judged ways bring beside today's way in the same visits; every body one witness"""
import sys, glob, os, pickle, numpy as np
base, rows = {}, {}
for d in sys.argv[1].split(","):
    for f in glob.glob(d + "/*.pkl"):
        r = pickle.load(open(f, "rb"))
        for (w, v), x in r["got"].items(): base.setdefault(r["name"], {}).setdefault(w, {})[v] = np.asarray(x[0]).reshape(-1, 64).sum(1)
for f in glob.glob(sys.argv[2] + "/*.pkl"):
    r = pickle.load(open(f, "rb")); sp = f.split(".")[-2]
    for (w, v), x in r["got"].items(): base.setdefault(r["name"], {}).setdefault(w + sp, {})[v] = np.asarray(x[0]).reshape(-1, 64).sum(1)
ways = []
for name, g in sorted(base.items()):
    if "quick" not in g or len(g) < 2: continue
    s = np.sqrt(np.mean([np.var(np.concatenate(list(x.values()))) for x in g.values()])) + 1e-9; rows[name] = {w: np.mean([x[v].mean() - g["quick"][v].mean() for v in x if v in g["quick"]]) / s for w, x in g.items() if w != "quick"}; ways += [w for w in rows[name] if w not in ways]
ways = [w for w in ways if w not in ("four", "next")]; print(" " * 38 + " ".join(f"{w:>9s}" for w in ways))
for n, r in rows.items(): print(f"{n:38s}" + " ".join(f"{r[w]:+9.2f}" if w in r else " " * 9 for w in ways))
full = [r for r in rows.values() if all(w in r for w in ways)]
for k, some in (("all", list(rows.values())), ("where all ways were lived", full)):
    for w in ways:
        m = np.array([r[w] for r in some if w in r])
        if len(m) > 1: print(f"{k}: {w}: {m.mean():+.3f} ({m.std(ddof=1) / len(m) ** .5:.3f}) in {len(m)}, ahead in {(m > 0).sum()}")
