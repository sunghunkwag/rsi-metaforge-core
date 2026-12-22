import sys, json
sys.path.insert(0, '/home/claude/rsi9')
import numpy as np
from rsi9 import engine as E, life as LF, world as W, exam as X
part = int(sys.argv[1]); l = json.load(open('life_self_1.json')); h = l['hist'][12]; core = tuple(h['learner'])
HAND15 = ('', '0b', '0b1b', '0b1b2b', '0b1b2b3b', '0b1b2b3b4b5b', '0b1b2b3b4b5bl', 's7*0b+00b88*<?', '1b', '2b', '3b', '0b1bl', '0b1b2bl0b', 'p2%1b', 'p4%3b', '!')
hr = json.load(open('life_hand_1.json')); nrec = LF.Record(hr['kept'], hr['dropped']); print(len(nrec.kept), len(nrec.dropped))
xs = [(k, i, W.stream(k, i)) for i in (3, 1) for p in ('gate', 'train') for k in W.kinds(p)]
confs = {'hand': LF.Improver('hand'), 'over5': LF.Improver('self', core), 'over10': LF.Improver('self', core, over=10), 'over2': LF.Improver('self', core, over=2), 'T.7': LF.Improver('self', core, temperature=.7), 'T1.4': LF.Improver('self', core, temperature=1.4),
         'blank': LF.Improver('self', E.BLANK), 'rand.1': LF.Improver('self', core, random=.1), 'soup': LF.Improver('soup')}
for c in confs.values():
    if c.mode == 'self': c.study(nrec)
out = {}
for i, (k, j, x) in enumerate(xs):
    if i % 2 != part: continue
    row = {}
    for c, imp in confs.items():
        r = X.acquire(imp, nrec, HAND15, x, i); row[c] = (r['before'], r['after'], r['tries'], r['cpu'], r['work'])
    out[f'{k}/{j}'] = row
json.dump(out, open(f'tune2_{part}.json', 'w'))
