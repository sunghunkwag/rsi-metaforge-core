import json, sys; sys.path.insert(0, 'frame')
import numpy as np
from framelib import *
a = json.load(open('adapted_1_1_4_16.json')); b = json.load(open('adapted_2_1.json'))
A = {(r['kind'], r['share']): r for r in a}; B = {r['kind']: r for r in b}
kinds = [k for k in B if (k, 1) in A]; print(len(kinds), 'streams with both lives')
one, two, un, un2, un3 = [], [], [], [], []
for k in kinds:
    x = world.stream(k, B[k]['instance']); p, q = A[k, 1]['learner'], B[k]['learner']
    u = list(dict.fromkeys([z for z in p if not z.startswith('!')] + [z for z in q if not z.startswith('!')])); s = list(dict.fromkeys([z for z in p if z.startswith('!')] + [z for z in q if z.startswith('!')]))
    one.append(ev(p, x)); two.append(ev(q, x)); un.append(ev(u + s, x)); un2.append(ev(u + s, x, lr=.007)); un3.append(ev(u + s, x, lr=.005))
one, two, un, un2, un3 = map(np.log, map(np.array, (one, two, un, un2, un3)))
for n, v in (('both together', un), ('both together, rate .007', un2), ('rate .005', un3)):
    g = 100 * ((one + two) / 2 - v); h = 100 * (np.minimum(one, two) - v); print(f"{n:28s} against either {g.mean():+.2f} +- {g.std(ddof=1) / len(g) ** .5:.2f}   against the better of the two {h.mean():+.2f}")
done = sorted({r['kind'] for r in a if (r['kind'], 16) in A})
for m in (4, 16):
    g = np.array([100 * np.log(A[k, 1]['after'] / A[k, m]['after']) for k in done]); print(f"{m} shares of computing against one: {g.mean():+.2f} +- {g.std(ddof=1) / max(1, len(g)) ** .5:.2f}  ({len(g)} streams)")
print('--- everything at once, against the learner of life 1 after one share')
b0, c16, both, allin, small = [], [], [], [], []
for k in kinds:
    if (k, 16) not in A: continue
    x = world.stream(k, B[k]['instance']); p, z, q = A[k, 1]['learner'], A[k, 16]['learner'], B[k]['learner']
    u = list(dict.fromkeys([l for l in z if not l.startswith('!')] + [l for l in q if not l.startswith('!')])); s = list(dict.fromkeys([l for l in z if l.startswith('!')] + [l for l in q if l.startswith('!')]))
    b0.append(ev(p, x)); c16.append(ev(z, x)); both.append(ev(u + s, x, lr=.005)); allin.append(ev(u + s, x, lr=.005, layer2=2, apm=1, trustlimit=1000)); small.append(ev(p, x, layer2=2, apm=1, trustlimit=1000))
b0, c16, both, allin, small = (np.log(np.array(v)) for v in (b0, c16, both, allin, small))
for n, v in (('sixteen shares of computing', c16), ('mixing as others do it (second layer, two last corrections, slower trust)', small), ('sixteen shares and twice the size', both), ('all three', allin)):
    g = 100 * (b0 - v); print(f"{n:75s} {g.mean():+.2f} +- {g.std(ddof=1) / len(g) ** .5:.2f}  better on {(g > 0).sum()}/{len(g)}")
print('bits a byte, geometric mean:', *(f"{np.exp(v.mean()):.4f}" for v in (b0, c16, both, allin)))
