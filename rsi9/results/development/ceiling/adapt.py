"""Adapted learners for every development stream: system self of day 128 (seeds 1, 2, repaired core), 1, 4 and 16 shares of computing."""
import sys, json; sys.path.insert(0, 'REPO')
import numpy as np
from rsi9 import engine as E, exam as X
from rsi9.life import state, Improver, Wake
from rsi9.experiments.exams import panel
seed, shares = int(sys.argv[1]), [int(x) for x in sys.argv[2].split(',')]; out = f'frame/adapted_{seed}_{"_".join(map(str, shares))}.json'
L = json.load(open(f'registered/lives/life_self_{seed}.json')); last, rec = state(L, 128); im = Improver('self', last); im.study(rec); rows = []
for k_, (k, i, x) in enumerate(panel('dev')):
    for m in shares:
        q = X.acquire(im, rec, last, x, 1000 * seed + k_, Wake(work=.8e9 * m)); rows.append({'kind': k, 'instance': i, 'share': m, 'learner': q['learner'], 'before': q['before'], 'after': q['after'], 'cpu': q['cpu'], 'tries': q['tries']})
    json.dump(rows, open(out, 'w'))
