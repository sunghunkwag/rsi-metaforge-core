"""the learner rewrites a copy of itself for its own record, with the very mechanism it uses on any stream: a better author?"""
import sys, json
sys.path.insert(0, '/home/claude/rsi9')
import numpy as np
from rsi9 import engine as E, life as LF, world as W, exam as X
part = int(sys.argv[1]); l = json.load(open('life_self_1.json')); h = l['hist'][40]; core = tuple(h['learner']); rec = LF.Record(l['kept'], l['dropped'])
HAND15 = ('', '0b', '0b1b', '0b1b2b', '0b1b2b3b', '0b1b2b3b4b5b', '0b1b2b3b4b5bl', 's7*0b+00b88*<?', '1b', '2b', '3b', '0b1bl', '0b1b2bl0b', 'p2%1b', 'p4%3b', '!')
txt = np.frombuffer(("\n".join(rec.kept) + "\n").encode(), dtype=np.uint8); cut = int(len(txt) * .7); print('record', len(rec.kept), 'lines', len(txt), 'bytes')
def bits_rest(g):
    L = E.Learner(g); L.read(txt[:cut].tobytes()); return L.read(txt[cut:].tobytes()) / (txt[cut:] == 10).sum()
authors = {'core': core}
a = core
for step, wk in enumerate((2e9, 2e9)):
    a, kept, _, c = LF.wake(LF.Improver('self', a), rec, a, txt[:cut][-8192:], np.random.default_rng([4, step]), LF.Wake(work=wk)); authors[f'own{step+1}'] = a
    if part == 0: print(step, 'record bits a line on the unseen rest: core %.3f, rewritten %.3f' % (bits_rest(core), bits_rest(a)), kept, flush=True)
if part == 0: print('blank %.3f  hand15 %.3f' % (bits_rest(E.BLANK), bits_rest(HAND15)))
xs = [(k, i, W.stream(k, i)) for i in (3, 1) for p in ('gate', 'train') for k in W.kinds(p)]
confs = {'hand': LF.Improver('hand'), **{n: LF.Improver('self', g) for n, g in authors.items()}}
for c in confs.values():
    if c.mode == 'self': c.study(rec)
out = {}
for i, (k, j, x) in enumerate(xs):
    if i % 2 != part: continue
    row = {}
    for c, imp in confs.items():
        r = X.acquire(imp, rec, HAND15, x, i); row[c] = (r['before'], r['after'], r['tries'], r['cpu'], r['work'])
    out[f'{k}/{j}'] = row
json.dump(out, open(f'tune4_{part}.json', 'w'))
