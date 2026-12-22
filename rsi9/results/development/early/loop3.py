from proto import *
import json, argparse
MAXS, MAXR = 15, 4
LEN = 8192
def rand_line(rng, p_end=0.18, most=24):
    k = min(most, int(rng.geometric(p_end))); s = ''.join(TOK[i] for i in rng.integers(0, len(TOK), k))
    return ('!' + s) if rng.random() < 0.15 else s
def soup(rng, n): return [rand_line(rng) for _ in range(n)]
def gp(rng, pool, n, most=24):
    out = []
    for _ in range(n):
        u = rng.random()
        if u < 0.1 or not pool: out.append(rand_line(rng)); continue
        a = pool[rng.integers(len(pool))]; c = a
        if u < 0.4 and len(pool) > 1:
            b = pool[rng.integers(len(pool))]; i = rng.integers(len(a) + 1); j = rng.integers(len(b) + 1); c = a[:i] + b[j:].lstrip('!')
        for _ in range(1 + rng.poisson(0.5)):
            i = int(rng.integers(len(c) + 1)); w = rng.random(); t = TOK[rng.integers(len(TOK))]
            c = c[:i] + t + c[i:] if w < 0.4 else (c[:i] + t + c[i+1:] if w < 0.7 else c[:i] + c[i+1:])
        out.append(c[:most])
    return out
ALLOWED2 = bytes(1 if (chr(i) in TOK or chr(i) == '!') else 0 for i in range(256))

class Ev:
    def __init__(self, names, inst, start, length=LEN):
        self.B = Batch(names, inst, start, length); self.c, self.s = {}, {}
    def col(self, p):
        if p not in self.c: self.c[p] = self.B.slot(p)
        return self.c[p]
    def sel(self, p):
        if p not in self.s: self.s[p] = self.B.sel(p)
        return self.s[p]
    def set(self, G):
        slots, sels = G
        self.G = (list(slots), list(sels)); self.X = self.B.mat([self.col(p) for p in slots]); self.mask = (1 << len(slots)) - 1
        self.R = [self.sel(p) for p in sels]; self.base = self.score(); return self.base
    def score(self, extra=None, at=15, R=None):
        m = self.mask; n = bin(m | (1 << at if extra is not None else 0)).count('1')
        r = self.B.mix(self.X, m, self.R if R is None else R, W0(n), LR, extra=extra, at=at)
        return np.log(r + 0.02).reshape(-1, len(self.B.inst)).mean(1)
    def total(self, G): return self.set(G)

def add(G, line, at=None):
    slots, sels = list(G[0]), list(G[1])
    if line.startswith('!'):
        if at is None: sels.append(line[1:])
        else: sels[at] = line[1:]
    else:
        if at is None: slots.append(line)
        else: slots[at] = line
    return slots, sels
def lines_of(G): return [p for p in G[0]] + ['!' + p for p in G[1]]

class Writer:
    """The learner turned on its own record: it writes lines like the good ones, and prefers those that a second copy,
    which has read the others, finds unlikely."""
    def __init__(self, G, good, bad, most=24):
        self.a, self.b = Learner(*G), Learner(*G); self.most = most
        self.a.read(("\n".join(good) + "\n").encode()); self.b.read(("\n".join(bad) + "\n").encode())
    def write(self, n, seed):
        buf = ctypes.create_string_buffer(n * (self.most + 1)); L.ulm_write(self.a.h, n, self.most, ALLOWED2, 1.0, seed, buf); raw = buf.raw
        return [raw[i * (self.most + 1):(i + 1) * (self.most + 1)].split(b'\0', 1)[0].decode() for i in range(n)]
    def judge(self, line):
        t = (line + "\n").encode(); return self.b.ask(t) - self.a.ask(t)

def norm(S, line):
    return ('!' + S.shorten(line[1:].replace('!', ''))) if line.startswith('!') else S.shorten(line.replace('!', ''))
def mean_id(S, line):
    return S.meaning(line[1:].replace('!', '')) ^ 0x5555 if line.startswith('!') else S.meaning(line.replace('!', ''))

def run(arm, seed, gens, n, log=print, over=10, critic=True, hand=None, start=([''], ['']), frac=0.8):
    rng = np.random.default_rng([seed, 6]); G = start; S = Sample(seed)
    tried = {mean_id(S, l) for l in lines_of(G)}; good, bad, hist = [], [], []
    mon = {p: Ev(KIN[p], [3], 0) for p in ('train', 'gate')}
    t0 = time.process_time()
    for g in range(gens):
        t1 = time.process_time()
        # 1. proposals
        cands, seen_text = [], set()
        def take(c, limit):
            for x in c:
                if len(cands) >= limit: return
                if x in seen_text: continue
                seen_text.add(x); m = mean_id(S, x)
                if m in tried: continue
                tried.add(m); cands.append(x)
        if g == 0 or arm == 'uniform':
            while len(cands) < n: take(soup(rng, n), n)
        elif arm == 'gp':
            pool = good[-400:] + lines_of(G) * 3
            for _ in range(40):
                if len(cands) >= n: break
                take(gp(rng, pool, n), n)
        else:
            M = G if arm == 'rec' else start if arm == 'fix' else hand
            W = Writer(M, good, bad[-1500:])
            for _ in range(4):
                if len(cands) >= n: break
                new = list(dict.fromkeys(W.write(over * n, int(rng.integers(1 << 62)))))
                if critic:
                    v = np.array([W.judge(x) for x in new]); o = np.argsort(-v); k = int(n * frac)
                    take([new[i] for i in o], k); take([new[i] for i in rng.permutation(len(new))], n)
                else: take(new, n)
            if len(cands) < n: take(soup(rng, 4 * n), n)
        t2 = time.process_time()
        # 2. every proposal tried once on fresh streams of the train kinds
        E1 = Ev(KIN['train'], [int(rng.integers(0, 3))], int(rng.integers(0, LEN))); E1.set(G)
        gains = np.empty(len(cands))
        for i, c in enumerate(cands):
            gains[i] = (E1.base - (E1.score(R=E1.R + [E1.B.sel(c[1:])]) if c.startswith('!') else E1.score(extra=E1.B.slot(c)))).mean()
        o = np.argsort(-gains); k = max(1, len(cands) // 10)
        t3 = time.process_time()
        # 3. the best few: in which place, on fresh streams; then the gate on more streams, of the train kinds and of kinds never searched on
        E2 = Ev(KIN['train'], [int(rng.integers(0, 3))], int(rng.integers(0, LEN))); E2.set(G)
        V = [Ev(KIN['train'], [0, 1, 2], int(rng.integers(0, LEN))), Ev(KIN['gate'], [0, 1, 2], int(rng.integers(0, LEN)))]; vb = [v.set(G) for v in V]
        added = []
        for i in o[:6]:
            c = cands[i]
            if c.startswith('!'):
                if len(G[1]) < MAXR: s, at = (E2.base - E2.score(R=E2.R + [E2.sel(c[1:])])).mean(), None
                else:
                    r = [(E2.base - E2.score(R=E2.R[:j] + [E2.sel(c[1:])] + E2.R[j+1:])).mean() for j in range(MAXR)]; at = int(np.argmax(r)); s = r[at]
            else:
                if len(G[0]) < MAXS: s, at = (E2.base - E2.score(extra=E2.col(c))).mean(), None
                else: r = [(E2.base - E2.score(extra=E2.col(c), at=j)).mean() for j in range(MAXS)]; at = int(np.argmax(r)); s = r[at]
            if s <= 0: continue
            N = add(G, norm(S, c), at); vn = [v.set(N) for v in V]; d = [(a - b) for a, b in zip(vb, vn)]
            z = np.concatenate(d); ok = d[0].mean() > 0 and d[1].mean() > 0 and z.mean() / (z.std() / np.sqrt(len(z)) + 1e-9) > 1.0
            if ok: G = N; vb = vn; E2.set(G); added.append((norm(S, c), round(float(z.mean()), 5)))
        sh = {i: norm(S, cands[i]) for i in o[:k]}
        good += [sh[i] for i in o[:k]][::-1]; bad += [cands[i] for i in o[k:]]
        m = [float(np.exp(mon[p].set(G).mean())) for p in ('train', 'gate')]
        hist.append(dict(g=g, slots=G[0], sels=G[1], mon=m, best=float(gains.max()), q90=float(np.quantile(gains, .9)), added=added, cpu=time.process_time() - t0, cands=cands, gains=[round(float(x), 6) for x in gains], t=[t2 - t1, t3 - t2, time.process_time() - t3]))
        log(f"{arm} s{seed} g{g:02d} mon {m[0]:.4f} {m[1]:.4f}  best {gains.max():+.4f} q90 {np.quantile(gains,.9):+.5f} med {np.median(gains):+.5f} S{len(G[0])} R{len(G[1])} t {t2-t1:.1f}/{t3-t2:.1f}/{time.process_time()-t3:.1f} cpu {time.process_time()-t0:.0f}s  +{added}", flush=True)
    return hist, good, bad
HAND = (['', '0b', '0b1b', '0b1b2b', '0b1b2b3b', '0b1b2b3b4b5b', '0b1b2b3b4b5bl', 's7*0b+00b88*<?', '1b', '2b', '3b', '0b1bl', '0b1b2bl0b', 'p2%1b', 'p4%3b'], [''])
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--arm'); ap.add_argument('--seed', type=int); ap.add_argument('--gens', type=int, default=40); ap.add_argument('--n', type=int, default=200)
    ap.add_argument('--tag', default=''); ap.add_argument('--no-critic', action='store_true')
    a = ap.parse_args()
    h, gd, bd = run(a.arm, a.seed, a.gens, a.n, critic=not a.no_critic, hand=HAND)
    json.dump(dict(hist=h, good=gd, bad=bd), open(f'/home/claude/work/l3{a.tag}_{a.arm}_{a.seed}.json', 'w')); print(h[-1]['slots'], h[-1]['sels'])
