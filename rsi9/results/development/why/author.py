"""Diagnostics of RSI-9 (repaired lives 17-20, day 128) on the 28 development streams, at equal modelled computing.
   own          the author of day 128 with its own record rewrites the learner written by hand (as 'improver self 128')
   own-varied   the same, every line of its record kept once (its last occurrence)
   own-ordered  own record; before writing, the author reads its own lines ordered by what each carries on this stream
                (most last); the ordering is given for free (an oracle: is there anything in it?)
   both         varied and ordered
   hand-record  the author of day 128 with the record of the hand life of the same seed
   hand         hand-written variation with its own record (as 'improver hand 128')
   python diag.py PART PARTS OUT"""
import sys, json
sys.path.insert(0, 'REPO')
import numpy as np
from rsi9 import engine as E, exam as X
from rsi9.life import state, Improver, Record, Wake
from rsi9.experiments.exams import BY_HAND, panel

class Ordered(Improver):
    stream = None
    def begin(self, record, learner):
        if self.stream is not None:
            ns = E.METER.ns
            S = E.Streams([self.stream]); base = float(S.set(learner)[0])
            slots, sels = E.split(learner)
            loss = {p: float(S.trial(tuple(q for q in slots if q != p) + tuple('!' + s for s in sels))['base'][0]) - base for p in slots}
            E.METER.ns = ns
            learner = tuple(sorted(slots, key=lambda p: loss[p])) + tuple('!' + s for s in sels)
        super().begin(record, learner)

def once(lines):
    seen, out = set(), []
    for x in reversed(lines):
        if x not in seen: seen.add(x); out.append(x)
    return out[::-1]

part, parts, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
D = 'repaired/lives/life_%s_%d.json'
rows = []
for seed in (17, 18, 19, 20):
    L, H = json.load(open(D % ('self', seed))), json.load(open(D % ('hand', seed)))
    last, rec = state(L, 128); _, hrec = state(H, 128)
    varied = Record(once(rec.kept), once(rec.dropped))
    jobs = {'own': (Improver('self', last), rec), 'own-varied': (Improver('self', last), varied), 'own-ordered': (Ordered('self', last), rec),
            'both': (Ordered('self', last), varied), 'hand-record': (Improver('self', last), hrec), 'hand': (Improver('hand'), hrec)}
    for k_, (k, i, x) in enumerate(panel('dev')):
        if k_ % parts != part: continue
        for name, (im, r) in jobs.items():
            if isinstance(im, Ordered): im.stream = x[:len(x) // 2]
            q = X.acquire(im, r, BY_HAND, x, 1000 * seed + k_, Wake())
            rows.append((seed, k, name, q['after'], q['cpu']))
        json.dump(rows, open(out, 'w'))
