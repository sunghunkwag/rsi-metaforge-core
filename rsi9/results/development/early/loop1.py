from proto import *
import json, argparse
MAXS = 15
def soup(rng, n, most=24, p_end=0.18):
    out = []
    for _ in range(n):
        k = min(most, 1 + rng.geometric(p_end) - 1)
        out.append(''.join(TOK[i] for i in rng.integers(0, len(TOK), max(1, k))))
    return out
def gp(rng, pool, n, most=24):
    out = []
    for _ in range(n):
        u = rng.random()
        a = pool[rng.integers(len(pool))] if pool else ''
        if u < 0.1 or not pool: out.append(soup(rng, 1)[0]); continue
        if u < 0.4 and len(pool) > 1:                       # crossover
            b = pool[rng.integers(len(pool))]; i = rng.integers(len(a) + 1); j = rng.integers(len(b) + 1); c = a[:i] + b[j:]
        else: c = a
        for _ in range(1 + rng.poisson(0.5)):
            i = rng.integers(len(c) + 1); w = rng.random(); t = TOK[rng.integers(len(TOK))]
            c = c[:i] + t + c[i:] if w < 0.4 else (c[:i] + t + c[i+1:] if w < 0.7 else c[:i] + c[i+1:])
        out.append(c[:most])
    return out
class Eval:
    def __init__(self, names, inst, start, length=8192):
        self.B = Batch(names, inst, start, length)
        self.R = [self.B.sel('')]; self.cache = {}
    def col(self, p):
        if p not in self.cache: self.cache[p] = self.B.slot(p)
        return self.cache[p]
    def set(self, slots):
        self.slots = list(slots); self.X = self.B.mat([self.col(p) for p in slots])
        self.base = self.score()
        return self.base
    def score(self, extra=None, drop=None):
        n = len(self.slots) - (drop is not None) + (extra is not None)
        m = (1 << len(self.slots)) - 1
        if drop is not None: m &= ~(1 << drop)
        r = self.B.mix(self.X, m, self.R, W0(n), LR, extra=extra, at=15)
        return np.log(r + 0.02).reshape(-1, len(self.B.inst)).mean(1)      # one number a kind
def run(arm, seed, gens, n, log=print, hand=None):
    rng = np.random.default_rng([seed, 5])
    slots = ['']; H = []; tried = set(['']); hist = []
    mon = {p: Eval(KIN[p], [3], 0) for p in ('train', 'gate')}
    t0 = time.process_time(); evals = 0
    for g in range(gens):
        E1, E2, E3 = (Eval(KIN['train'], [int(rng.integers(0, 3))], int(rng.integers(0, 8192))) for _ in range(3))
        G = Eval(KIN['gate'], [int(rng.integers(0, 3))], int(rng.integers(0, 8192)))
        # proposals
        cands = []
        tries = 0
        while len(cands) < n and tries < 20:
            tries += 1
            if g == 0 or arm == 'uniform': new = soup(rng, n)
            elif arm == 'gp': new = gp(rng, H[-400:] + slots * 3, n)
            else:
                l = Learner(slots if arm == 'rec' else (hand if arm == 'hand' else ['']), [''])
                l.read(("\n".join(H) + "\n").encode()); new = l.write(2 * n, seed=int(rng.integers(1 << 62)))
            for c in new:
                if c not in tried and len(cands) < n: tried.add(c); cands.append(c)
        b1 = E1.set(slots)
        gains = np.array([(b1 - E1.score(extra=E1.B.slot(c))).mean() for c in cands]); evals += len(cands)
        order = np.argsort(gains)[::-1]
        # the best are looked at again on fresh streams; the best of them are added greedily
        top = [cands[i] for i in order[:10]]
        added = []
        E2.set(slots); 
        for _ in range(3):
            s = [(E2.base - E2.score(extra=E2.col(c))).mean() if c not in added else -9 for c in top]; evals += len(top)
            k = int(np.argmax(s))
            if s[k] <= 0.0003: break
            added.append(top[k]); 
            new = slots + added
            if len(new) > MAXS:
                E2.set(new[:16]) if len(new) <= 16 else None
                loss = [(E2.score(drop=i) - E2.base).mean() for i in range(len(new))]; evals += len(new)
                new.pop(int(np.argmin(loss)))
            E2.set(new); cur = list(new)
            slots_try = cur
            # gate: fresh streams of the train kinds, and kinds the search never reads
            d_t = (E3.set(slots) - E3.set(slots_try)); d_g = (G.set(slots) - G.set(slots_try)); evals += 4
            if d_t.mean() > 0 and d_g.mean() > 0:
                slots = slots_try
            else:
                E2.set(slots); break
            added = [a for a in added if a in slots]
        good = [cands[i] for i in order[:max(1, n // 10)] if gains[i] > 0][::-1]
        H += good
        m = [float(np.exp(mon[p].set(slots).mean())) for p in ('train', 'gate')]
        hist.append(dict(g=g, slots=list(slots), mon=m, best=float(gains.max()), q90=float(np.quantile(gains, .9)), pos=float((gains > 0.0003).mean()), evals=evals, cpu=time.process_time() - t0))
        log(f"{arm} s{seed} g{g:02d} mon {m[0]:.4f} {m[1]:.4f}  best {gains.max():+.4f} q90 {np.quantile(gains,.9):+.5f} useful {(gains>0.0003).mean():.3f} n {len(slots)} cpu {time.process_time()-t0:.0f}s  +{[c for c in added if c in slots]}")
    return hist, H
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--arm'); ap.add_argument('--seed', type=int); ap.add_argument('--gens', type=int, default=25); ap.add_argument('--n', type=int, default=200)
    a = ap.parse_args()
    hand = ['', '0b', '0b1b', '0b1b2b', '0b1b2b3b', '0b1b2b3b4b5b', '0b1b2b3b4b5bl', 's7*0b+00b88*<?', '1b', '2b', '3b', '0b1bl', '0b1b2bl0b', 'p2%1b', 'p4%3b']
    h, H = run(a.arm, a.seed, a.gens, a.n, hand=hand)
    json.dump(dict(hist=h, H=H), open(f'/home/claude/work/l1_{a.arm}_{a.seed}.json', 'w'))
    print(h[-1]['slots'])
