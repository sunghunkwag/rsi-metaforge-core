"""the council in C against the same arithmetic in numpy, and its cost"""
import sys, json, time
sys.path.insert(0, '/home/claude/rsi9')
import numpy as np
from rsi9 import engine as E, world as W, life as LF
from rsi9.experiments.exams import BY_HAND
rng = np.random.default_rng(0); L = [LF.random_line(rng, False) for _ in range(120)]; own = E.split(BY_HAND)[0]
xs = [W.stream('gate/chess_games', 3)[:8192], W.stream('train/ecg_mit_bih', 3)[:5000]]; use = 4096
S = E.Streams(xs); S.set(BY_HAND); T = E.Streams([x[:use] for x in xs]); cols = [T.slot(p) for p in own + L]
wt = [2.0, .5]; price = [2. * len(p) for p in own] + [16 + 2. * len(p) for p in L]
mv, alone = S.council(cols, price, len(own), use, wt, 6, brief=200)
# numpy
n0, n = len(own), len(cols); lam, w0 = 100., E.start_weight(15); off = np.concatenate([[0], np.cumsum(S.len)]) * 8; C = np.array(cols, dtype=np.float64) / 256
A, h = np.zeros((2, 8, n, n)), np.zeros((2, 8, n))
for k in range(2):
    e, r, y = (v[off[k]:off[k] + 8 * use].astype(np.float64) for v in (S.error, S.room, S.said)); X = C[:, 8 * use * k:8 * use * (k + 1)]
    for b in range(8): x = X[:, b::8]; A[k, b] = (x * r[b::8]) @ x.T + lam * np.eye(n); h[k, b] = x @ (e + r * y)[b::8] + lam * w0
def val(T): return 1.4426950408889634 * sum(wt[k] * (0.5 * h[k, b][T] @ np.linalg.solve(A[k, b][np.ix_(T, T)], h[k, b][T]) - .5 * lam * w0 ** 2 * len(T)) for k in range(2) for b in range(8))
b0 = val(list(range(n0))); print('alone', np.abs(np.array([val(list(range(n0)) + [i]) - b0 for i in range(n0, n0 + 20)]) - alone[:20]).max())
team, tot, pr = list(range(n0)), 0, np.array(price)
for q in range(len(mv)):
    cand = [i for i in range(n) if i not in team and i >= n0 and i not in [m[0] for m in mv[:q]]]; v = val(team); g = [val(team + [i]) - v - pr[i] for i in cand]; i = cand[int(np.argmax(g))]; team2 = team + [i]; add = max(g); lose = -1; miss = 0
    if len(team2) > 15:
        v = val(team2); l = [v - val([a for a in team2 if a != j]) - pr[j] for j in team2[:-1]]; lose = team2[int(np.argmin(l))]; miss = min(l); team2 = [a for a in team2 if a != lose]
    team = team2; tot += add - miss; print('numpy', i, lose, round(tot, 3), '  C', mv[q][0], mv[q][1], round(mv[q][2], 3))
x = xs[0]; S = E.Streams([x]); S.set(BY_HAND); T = E.Streams([x[:use]])
for m in (60, 120, 240):
    c = [T.slot(p) for p in own + (L * 2)[:m]]; pp = [0.] * len(c)
    for brief in (20, 40, 80):
        t = []
        for _ in range(9): a = time.process_time(); S.council(c, pp, len(own), use, [2.], 6, brief); t.append(time.process_time() - a)
        w = E.METER.ns; S.council(c, pp, len(own), use, [2.], 6, brief); print('newcomers', m, 'brief', brief, round(1e3 * np.median(t), 2), 'ms, meter', round((E.METER.ns - w) / 1e6, 2))
