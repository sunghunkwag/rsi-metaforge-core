"""a stuck learner raises children: new learners grown from birth in a few sleeps by the grown author with its own record; then their lines sit in its council"""
import sys, json, time
sys.path.insert(0, '/home/claude/rsi9')
import numpy as np
from rsi9 import engine as E, world
from rsi9.life import state, Improver, sleep, Sleep
from rsi9.experiments.exams import panel
seed = int(sys.argv[1]); others = [s for s in (201, 202, 203, 204) if s != seed]
P = panel('dev'); W = E.Streams([x for _, _, x in P]); D = {s: json.load(open(f'/home/claude/work/hosted4/lives/life_self_{s}.json')) for s in (201, 202, 203, 204)}
me, rec = state(D[seed], 128); imp = Improver('self', me); imp.study(rec); b0 = np.log(W.set(me) / W.len); W.forget(); rows = []
def g(l): v = 100 * (b0 - np.log(W.set(tuple(l)) / W.len)).mean(); W.forget(); return round(float(v), 2)
def nights(start, lines, n, key, cfg):
    l = start
    for q in range(n):
        o, i = (np.random.default_rng([seed, key, q, z]) for z in (1, 2)); l = sleep(imp, rec, l, [x for x in lines if x not in l], world.batches, o, i, cfg)[0]
    return l
c = time.process_time(); alone = nights(me, [], 4, 1, Sleep()); print(seed, 'four more nights alone', g(alone), 'cpu %.0f' % (time.process_time() - c), flush=True)
c = time.process_time(); kids = [nights(E.BLANK, [], 8, 100 + k, Sleep()) for k in range(6)]; ck = time.process_time() - c; print(seed, 'children on their own', [g(k) for k in kids], 'cpu %.0f' % ck, flush=True)
for n in (2, 4, 6):
    lines = list(dict.fromkeys(x for k in kids[:n] for x in k)); print(seed, n, 'children in the council', g(nights(me, lines, 2, 2, Sleep(day=1000, heard=0))), flush=True)
lines = list(dict.fromkeys(x for s in others for x in state(D[s], 128)[0])); m = nights(me, lines, 2, 2, Sleep(day=1000, heard=0)); print(seed, 'three other lives in the council', g(m), flush=True)
print(seed, 'three other lives, then six children', g(nights(m, list(dict.fromkeys(x for k in kids for x in k)), 2, 3, Sleep(day=1000, heard=0))), flush=True)
