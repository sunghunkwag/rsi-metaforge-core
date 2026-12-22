"""Pilot: the learner rewrites itself for one stream it has never seen, on the first half; the second half is the test."""
from loop3 import *
import sys
from swap2 import draw_cands
class One:
    """one or a few streams given as arrays"""
    def __init__(self, arrs):
        self.B = B = Batch.__new__(Batch)
        B.data = np.ascontiguousarray(np.concatenate(arrs)); B.n = len(arrs); B.inst = [0]; B.len = np.array([len(a) for a in arrs], dtype=np.int32); B.scr = SCR; B.mx = MX
        self.c, self.s = {}, {}
    def col(self, p):
        if p not in self.c: self.c[p] = self.B.slot(p)
        return self.c[p]
    def sel(self, p):
        if p not in self.s: self.s[p] = self.B.sel(p)
        return self.s[p]
    def set(self, G):
        self.G = G; self.X = self.B.mat([self.col(p) for p in G[0]]); self.mask = (1 << len(G[0])) - 1; self.R = [self.sel(p) for p in G[1]]; self.base = self.score(); return self.base
    def score(self, extra=None, at=15, R=None):
        n = bin(self.mask | (1 << at if extra is not None else 0)).count('1')
        return float((self.B.mix(self.X, self.mask, self.R if R is None else R, W0(n), LR, extra=extra, at=at) * self.B.len).sum())      # bits
SCR, MX = L.ulm_scratch_new(), L.ulm_mixers_new(8)
def second_half(G, x, h):
    """bits of x[h:] after reading x[:h], for the learner G"""
    a, b = One([x]).set(G), One([x[:h]]).set(G); return a - b
def adapt(G, W, good, bad, x, budget, n, seed, mode, S):
    E = One([x]); E.set(G); used = 0; trace = [(0, E.base)]; tried_all = set(); k = 0
    while used < budget:
        c = [q for q in draw_cands(W, good, bad, G, seed * 1000 + k, n, mode=mode, S=S) if q not in tried_all]; tried_all |= set(c); k += 1
        if not c: break
        v = np.array([E.base - (E.score(R=E.R + [E.B.sel(q[1:])]) if q.startswith('!') else E.score(extra=E.B.slot(q))) for q in c]); used += len(c)
        for i in np.argsort(-v)[:2]:
            q = c[i]
            if q.startswith('!'):
                if len(G[1]) < MAXR: s, at = E.base - E.score(R=E.R + [E.sel(q[1:])]), None
                else: r = [E.base - E.score(R=E.R[:j] + [E.sel(q[1:])] + E.R[j+1:]) for j in range(MAXR)]; at = int(np.argmax(r)); s = r[at]
            elif len(G[0]) < MAXS: s, at = E.base - E.score(extra=E.col(q)), None
            else: r = [E.base - E.score(extra=E.col(q), at=j) for j in range(MAXS)]; at = int(np.argmax(r)); s = r[at]
            if s > 16: G = add(G, q, at); E.set(G)                      # it must save more bits than naming one of the tries costs
        trace.append((used, E.base))
    return G, trace
if __name__ == '__main__':
    part = int(sys.argv[1]); S0 = Sample(0); budget, n = 300, 30
    rec = json.load(open('l2_rec_1.json'))['hist']; src = json.load(open('l2_gp_1.json'))['hist']; good, bad = [], []
    for g in range(10):
        o = np.argsort(-np.array(src[g]['gains'])); c = src[g]['cands']; good += [norm(S0, c[i]) for i in o[:20]][::-1]; bad += [c[i] for i in o[20:]]
    imps = [('L0', ([''], ['']), 'writer')] + [(f'rec{g}', ([S0.shorten(p) for p in rec[g]['slots']], ['']), 'writer') for g in (1, 5, 17)] + [('gp', None, 'gp'), ('uniform', None, 'uniform')]
    kinds = KIN['gate']; G0 = HAND
    Ws = {name: (Writer(M, good, bad[-1500:]) if mode == 'writer' else None) for name, M, mode in imps}
    out = []
    for ki, k in enumerate(kinds):
        if ki % 2 != part: continue
        for inst in (0, 2):
            x = np.ascontiguousarray(Z[k][inst]); h = 8192; b0 = second_half(G0, x, h); row = []
            for name, M, mode in imps:
                t = time.process_time(); G, tr = adapt(G0, Ws[name], good, bad, x[:h], budget, n, inst + 1, mode, S0); b1 = second_half(G, x, h); row.append(np.log(b0 / b1)); dt = time.process_time() - t
            out.append((k, inst, [float(v) for v in row])); print(f"{k:26s} {inst} base {b0/(len(x)-h):.3f}  " + '  '.join(f"{im[0]} {v*100:+.2f}%" for im, v in zip(imps, row)), f" {dt:.1f}s", flush=True)
    json.dump(out, open(f'life1_{part}.json', 'w'))
    print('mean', '  '.join(f"{im[0]} {np.mean([o[2][i] for o in out])*100:+.2f}%" for i, im in enumerate(imps)))
