"""learners of lives that met against those of lives that did not (same seeds, same streams until the first meeting), on the development panel, not rewritten"""
import sys, json, numpy as np
sys.path.insert(0, '/home/claude/rsi9')
from rsi9 import engine as E
from rsi9.experiments.exams import panel
P = panel('dev'); S = E.Streams([x for _, _, x in P]); tr = np.array([k.startswith('train') for k, _, _ in P]); seeds = (201, 202, 203, 204); tag = sys.argv[1]
def bits(g): b = np.log(S.set(tuple(g)) / S.len); S.forget(); return b
A = {s: json.load(open(f'/home/claude/work/hosted4/lives/life_self_{s}.json'))['days'] for s in seeds}; B = {s: json.load(open(f'/home/claude/work/{tag}/life_self_{s}.json'))['days'] for s in seeds}
n = min(len(d) for d in B.values()) - 1; cache = {}
def at(d, s, day, L): k = (L, tuple(d[s][day]['learner'])); cache.setdefault(k, None); cache[k] = bits(d[s][day]['learner']) if cache[k] is None else cache[k]; return cache[k]
for day in [d for d in (4, 7, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128) if d <= n]:
    d = 100 * np.array([at(A, s, day, 'A') - at(B, s, day, 'B') for s in seeds]); print(f'day {day:3d}  bits a byte: apart {np.exp(np.mean([at(A, s, day, "A").mean() for s in seeds])):.4f}  meeting {np.exp(np.mean([at(B, s, day, "B").mean() for s in seeds])):.4f}   lead of those that meet: gate kinds {d[:, ~tr].mean():+.2f}  train kinds {d[:, tr].mean():+.2f}   life by life', d.mean(1).round(2).tolist(), flush=True)
