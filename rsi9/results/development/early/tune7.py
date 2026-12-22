import sys, json
sys.path.insert(0, '/home/claude/rsi9')
import numpy as np
from rsi9 import engine as E, life as LF, world as W, exam as X
part = int(sys.argv[1]); l = json.load(open('life_self_1.json')); core = tuple(l['hist'][12]['learner'])
HAND15 = ('', '0b', '0b1b', '0b1b2b', '0b1b2b3b', '0b1b2b3b4b5b', '0b1b2b3b4b5bl', 's7*0b+00b88*<?', '1b', '2b', '3b', '0b1bl', '0b1b2bl0b', 'p2%1b', 'p4%3b', '!')
hr = json.load(open('life_hand_1.json')); nrec = LF.Record(hr['kept'], hr['dropped'])
xs = [(k, i, W.stream(k, i)) for i in (3, 1) for p in ('gate', 'train') for k in W.kinds(p)]
A = LF.Improver('self', core); A.study(nrec)
confs = {'base': LF.Wake(), 'price2': LF.Wake(price=2.), 'price5': LF.Wake(price=5.), 'prune': LF.Wake(prune=True), 'prune+2': LF.Wake(prune=True, price=2.), 'prune+5': LF.Wake(prune=True, price=5.), 'h120': LF.Wake(heard=120, slots=12), 'h40': LF.Wake(heard=40, slots=8), 'l2048': LF.Wake(listen=2048, heard=100)}
out = {}
for i, (k, j, x) in enumerate(xs):
    if i % 2 != part: continue
    row = {}
    for c, cfg in confs.items():
        r = X.acquire(A, nrec, HAND15, x, i, cfg); row[c] = (r['before'], r['after'], r['tries'], r['cpu'], r['work'], float(np.mean([len(q) for q in r['kept']] or [0])))
    out[f'{k}/{j}'] = row
json.dump(out, open(f'tune7_{part}.json', 'w'))
