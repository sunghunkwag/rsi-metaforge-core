"""Tables of the development experiments whose outputs have the form {stream: {setting: (before, after, ...)}}."""
import json, sys, numpy as np
for name in sys.argv[1:]:
    d = {}
    for q in (0, 1): d.update(json.load(open(f'{name}_{q}.json')))
    confs = list(next(iter(d.values())))
    g = {c: np.array([100 * np.log(r[c][0] / r[c][1]) for r in d.values()]) for c in confs}
    print(f"== {name}: {len(d)} streams; gain of the rewriting in % and its difference from '{confs[0]}'")
    for c in confs:
        x = g[c] - g[confs[0]]
        n = len(next(iter(d.values()))[c])
        t = np.mean([r[c][2] for r in d.values()]) if n > 2 else float('nan')
        cpu = np.mean([r[c][3] for r in d.values()]) if n > 3 else float('nan')
        w = np.mean([r[c][4] for r in d.values()]) / 1e9 if n > 4 else float('nan')
        print(f"   {c:22s} {g[c].mean():6.2f}   {x.mean():+5.2f} +- {x.std(ddof=1) / np.sqrt(len(x)):.2f}   tries {t:.0f}  cpu {cpu:.2f}  work {w:.2f}")
