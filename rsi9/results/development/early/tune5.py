import sys, json
sys.path.insert(0, '/home/claude/rsi9')
import numpy as np
from rsi9 import engine as E, life as LF, world as W, exam as X
part = int(sys.argv[1]); l = json.load(open('life_self_1.json')); core = tuple(l['hist'][12]['learner'])
HAND15 = ('', '0b', '0b1b', '0b1b2b', '0b1b2b3b', '0b1b2b3b4b5b', '0b1b2b3b4b5bl', 's7*0b+00b88*<?', '1b', '2b', '3b', '0b1bl', '0b1b2bl0b', 'p2%1b', 'p4%3b', '!')
hr = json.load(open('life_hand_1.json')); nrec = LF.Record(hr['kept'], hr['dropped'])
xs = [(k, i, W.stream(k, i)) for i in (3, 1) for p in ('gate', 'train') for k in W.kinds(p)]
R, N = LF.Wake(), LF.Wake(recall=0)
confs = {'self': (LF.Improver('self', core), R), 'hand': (LF.Improver('hand'), R), 'blank': (LF.Improver('self', E.BLANK), R),
         'self-norec': (LF.Improver('self', core), N), 'hand-norec': (LF.Improver('hand'), N), 'blank-norec': (LF.Improver('self', E.BLANK), N), 'soup': (LF.Improver('soup'), N),
         'self-over1': (LF.Improver('self', core, over=1, critic=False), R), 'self-over2': (LF.Improver('self', core, over=2), R)}
for c, _ in confs.values():
    if c.mode == 'self': c.study(nrec)
out = {}
for i, (k, j, x) in enumerate(xs):
    if i % 2 != part: continue
    row = {}
    for c, (imp, cfg) in confs.items():
        r = X.acquire(imp, nrec, HAND15, x, i, cfg); row[c] = (r['before'], r['after'], r['tries'], r['cpu'], r['work'])
    out[f'{k}/{j}'] = row
json.dump(out, open(f'tune5_{part}.json', 'w'))
