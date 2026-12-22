"""a meeting of lives: the lines of many separately grown learners sit in one council with the learner of one of them"""
import sys, json, time, glob
sys.path.insert(0, '/home/claude/rsi9')
import numpy as np
from rsi9 import engine as E, world
from rsi9.life import state, Improver, Record, sleep, Sleep
from rsi9.experiments.exams import panel
part = int(sys.argv[1]); P = panel('dev'); whole = E.Streams([x for _, _, x in P]); tr = np.array([k.startswith('train') for k, _, _ in P])
L = {p.split('/')[-1][5:-5] + ('w' if 'hosted4' in p else ''): json.load(open(p)) for p in sorted(glob.glob('/home/claude/work/hosted3/lives/life_*.json') + glob.glob('/home/claude/work/hosted4/lives/life_*.json'))}
last = {k: d['days'][-1]['learner'] for k, d in L.items()}; me = 'self_204w'; start = tuple(last[me]); rec = state(L[me], 128)[1]
others = [x for k, g in last.items() if k != me for x in g]; others = [x for x in dict.fromkeys(others) if x not in start]
print(len(others), 'lines of', len(last) - 1, 'other learners', flush=True)
imp = Improver('self', start); imp.study(rec); b0 = whole.set(start) / whole.len; rows = []
for n, (name, day, cfg) in enumerate((('meeting', others, Sleep(day=1000, heard=0, brief=80, moves=16)), ('alone', [], Sleep(heard=60)), ('meeting, small steps', others, Sleep(day=1000, heard=0)), ('alone, much more written', [], Sleep(heard=len(others), brief=80, moves=16)))):
    if n % 2 != part: continue
    g = start
    for step in range(5):
        c = time.process_time(); o, i = (np.random.default_rng([3, q, step]) for q in (12, 13))
        g, taken, _, log = sleep(imp, rec, g, day, world.batches, o, i, cfg); b = whole.set(g) / whole.len; whole.forget(); l = 100 * np.log(b0 / b)
        rows.append((name, step + 1, float(l[~tr].mean()), float(l[tr].mean()), len(taken))); print(name, step + 1, 'gate kinds %+.2f train kinds %+.2f' % rows[-1][2:4], 'taken', len(taken), 'cpu %.0f' % (time.process_time() - c), flush=True)
    json.dump(rows, open(f'/home/claude/work/meeting_{part}.json', 'w'))
