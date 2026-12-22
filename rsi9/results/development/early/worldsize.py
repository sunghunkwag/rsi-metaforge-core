"""does a richer world make a better learner of kinds it is never awake in? lives in 4, 8 and 16 train kinds, exams on the gate kinds"""
import sys, json, time
sys.path.insert(0, '/home/claude/rsi9')
import numpy as np
from rsi9 import engine as E, world, exam as X, life as L
part = int(sys.argv[1]); days = 24; real = world.kinds; rows = []
for n, (seed, size) in enumerate([(301, 16), (301, 4), (302, 4), (302, 16), (301, 8), (302, 8), (303, 16), (303, 4)]):
    if n % 2 != part: continue
    T = real('train'); pick = [T[i] for i in np.random.default_rng([seed, 5]).permutation(16)[:size]]
    world.kinds = lambda pool: [k for k in T if k in pick] if pool == 'train' else real(pool)
    t = time.time(); d = L.live('self', seed, world, L.Life(days=days), log=lambda s: None); g, rec = L.state(d, days); imp = L.Improver('self', g); imp.study(rec); r = []
    for i, k in enumerate(real('gate')):
        for inst in (3,):
            q = X.acquire(imp, rec, g, world.stream(k, inst), i, L.Wake()); r.append((q['before'], q['after']))
    v = np.log(np.array(r)); rows.append(dict(seed=seed, kinds=size, before=float(np.exp(v[:, 0].mean())), after=float(np.exp(v[:, 1].mean())), slots=len(E.split(g)[0]), each=r)); print({k: x for k, x in rows[-1].items() if k != 'each'}, round(time.time() - t), 's', flush=True)
    json.dump(rows, open(f'/home/claude/work/worldsize_{part}.json', 'w'))
