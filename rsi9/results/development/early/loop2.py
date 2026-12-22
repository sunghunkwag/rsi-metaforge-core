from proto import *
import json, argparse
from loop1 import soup, gp
MAXS = 15
class Eval:
    """A batch of streams and the learner's code length on it, slot by slot."""
    def __init__(self, names, inst, start, length=8192):
        self.B = Batch(names, inst, start, length); self.R = [self.B.sel('')]; self.cache = {}; self.names = names
    def col(self, p):
        if p not in self.cache: self.cache[p] = self.B.slot(p)
        return self.cache[p]
    def set(self, slots):
        assert len(slots) <= MAXS
        self.slots = list(slots); self.X = self.B.mat([self.col(p) for p in slots]); self.mask = (1 << len(slots)) - 1
        self.base = self.score(); return self.base
    def score(self, extra=None, at=15, drop=None):
        m = self.mask if drop is None else self.mask & ~(1 << drop)
        n = bin(m | (1 << at if extra is not None else 0)).count('1')
        r = self.B.mix(self.X, m, self.R, W0(n), LR, extra=extra, at=at)
        return np.log(r + 0.02).reshape(-1, len(self.B.inst)).mean(1)
def draw(rng, pool): return Eval(KIN[pool], [int(rng.integers(0, 3))], int(rng.integers(0, 8192)))
def propose(arm, rng, n, slots, H, tried, hand, info):
    cands, tries, made = [], 0, 0
    l = None
    if arm in ('rec', 'fix', 'hand'):
        l = Learner({'rec': slots, 'fix': [''], 'hand': hand}[arm], ['']); l.read(("\n".join(H) + "\n").encode())
    while len(cands) < n and tries < 30:
        tries += 1
        new = soup(rng, n) if arm == 'uniform' else gp(rng, H[-400:] + slots * 3, n) if arm == 'gp' else l.write(2 * n, seed=int(rng.integers(1 << 62)))
        made += len(new)
        for c in new:
            if c not in tried and len(cands) < n: tried.add(c); cands.append(c)
    info['made'] = made
    return cands
def run(arm, seed, gens, n, log=print, hand=None, top=8):
    rng = np.random.default_rng([seed, 5]); slots = ['']; H = []; tried = set(['']); hist = []
    mon = {p: Eval(KIN[p], [3], 0) for p in ('train', 'gate')}
    t0 = time.process_time(); evals = 0
    for g in range(gens):
        E1, E2, E3, G = draw(rng, 'train'), draw(rng, 'train'), draw(rng, 'train'), draw(rng, 'gate')
        info = {}
        cands = propose('uniform' if g == 0 else arm, rng, n, slots, H, tried, hand, info)
        E1.set(slots); full = len(slots) == MAXS
        b1 = E1.base
        gains = np.array([(b1 - E1.score(extra=E1.B.slot(c))).mean() for c in cands]); evals += len(cands)
        order = np.argsort(-gains); added = []
        E2.set(slots)
        for c in [cands[i] for i in order[:top]]:
            if len(slots) < MAXS:
                new = slots + [c]; gain = (E2.base - E2.score(extra=E2.col(c))).mean(); evals += 1
            else:
                s = [(E2.base - E2.score(extra=E2.col(c), at=j)).mean() for j in range(1, MAXS)]; evals += MAXS - 1
                j = int(np.argmax(s)) + 1; gain = s[j - 1]; new = list(slots); new[j] = c
            if gain <= 0: continue
            d_t = (E3.set(slots) - E3.set(new)).mean(); d_g = (G.set(slots) - G.set(new)).mean(); evals += 4
            if d_t > 0 and d_g > 0: slots = new; added.append(c); E2.set(slots)
        H += [cands[i] for i in order[:n // 10]][::-1]
        m = [float(np.exp(mon[p].set(slots).mean())) for p in ('train', 'gate')]
        hist.append(dict(g=g, slots=list(slots), mon=m, best=float(gains.max()), q90=float(np.quantile(gains, .9)), med=float(np.median(gains)), evals=evals, cpu=time.process_time() - t0, added=len(added), made=info['made'], cands=cands, gains=[round(float(x), 6) for x in gains]))
        log(f"{arm} s{seed} g{g:02d} mon {m[0]:.4f} {m[1]:.4f}  best {gains.max():+.4f} q90 {np.quantile(gains,.9):+.5f} med {np.median(gains):+.5f} made {info['made']} n {len(slots)} cpu {time.process_time()-t0:.0f}s  +{added}", flush=True)
    return hist, H
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--arm'); ap.add_argument('--seed', type=int); ap.add_argument('--gens', type=int, default=40); ap.add_argument('--n', type=int, default=200)
    a = ap.parse_args()
    hand = ['', '0b', '0b1b', '0b1b2b', '0b1b2b3b', '0b1b2b3b4b5b', '0b1b2b3b4b5bl', 's7*0b+00b88*<?', '1b', '2b', '3b', '0b1bl', '0b1b2bl0b', 'p2%1b', 'p4%3b']
    h, H = run(a.arm, a.seed, a.gens, a.n, hand=hand)
    json.dump(dict(hist=h, H=H), open(f'/home/claude/work/l2_{a.arm}_{a.seed}.json', 'w')); print(h[-1]['slots'])
