"""Does the council see what trying finds? On 18 streams a full learner written by hand and 120 newcomers
(80 lines of another life's record, 40 random programs): one council of eight moves against trying every
newcomer in full and putting the best one in every place."""
import sys, json, time
sys.path.insert(0, '/home/claude/rsi9')
import numpy as np
from scipy.stats import spearmanr
from rsi9 import engine as E, world as W, life as LF
from rsi9.experiments.exams import BY_HAND
d = json.load(open('/home/claude/work/hosted/lives/life_hand_201.json')); kept = [x for x in dict.fromkeys(d['kept']) if not x.startswith('!')]
rng = np.random.default_rng(0); L = [kept[i] for i in rng.permutation(len(kept))[:80]] + [LF.random_line(rng, False) for _ in range(40)]
R = []
for k in W.kinds('gate') + W.kinds('train')[::3]:
    x = W.stream(k, 3)[:8192]; S, T = E.Streams([x]), E.Streams([x[:4096]]); base = float(S.set(BY_HAND)[0]); own = E.split(BY_HAND)[0]
    c = [T.slot(p) for p in L]; mine = [S.opinions(p, 4096) for p in own]; free = [0.] * 15
    t = time.process_time(); moves, alone = S.council(mine + c, free + [0.] * len(L), 15, 4096, [2.], 8); tc = time.process_time() - t
    t = time.process_time(); true = np.array([base - float(S.added(p)[0]) for p in L]); places = S.places(L[int(np.argmax(true))]); tt = time.process_time() - t
    b = np.array([float(v[0]) for _, v in places]); one = base - b.min()
    who, _ = S.council(mine + [c[int(np.argmax(true))]], free + [-1e9], 15, 4096, [2.], 1); lost = b[who[0][1]] - b.min()
    got = [base - float(S.trial(LF.moved(BY_HAND, L, moves[:m])[0])['base'][0]) for m in range(1, len(moves) + 1)]
    R.append((spearmanr(alone, true)[0], lost, b.max() - b.min(), one, got[-1], 1e3 * tc, 1e3 * tt))
    print(f"{k:28s} rank correlation {R[-1][0]:+.2f} | who leaves: its choice costs {lost:5.1f} bits more than the best, the worst {b.max() - b.min():6.0f} | saved: best single exchange found by trying {one:7.1f}, the council's team {got[-1]:7.1f} | {1e3 * tc:.1f} ms against {1e3 * tt:.0f} ms", flush=True)
print('mean', dict(zip(('rank correlation', 'lost by its choice of who leaves', 'lost by the worst choice', 'best single exchange', "the council's team", 'ms council', 'ms trying'), np.array(R).mean(0).round(2).tolist())))
