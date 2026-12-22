"""The grown author with the state it had in the registered runs (damaged) and with the repair, on the development streams:
   effect.py PKG OUT PART PARTS   (PKG: the package folder to use)"""
import sys, json
sys.path.insert(0, sys.argv[1])
import numpy as np
from rsi9 import engine as E, exam as X
from rsi9.life import state, Improver, improver_of, Record, Wake
from rsi9.experiments.exams import BY_HAND, panel
assert E.__file__.startswith(sys.argv[1]), E.__file__
out, part, parts = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); D = 'registered/lives/life_%s_%d.json'
rows = []
for seed in (1, 2, 3, 4):
    L = json.load(open(D % ('self', seed))); H = json.load(open(D % ('hand', seed))); n = state(json.load(open(D % ('hand', seed + 1))), 128)[1]
    last, rec = state(L, 128); hand, hrec = state(H, 128)
    a, b, s = Improver('self', last), Improver('self', E.BLANK), Improver('self', last)
    a.study(n); b.study(n); s.study(rec)
    jobs = {'author last': (a, n, BY_HAND), 'author birth': (b, n, BY_HAND), 'improver self': (s, rec, BY_HAND), 'improver hand': (Improver('hand'), hrec, BY_HAND),
            'system self': (s, rec, last), 'system hand': (Improver('hand'), hrec, hand)}
    if len(sys.argv) > 5: jobs = {k: v for k, v in jobs.items() if k in sys.argv[5].split(',')}
    for k_, (k, i, x) in enumerate(panel('dev')):
        if k_ % parts != part: continue
        for c, (im, r, l) in jobs.items():
            q = X.acquire(im, r, l, x, 1000 * seed + k_, Wake()); rows.append((seed, k, c, q['after'], q['tries'], q['cpu'], float(np.mean([len(z) for z in q['kept']] or [0]))))
        json.dump(rows, open(out, 'w'))
