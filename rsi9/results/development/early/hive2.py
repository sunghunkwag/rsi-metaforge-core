"""With four times the computing: one copy that uses all of it, or four copies that rewrite themselves
separately and then predict together, passing each other their opinion on every bit and never a line?"""
import json, sys
sys.path.insert(0, '/home/claude/rsi9')
import numpy as np
from rsi9 import engine as E, exam as X, world as W
from rsi9.experiments.exams import BY_HAND
from rsi9.life import Improver, Wake, state, wake
part = int(sys.argv[1])
A = Improver('self', state(json.load(open('/home/claude/work/reh/lives/life_self_101.json')), 26)[0]); N = state(json.load(open('/home/claude/work/p2_hand_101.json')), 12)[1]; A.study(N)
H = 8192
def opinions(g, x):
    S = E.Streams([x]); S.set(g); b = np.unpackbits(x).astype(np.float64); q = np.clip(b - S.error, 1e-5, 1 - 1e-5); return np.log(q / (1 - q))
def together(ys, x, sel=('',)):
    S = E.Streams([x]); K = len(ys); S.slots = ['?'] * K; S.sels = list(sel); S.R = [S.selector(s) for s in sel]
    S.X = np.zeros((x.size * 8, 16), dtype=np.int16)
    for i, y in enumerate(ys): S.X[:, i] = np.clip(np.round(y * 256), -2047, 2047)
    S.error, S.room = np.empty(x.size * 8, np.float32), np.empty(x.size * 8, np.float32)
    old = E.start_weight; E.start_weight = lambda n: 1.0 / K
    S._mix(listen=True); E.start_weight = old
    b = np.unpackbits(x).astype(np.float64); q = np.clip(b - S.error, 1e-5, 1 - 1e-5); c = -np.log2(np.where(b > 0, q, 1 - q)); return float(c[8 * H:].sum() / (len(x) - H))
out = {}
for n, (k, i, x) in enumerate((k, i, W.stream(k, i)) for i in (3, 1) for p in ('gate', 'train') for k in W.kinds(p)):
    if n % 2 != part: continue
    copy = lambda work, tag: wake(A, N, BY_HAND, x[:H], np.random.default_rng([7, n, tag]), Wake(work=work))[0]
    b0 = X.second_half(BY_HAND, x, H); four = [copy(.8e9, q) for q in range(4)]; big = copy(3.2e9, 9); ys = [opinions(g, x) for g in four]
    r = {'one': X.second_half(four[0], x, H), 'one, 4x computing': X.second_half(big, x, H), 'four together': together(ys, x), 'four together, 2 selectors': together(ys, x, ('', '0b')),
         'two together': together(ys[:2], x), 'four, best': min(X.second_half(g, x, H) for g in four)}
    out[f'{k}/{i}'] = {c: (b0, v) for c, v in r.items()}
    json.dump(out, open(f'/home/claude/work/hive2_{part}.json', 'w'))
