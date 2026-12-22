import sys, json, time
sys.path.insert(0, '/home/claude/rsi9')
import numpy as np
from scipy.stats import spearmanr
from rsi9 import engine as E, life as LF, world as W, exam as X
l = json.load(open('life_self_1.json')); core = tuple(l['hist'][12]['learner']); kept = [x for x in dict.fromkeys(l['kept']) if not x.startswith('!')]
HAND15 = ('', '0b', '0b1b', '0b1b2b', '0b1b2b3b', '0b1b2b3b4b5b', '0b1b2b3b4b5bl', 's7*0b+00b88*<?', '1b', '2b', '3b', '0b1bl', '0b1b2bl0b', 'p2%1b', 'p4%3b', '!')
rng = np.random.default_rng(0); L = [kept[i] for i in rng.permutation(len(kept))[:150]]; L += [LF.random_line(rng, False) for _ in range(100)]
rows = []
for k in W.kinds('gate') + W.kinds('train')[::3]:
    S = E.Streams([W.stream(k, 3)[:8192]]); S.set(HAND15); b = float(S.base[0])
    t = time.process_time(); g = np.array([b - float(S.added(x)[0]) for x in L]); tg = (time.process_time() - t) / len(L) * 1e3
    out = [k]
    for use in (8192, 4096, 2048):
        t = time.process_time(); r = np.array([S.resonance(x, use)[0] for x in L]); tr = (time.process_time() - t) / len(L) * 1e3
        o = np.argsort(-g)[:10]; top = np.argsort(-r)[:25]; out += [round(float(spearmanr(r, g)[0]), 3), round(len(set(o) & set(top)) / 10, 2), round(float(g[top].max() / g.max()), 3), round(tr, 2)]
    rows.append(out[1:]); print(f"{k:26s} try {tg:.2f} ms  best gain {g.max():6.0f} bits | 8K rho {out[1]:+.2f} top10 in best tenth {out[2]:.2f} best kept {out[3]:.2f} {out[4]} ms | 4K {out[5]:+.2f} {out[6]:.2f} {out[7]:.2f} {out[8]} ms | 2K {out[9]:+.2f} {out[10]:.2f} {out[11]:.2f} {out[12]} ms", flush=True)
print('mean', np.array(rows, dtype=float).mean(0).round(3).tolist())
