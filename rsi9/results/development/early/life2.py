"""Pilot 2: a life of streams. In every stream the learner reads its record and its own source, writes modifications,
tries them on what it has seen of the stream, and keeps what helps; what it kept goes into the record."""
from loop3 import *
from life1 import One, second_half, SCR, MX
import sys
def soup_line(rng, sel):
    k = min(24, int(rng.geometric(0.18))); s = ''.join(TOK[i] for i in rng.integers(0, len(TOK), k)); return '!' + s if sel else s
class Improver:
    """mode: 'writer' (the learner M reads the record and writes), 'gp' (hand-written variation), 'soup' (random programs)"""
    def __init__(self, mode, M=None, share_sel=0.3, share_soup=0.2, over=10, critic=True):
        self.mode, self.M, self.ss, self.sp, self.over, self.critic = mode, M, share_sel, share_soup, over, critic
    def start(self, good, bad, G, S):
        self.S = S; self.good, self.bad = list(good), list(bad)
        own = lines_of(G)
        if self.mode == 'writer':
            self.a, self.b = Learner(*self.M), Learner(*self.M)
            self.a.read(("\n".join(self.good[-800:] + own) + "\n").encode()); self.b.read(("\n".join(self.bad[-800:]) + "\n").encode())
        self.local = own
    def learn(self, good, bad):
        self.good += good; self.bad += bad; self.local = self.local + good * 2
        if self.mode == 'writer':
            if good: self.a.read(("\n".join(good) + "\n").encode())
            if bad: self.b.read(("\n".join(bad) + "\n").encode())
    def raw(self, rng, sel, n):
        if self.mode == 'soup': return [soup_line(rng, sel) for _ in range(n)]
        if self.mode == 'gp':
            pool = [l for l in self.good[-400:] + self.local * 3 if l.startswith('!') == sel] or [''] ; out = []
            for _ in range(n):
                a = pool[rng.integers(len(pool))].lstrip('!'); c = a
                if rng.random() < 0.35:
                    q = self.good[-400:] + self.local * 3; b = q[rng.integers(len(q))].lstrip('!'); i = rng.integers(len(a) + 1); j = rng.integers(len(b) + 1); c = a[:i] + b[j:]
                for _ in range(1 + rng.poisson(0.5)):
                    i = int(rng.integers(len(c) + 1)); w = rng.random(); t = TOK[rng.integers(len(TOK))]
                    c = c[:i] + t + c[i:] if w < 0.4 else (c[:i] + t + c[i+1:] if w < 0.7 else c[:i] + c[i+1:])
                out.append(('!' if sel else '') + c[:24])
            return out
        buf = ctypes.create_string_buffer(n * 25); out = []
        pre = b'!' if sel else b''
        L.ulm_write_from(self.a.h, pre, len(pre), n, 24, ALLOWED, 1.0, int(rng.integers(1 << 62)), buf); r = buf.raw
        out = [('!' if sel else '') + r[i * 25:(i + 1) * 25].split(b'\0', 1)[0].decode() for i in range(n)]
        out = list(dict.fromkeys(out))
        if self.critic:
            v = [self.b.ask((x + "\n").encode()) - self.a.ask((x + "\n").encode()) for x in out]; out = [out[i] for i in np.argsort(-np.array(v))]
        return out
    def propose(self, rng, n, tried):
        """n new lines: a share of selectors, a share of random programs"""
        out = []; self.src = []
        for sel, m in ((True, int(round(n * self.ss))), (False, n - int(round(n * self.ss)))):
            k = int(round(m * self.sp)) if self.mode != 'soup' else 0
            for quota, gen in ((m - k, lambda: self.raw(rng, sel, self.over * m if self.mode == 'writer' else 3 * m)), (k, lambda: [soup_line(rng, sel) for _ in range(3 * k)])):
                got = 0
                for _ in range(8):
                    if got >= quota: break
                    for x in gen():
                        if got >= quota: break
                        i = mean_id(self.S, x)
                        if i in tried: continue
                        tried.add(i); out.append(x); got += 1
        return out
def episode(imp, good, bad, G, x, budget, n, seed, S, keep=16.0):
    """rewrite G for the stream x; returns the new learner and what was kept"""
    rng = np.random.default_rng([seed, 71]); E = One([x]); E.set(G); imp.start(good, bad, G, S); tried = {mean_id(S, l) for l in lines_of(G)}
    kept, dropped, used, trace = [], [], 0, [E.base]
    while used < budget:
        c = imp.propose(rng, n, tried)
        if not c: break
        v = np.array([E.base - (E.score(R=E.R + [E.B.sel(q[1:])]) if q.startswith('!') else E.score(extra=E.B.slot(q))) for q in c]); used += len(c); now = []
        for i in np.argsort(-v)[:2]:
            q = c[i]
            if v[i] < -50: continue
            if q.startswith('!'):
                if len(G[1]) < MAXR: s, at = E.base - E.score(R=E.R + [E.sel(q[1:])]), None
                else: r = [E.base - E.score(R=E.R[:j] + [E.sel(q[1:])] + E.R[j+1:]) for j in range(MAXR)]; at = int(np.argmax(r)); s = r[at]
            elif len(G[0]) < MAXS: s, at = E.base - E.score(extra=E.col(q)), None
            else: r = [E.base - E.score(extra=E.col(q), at=j) for j in range(MAXS)]; at = int(np.argmax(r)); s = r[at]
            if s > keep: q = norm(S, q); G = add(G, q, at); E.set(G); now.append(q)
        rest = [c[i] for i in range(len(c)) if v[i] <= 0]
        kept += now; dropped += rest; imp.learn(now, rest); trace.append(E.base)
    return G, kept, dropped, trace
