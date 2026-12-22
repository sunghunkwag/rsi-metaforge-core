"""the final waking (council) against its control and against settings, on the development panel; authors of two rehearsal lives"""
import sys, json, time, dataclasses
sys.path.insert(0, '/home/claude/rsi9')
import numpy as np
from rsi9 import engine as E, exam as X
from rsi9.life import state, Improver, Wake
from rsi9.experiments.exams import BY_HAND, panel
part, conf, name = int(sys.argv[1]), json.loads(sys.argv[2]), sys.argv[3]
D = {s: {a: json.load(open(f'/home/claude/work/hosted/lives/life_{a}_{s}.json')) for a in ('self', 'hand')} for s in (201, 202)}
A = {}
for s, o in ((201, 202), (202, 201)):
    g, _ = state(D[s]['self'], 64); nrec = state(D[o]['hand'], 64)[1]
    A[s] = ({'self': Improver('self', g), 'birth': Improver('self', E.BLANK), 'hand': Improver('hand'), 'soup': Improver('soup')}, nrec)
    for q in ('self', 'birth'): A[s][0][q].study(nrec)
out = {}
for n, (k, i, x) in enumerate(panel('dev')):
    if n % 2 != part: continue
    for s, (imps, nrec) in A.items():
        r = {}
        for c, kw in conf.items():
            kw = dict(kw); imp = imps[kw.pop('who', 'self')]
            q = X.acquire(imp, nrec, BY_HAND, x, n, Wake(**kw)); r[c] = (q['before'], q['after'], q['tries'], q['cpu'], q['work'])
        out[f'{k}/{i}/{s}'] = r
    json.dump(out, open(f'/home/claude/work/{name}_{part}.json', 'w'))
