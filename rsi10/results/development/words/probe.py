"""Development probe: do words the system makes help its author? Repaired RSI-9 lives 17-20, day 128, development streams.
   python probe.py PART PARTS OUT"""
import sys, json, time
sys.path.insert(0, 'REPO')
import numpy as np
from rsi10 import engine as E, exam as X
from rsi10.language import Language, invent
from rsi10.life import state, Improver, Wake, text
from rsi10.experiments.exams import BY_HAND, panel
part, parts, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
D = 'lives/life_%s_%d.json'          # the lives of RSI-9's repaired test (rsi9/PLAN_2.md), seeds 17 to 20
res = {'words': {}, 'foresight': {}, 'rows': []}
for seed in (17, 18, 19, 20):
    L = json.load(open(D % ('self', seed))); last, rec = state(L, 128)
    lang, t = Language(), time.time()
    lines = rec.kept[-3000:]
    for r in range(12):
        new, log = invent(last, lang, lines)
        if new is lang: break
        lang = new
    res['words'][seed] = {'defs': list(lang.defs), 'full': lang.full, 'seconds': round(time.time() - t)}
    other = json.load(open(D % ('hand', 17 + (seed - 16) % 4)))['kept']
    held = other[-300:]
    for name, lg in (('plain', Language()), ('words', lang)):
        A = E.Learner(last, 1 << 20); A.read(lg.text(other[:-300][-3000:])); res['foresight'].setdefault(name, []).append(A.read(lg.text(held)) / 300)
    print(seed, len(lang), 'words in', res['words'][seed]['seconds'], 's:', lang.full, ' foresight', [round(v[-1], 2) for v in res['foresight'].values()], flush=True)
    for k_, (k, i, x) in enumerate(panel('dev')):
        if k_ % parts != part: continue
        for name, lg in (('plain', Language()), ('words', lang)):
            q = X.acquire(Improver('self', last, lang=lg), rec, BY_HAND, x, 1000 * seed + k_, Wake(frame=E.CLOSED))
            res['rows'].append((seed, k, name, q['after'], q['cpu'], q['work'], float(np.mean([len(z) for z in q['kept']] or [0]))))
        json.dump(res, open(out, 'w'))
