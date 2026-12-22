"""lives that meet: every MEET days the learners of all of them sit in one council with the learner of each (two sessions);
between meetings they live apart, in the worlds of the hosted rehearsal's lives of the same seeds"""
import sys, json, time, os, dataclasses
sys.path.insert(0, '/home/claude/rsi9')
import numpy as np
from rsi9 import engine as E, world
from rsi9.life import *
mine, everyone, DAYS, MEET, tag = [int(s) for s in sys.argv[1].split(',')], [int(s) for s in sys.argv[2].split(',')], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
OUT = f'/home/claude/work/{tag}'; os.makedirs(OUT, exist_ok=True)
def put(p, d): open(p + '.tmp', 'w').write(json.dumps(d)); os.replace(p + '.tmp', p)
class One:
    def __init__(self, seed):
        self.seed, self.learner, self.rec, self.author, self.imp, self.order, self.today = seed, tuple(E.BLANK), Record(), None, None, [], []
        self.out = {'arm': 'self', 'seed': seed, 'days': [{'day': 0, 'learner': list(self.learner), 'kept': 0, 'dropped': 0}]}
    def day(self, day, cfg):
        kinds = world.kinds('train'); outer, inner = np.random.default_rng([20261222, 9, self.seed, day]), np.random.default_rng([20261222, 10, self.seed, day])
        while len(self.order) < cfg.streams: self.order += [int(i) for i in outer.permutation(len(kinds))]
        if self.imp is None or self.learner != self.author: self.imp, self.author = improver_of('self', self.learner), self.learner
        wakes, taken = [], []
        for _ in range(cfg.streams):
            k = kinds[self.order.pop(0)]; x = world.stream(k, int(outer.integers(0, 3)), int(outer.integers(0, 8193)), WAKE_BYTES)
            _, kept, dropped, course = wake(self.imp, self.rec, self.learner, x, inner, cfg.wake); self.rec.kept += kept; self.rec.dropped += dropped; self.today += kept; wakes.append((k, course[0][2], course[-1][2], course[-1][1], len(kept)))
        if day <= cfg.youth or day % cfg.rest == 0:
            self.learner, taken, dropped, _ = sleep(self.imp, self.rec, self.learner, self.today, world.batches, outer, inner, cfg.sleep); self.rec.kept += taken; self.rec.dropped += dropped; self.today = []
        self.outer, self.inner, self.wakes, self.taken = outer, inner, wakes, taken
    def meet(self, day, lines):
        for _ in range(2):
            g, taken, dropped, _ = sleep(self.imp, self.rec, self.learner, [x for x in lines if x not in self.learner], world.batches, self.outer, self.inner, Sleep(day=1000, heard=0)); self.learner = g; self.rec.kept += taken; self.rec.dropped += dropped; self.taken += taken
    def close(self, day):
        self.out['days'].append({'day': day, 'learner': list(self.learner), 'kept': len(self.rec.kept), 'dropped': len(self.rec.dropped), 'wakes': self.wakes, 'taken': self.taken}); self.out['kept'], self.out['dropped'] = self.rec.kept, self.rec.dropped; put(f'{OUT}/life_self_{self.seed}.json', self.out)
cfg = Life(days=DAYS); L = [One(s) for s in mine]
for day in range(1, DAYS + 1):
    for l in L: l.day(day, cfg)
    if day % MEET == 0:
        for l in L: put(f'{OUT}/at_{l.seed}_{day}.json', list(l.learner))
        while not all(os.path.exists(f'{OUT}/at_{s}_{day}.json') for s in everyone): time.sleep(.5)
        all_ = {s: json.load(open(f'{OUT}/at_{s}_{day}.json')) for s in everyone}
        for l in L: l.meet(day, list(dict.fromkeys(x for s in everyone if s != l.seed for x in all_[s])))
    for l in L:
        l.close(day); print(l.seed, day, 'taken', len(l.taken), 'slots', len(E.split(l.learner)[0]), 'awake %.2f' % np.mean([100 * np.log(a / b) for _, a, b, _, _ in l.wakes]), flush=True)
