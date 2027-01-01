"""Does the one hand still come nearer to its teachers as it learns? Out of DIR/lives.txt: by windows of lessons, how far the one hand comes from hands by chance to its teacher (bodies as witnesses, each only beside itself in the window before), and how far off it is. argv: DIR BORDERS.."""
import json, sys, os, collections, numpy as np
at, borders = sys.argv[1], [int(x) for x in sys.argv[2:]]; w = np.array([32, 32, 64, 128, 256]) / 512; got = [collections.defaultdict(list) for _ in borders]; off = [collections.defaultdict(list) for _ in borders]
for l in open(at + "/lives.txt"):
    r = json.loads(l)
    if "broke" in r or "one" not in r or "home" not in r or "blind" not in r: continue
    k = int(np.searchsorted(borders, r["lessons"], "right")) - 1
    if k < 0: continue
    f = os.path.basename(r["f"])[:-4]; got[k][f].append([np.array(r[q]) @ w for q in ("one", "home", "blind")]); off[k][f].append(np.mean(r["off"]))
def share(f, k):
    a = np.array(got[k][f]).mean(0); every = np.concatenate([np.array(g[f]) for g in got if f in g]); far = every[:, 1].mean() - every[:, 2].mean(); return (a[0] - a[2]) / far, (a[1] - a[2]) / far
for k in range(len(borders)):
    fs = [f for f in got[k] if (np.concatenate([np.array(g[f]) for g in got if f in g])[:, 1:] @ [1, -1]).mean() > 0]; s = np.array([share(f, k) for f in fs]); line = f"from {borders[k]:6d}: {sum(len(v) for v in got[k].values()):4d} visits, {len(fs)} bodies | share middle {np.median(s[:, 0]):+.2f}, mean {np.clip(s[:, 0], -1, 2).mean():+.2f} (teacher {np.clip(s[:, 1], -1, 2).mean():.2f}) | off {np.mean([np.mean(off[k][f]) for f in fs]):.3f}"
    if k:
        both = [f for f in fs if f in got[k - 1]]
        if len(both) > 2: d = np.array([np.clip(share(f, k)[0], -1, 2) - np.clip(share(f, k - 1)[0], -1, 2) for f in both]); e = np.array([np.mean(off[k][f]) - np.mean(off[k - 1][f]) for f in both]); line += f" | beside the window before, the same {len(both)} bodies: share {d.mean():+.3f} ({d.std(ddof=1) / len(d) ** .5:.3f}), off {e.mean():+.4f} ({e.std(ddof=1) / len(e) ** .5:.4f})"
    print(line)
