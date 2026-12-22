import sys, json
sys.path.insert(0, '/home/claude/rsi9')
import numpy as np
from rsi9 import engine as E, life as LF, world as W, exam as X
def life(f): return json.load(open(f))
def at(l, day):
    h = l['hist'][min(day, len(l['hist']) - 1)]; return tuple(h['learner']), LF.Record(l['kept'][:h['kept']], l['dropped'][:h['dropped']])
def streams(pools=('gate', 'train')): return [(k, W.stream(k, 3)) for p in pools for k in W.kinds(p)]
def system(l, day, arm, x, seed, cfg):
    core, rec = at(l, day); author = {'self': core, 'frozen': E.BLANK}.get(arm)
    return X.rewrite_test(LF.Improver('self' if author else arm, author), rec, core, x, seed, cfg)
HAND15 = ('', '0b', '0b1b', '0b1b2b', '0b1b2b3b', '0b1b2b3b4b5b', '0b1b2b3b4b5bl', 's7*0b+00b88*<?', '1b', '2b', '3b', '0b1bl', '0b1b2bl0b', 'p2%1b', 'p4%3b', '!')
if __name__ == '__main__':
    part = int(sys.argv[1]); cfg = LF.Wake(tries=300, n=30)
    L1 = {a: life(f'life_{a}_1.json') for a in ('self', 'frozen')}
    out = {}
    for i, (k, x) in enumerate(streams()):
        if i % 2 != part: continue
        row = {}
        for a in L1:
            for d in (0, 1, 3, 10, 25):
                r = system(L1[a], d, a, x, i, cfg); row[f'{a}{d}'] = (r['before'], r['after'], r['cpu'])
        out[k] = row; print(k, '  '.join(f"{n} {v[0]:.3f}>{v[1]:.3f}" for n, v in row.items()), flush=True)
    json.dump(out, open(f'exam_dev_{part}.json', 'w'))
