import sys, json, numpy as np
sys.path.insert(0, 'REPO')
from rsi10 import engine as E, exam, world
P = [(k, world.joined(k, range(4))) for k in world.kinds('gate')]
res = {}
for seed in (301, 303, 304):
    for arm in ('self', 'fixed', 'frozen', 'hand'):
        D = json.load(open(f'lives/life_{arm}_{seed}.json'))['days']
        for day in (4, 8, 32):
            g = D[day]['learner']
            res[(seed, arm, day)] = np.array([exam.second_half(g, x, 3 * len(x) // 4) for _, x in P])
for day in (4, 8, 32):
    for a, b in (('self', 'fixed'), ('self', 'frozen'), ('self', 'hand'), ('frozen', 'fixed')):
        g = np.array([100 * np.log(res[(s, b, day)] / res[(s, a, day)]) for s in (301, 303, 304)])
        print(f"day {day:2d}, no rewriting: {a:6s} against {b:6s} {g.mean():+.2f}%  kinds {(g.mean(0) > 0).sum()}/12  lives {g.mean(1).round(2).tolist()}")
for arm in ('self', 'fixed'):
    print(arm, 'bits a byte by day 4, 8, 32:', [round(float(np.exp(np.mean([np.log(res[(s, arm, d)]).mean() for s in (301, 303, 304)]))), 4) for d in (4, 8, 32)])
