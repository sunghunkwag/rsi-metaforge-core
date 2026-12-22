"""the author first rewrites a copy of itself for its own record, by the same waking (council): is the copy a better author?"""
import sys, json, time
sys.path.insert(0, '/home/claude/rsi9')
import numpy as np
from rsi9 import engine as E, exam as X
from rsi9.life import state, Improver, Record, Wake, wake, text
from rsi9.experiments.exams import BY_HAND, panel
part = int(sys.argv[1]); D = '/home/claude/work/hosted3/lives/life_%s_%d.json'
A = {}
def bits(g, a, b): l = E.Learner(g, capacity=1 << 20); l.read(text(a)); return l.read(text(b)) / len(b)
for s, o in ((201, 202), (202, 201)):
    g = state(json.load(open(D % ('self', s))), 128)[0]; n = state(json.load(open(D % ('hand', o))), 128)[1]; n = Record(n.kept[-3000:], n.dropped[-3000:]); held = json.load(open(D % ('hand', 204)))['kept'][-400:]
    imp = Improver('self', g); imp.study(n); r = {'self': imp}
    for name, size, work in (('rewritten 8K', 8192, .8e9), ('rewritten 16K', 16384, 1.6e9)):
        t = np.frombuffer(text(n.kept)[-size:], dtype=np.uint8); c = time.process_time()
        g2 = wake(imp, n, g, t, np.random.default_rng(1), Wake(work=work))[0]; r[name] = Improver('self', g2); r[name].study(n)
        print(s, name, 'bits a line of a third life', round(bits(g, n.kept, held), 2), '->', round(bits(g2, n.kept, held), 2), 'cpu', round(time.process_time() - c, 1), flush=True)
    A[s] = (r, n)
out = {}
for k_, (k, i, x) in enumerate(panel('dev')):
    if k_ % 2 != part: continue
    for s, (r, n) in A.items():
        row = {}
        for c, im in r.items(): q = X.acquire(im, n, BY_HAND, x, k_, Wake()); row[c] = (q['before'], q['after'], q['tries'], q['cpu'], q['work'])
        out[f'{k}/{i}/{s}'] = row
    json.dump(out, open(f'/home/claude/work/ownrec_{part}.json', 'w'))
