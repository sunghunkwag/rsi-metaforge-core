"""several copies of the learner rewrite themselves for the same stream, each with a share of the computing, and then predict together:
all they pass to each other is their opinion on every bit (one number a bit), never a line"""
import sys, json
sys.path.insert(0, '/home/claude/rsi9')
import numpy as np, ctypes
from rsi9 import engine as E, life as LF, world as W, exam as X
part = int(sys.argv[1]); l = json.load(open('life_self_1.json')); core = tuple(l['hist'][12]['learner'])
HAND15 = ('', '0b', '0b1b', '0b1b2b', '0b1b2b3b', '0b1b2b3b4b5b', '0b1b2b3b4b5bl', 's7*0b+00b88*<?', '1b', '2b', '3b', '0b1bl', '0b1b2bl0b', 'p2%1b', 'p4%3b', '!')
hr = json.load(open('life_hand_1.json')); nrec = LF.Record(hr['kept'], hr['dropped'])
A = LF.Improver('self', core); A.study(nrec)
def opinions(g, x):
    S = E.Streams([x]); S.set(g); b = np.unpackbits(x).astype(np.float64); q = np.clip(b - S.error, 1e-5, 1 - 1e-5); return np.log(q / (1 - q)), b
def cost(y, b, h):
    q = 1 / (1 + np.exp(-y)); c = -np.log2(np.where(b > 0, q, 1 - q)); return c[8 * h:].sum() / (len(b) / 8 - h)
def together(ys, x, h, sel=('',)):
    S = E.Streams([x]); K = len(ys); S.slots = ['?'] * K; S.sels = list(sel); S.R = [S.selector(s) for s in sel]
    S.X = np.zeros((x.size * 8, 16), dtype=np.int16)
    for i, y in enumerate(ys): S.X[:, i] = np.clip(np.round(y * 256), -2047, 2047)
    S.error, S.room = np.empty(x.size * 8, np.float32), np.empty(x.size * 8, np.float32)
    old = E.start_weight; E.start_weight = lambda n: 1.0 / K
    S._mix(listen=True); E.start_weight = old
    b = np.unpackbits(x).astype(np.float64); q = np.clip(b - S.error, 1e-5, 1 - 1e-5); return cost(np.log(q / (1 - q)), b, h)
xs = [(k, i, W.stream(k, i)) for i in (3, 1) for p in ('gate', 'train') for k in W.kinds(p)]
out = {}
for i, (k, j, x) in enumerate(xs):
    if i % 2 != part: continue
    h = 8192; b0 = X.second_half(HAND15, x, h); row = {}
    def copies(K, work, tag): return [LF.wake(A, nrec, HAND15, x[:h], np.random.default_rng([7, i, tag, q]), LF.Wake(price=2., work=work))[0] for q in range(K)]
    one = copies(1, .8e9, 0); row['one'] = X.second_half(one[0], x, h)
    for K in (2, 4):
        ys = [opinions(g, x) for g in copies(K, .8e9 / K, K)]; b = ys[0][1]; ys = [y for y, _ in ys]
        row[f'{K} best'] = min(cost(y, b, h) for y in ys); row[f'{K} mean'] = cost(np.mean(ys, 0), b, h); row[f'{K} together'] = together(ys, x, h); row[f'{K} tog 2sel'] = together(ys, x, h, ('', '0b88*<1b88*<'))
    ys = [opinions(g, x)[0] for g in one + copies(3, .8e9, 99)]; row['4 full'] = together(ys, x, h)
    out[f'{k}/{j}'] = {c: (b0, v, 0, 0, 0) for c, v in row.items()}
json.dump(out, open(f'hive1_{part}.json', 'w'))
