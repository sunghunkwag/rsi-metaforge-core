import sys, json
sys.path.insert(0, '/home/claude/rsi9')
import numpy as np
from rsi9 import engine as E, life as LF, world as W, exam as X
part = int(sys.argv[1]); l = json.load(open('life_self_1.json')); h = l['hist'][12]; core, rec = tuple(h['learner']), LF.Record(l['kept'][:h['kept']], l['dropped'][:h['dropped']])
HAND15 = ('', '0b', '0b1b', '0b1b2b', '0b1b2b3b', '0b1b2b3b4b5b', '0b1b2b3b4b5bl', 's7*0b+00b88*<?', '1b', '2b', '3b', '0b1bl', '0b1b2bl0b', 'p2%1b', 'p4%3b', '!')
hr = json.load(open('life_hand_1.json')); nrec = LF.Record(hr['kept'], hr['dropped'])
xs = [(k, W.stream(k, 3)) for p in ('gate', 'train') for k in W.kinds(p)]
confs = {'base': ({}, {}), 'n20b1': (dict(n=20, best=1), {}), 'n20b2': (dict(n=20, best=2), {}), 'n60b3': (dict(n=60, best=3), {}), 'rand.1': ({}, dict(random=.1)), 'rand.4': ({}, dict(random=.4)), 'over3': ({}, dict(over=3)), 'over30': ({}, dict(over=30)), 'sel.15': ({}, dict(selectors=.15)), 'hand': ({}, 'hand')}
out = {}
for i, (k, x) in enumerate(xs):
    if i % 2 != part: continue
    row = {}
    for c, (w, im) in confs.items():
        imp = LF.Improver('hand') if im == 'hand' else LF.Improver('self', core, **im)
        r = X.acquire(imp, nrec, HAND15, x, i, LF.Wake(**w)); row[c] = (r['before'], r['after'], r['tries'], r['cpu'], r['work'])
    out[k] = row
json.dump(out, open(f'tune1_{part}.json', 'w'))
