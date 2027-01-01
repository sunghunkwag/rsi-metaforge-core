"""Where the practice of the one hand has brought something: out of what it did by itself in the pools, beside hands by chance in the same worlds. argv: LIVES.txt(of a DIR) NET.pkl OUT.pkl LISTS(of bodies that have practised).. ; env FROM (lessons)
A body that has practised and is not among those lived here has nothing to show: (0, 0). Every visit has a pace of its own, so what a moment brings is not the same from visit to visit: what it did better is taken beside how large both are in that visit, (one - chance) / (|one| + |chance|)."""
import json, sys, os, pickle, collections, numpy as np
lives, net, out, *lists = sys.argv[1:]; got, w = collections.defaultdict(list), np.array([32, 32, 64, 128, 256]) / 512; teachers = {}
for l in open(lives):
    r = json.loads(l)
    if "broke" in r or "one" not in r or "blind" not in r or r["lessons"] < int(os.environ.get("FROM", 0)): continue
    one, blind, home = (float(np.array(r[k]) @ w) if k in r else np.nan for k in ("one", "blind", "home")); beside = lambda a: (a - blind) / (abs(a) + abs(blind) + 1e-30); got[os.path.basename(r["f"])[:-4].replace("MetaWorld_", "MetaWorld/").replace("sisl_", "sisl/")].append((beside(one), beside(home), one, home, blind))
practised = {l.strip(): (0., 0.) for p in lists for l in open(p) if l.strip()}
for f, x in sorted(got.items()):
    a = np.array(x); n = len(a); e = float(a[:, 0].std(ddof=1) / n ** .5) if n > 1 else float("inf"); practised[f] = (float(a[:, 0].mean()), e); print(f"{f:36s} {n:3d} visits | beyond chance {a[:, 0].mean():+6.2f} ({e:.2f}), its teacher {np.nanmean(a[:, 1]):+6.2f} | a moment brings {a[:, 2].mean():8.3g}, its teacher {np.nanmean(a[:, 3]):8.3g}, chance {a[:, 4].mean():8.3g} | {'leads' if practised[f][0] > 2 * e else 'DOES NOT LEAD'}")
print("nothing to show:", " ".join(k for k, v in practised.items() if v == (0., 0.))); k = pickle.load(open(net, "rb")); k["practised"] = practised; pickle.dump(k, open(out, "wb"))
print(k["lessons"], "lessons;", sum(a > 2 * e for a, e in practised.values()), "of", len(practised), "bodies are led ->", out)
