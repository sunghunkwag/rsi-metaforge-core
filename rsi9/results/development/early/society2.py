"""newcomers from several authors in one council: half by one, half by the other"""
import sys, json
sys.path.insert(0, '/home/claude/rsi9')
import numpy as np
from rsi9 import engine as E, exam as X
from rsi9.life import state, Improver, Wake
from rsi9.experiments.exams import BY_HAND, panel
class Both:
    """two improvers that share a record: each writes its part of the newcomers; both are told everything"""
    def __init__(self, *imps): self.imps = imps; self.mode = 'both'; self.turn = 0
    def study(self, r):
        for i in self.imps: i.mode == 'self' and i.study(r)
    def begin(self, r, l):
        for i in self.imps: i.begin(r, l)
    def note(self, *a):
        for i in self.imps: i.note(*a)
    def propose(self, rng, n, new, selector):
        k = len(self.imps); out = []
        for j, i in enumerate(self.imps): out += i.propose(rng, n // k + (1 if (j + self.turn) % k < n % k else 0), new, selector)
        self.turn += 1; return out
part = int(sys.argv[1]); D = {s: {a: json.load(open(f'/home/claude/work/hosted/lives/life_{a}_{s}.json')) for a in ('self', 'hand')} for s in (201, 202, 203, 204)}
G = {s: state(D[s]['self'], 64)[0] for s in D}; A = {}
for s, o in ((201, 202), (202, 201)):
    nrec = state(D[o]['hand'], 64)[1]; one = lambda g: Improver('self', g)
    A[s] = ({'self': one(G[s]), 'hand': Improver('hand'), 'self+hand': Both(one(G[s]), Improver('hand')), 'self+self of another life': Both(one(G[s]), one(G[203])), 'self+self at day 8': Both(one(G[s]), one(state(D[s]['self'], 8)[0])),
             'four selves': Both(one(G[s]), one(G[202 if s == 201 else 201]), one(G[203]), one(G[204])), 'self+birth': Both(one(G[s]), one(E.BLANK))}, nrec)
    for i in A[s][0].values():
        if i.mode != 'hand': i.study(nrec)
out = {}
for n, (k, i, x) in enumerate(panel('dev')):
    if n % 2 != part: continue
    for s, (imps, nrec) in A.items():
        r = {}
        for c, imp in imps.items(): q = X.acquire(imp, nrec, BY_HAND, x, n, Wake()); r[c] = (q['before'], q['after'], q['tries'], q['cpu'], q['work'])
        out[f'{k}/{i}/{s}'] = r
    json.dump(out, open(f'/home/claude/work/society2_{part}.json', 'w'))
