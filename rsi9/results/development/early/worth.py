"""how much computing is the grown author worth? the author of birth with 1 to 16 times the computing against the grown author with one share"""
import sys, json
sys.path.insert(0, '/home/claude/rsi9')
import numpy as np
from rsi9 import engine as E, exam as X
from rsi9.life import state, Improver, Record, Wake
from rsi9.experiments.exams import BY_HAND, panel
part = int(sys.argv[1]); D = '/home/claude/work/hosted4/lives/life_%s_%d.json'
last = Improver('self', state(json.load(open(D % ('self', 204))), 128)[0]); birth = Improver('self', E.BLANK); n = state(json.load(open(D % ('hand', 202))), 128)[1]; last.study(n); birth.study(n)
jobs = {'grown author, 1x': (last, 1), 'grown author, 4x': (last, 4), **{f'author of birth, {m}x': (birth, m) for m in (1, 2, 4, 8, 16)}}
out = {}
for k_, (k, i, x) in enumerate(panel('dev')):
    if k_ % 2 != part: continue
    row = {}
    for c, (im, m) in jobs.items(): q = X.acquire(im, n, BY_HAND, x, k_, Wake(work=.8e9 * m)); row[c] = (q['before'], q['after'], q['tries'], q['cpu'], q['work'])
    out[f'{k}/{i}'] = row; json.dump(out, open(f'/home/claude/work/worth_{part}.json', 'w'))
