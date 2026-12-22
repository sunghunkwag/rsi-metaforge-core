from loop3 import *
import sys
def one_job(M, good, bad, G, seed, n=200, gens=1, over=10, frac=0.8, mode='writer', k_try=8):
    """One improving job: from the learner G, `gens` rounds of n proposals written by M reading the record. Same streams for every M."""
    rng = np.random.default_rng([seed, 61]); S = Sample(seed); tried = {mean_id(S, l) for l in lines_of(G)}; good, bad = list(good), list(bad)
    for g in range(gens):
        cands, seen = [], set()
        def take(c, limit):
            for x in c:
                if len(cands) >= limit: return
                if x in seen: continue
                seen.add(x); m = mean_id(S, x)
                if m in tried: continue
                tried.add(m); cands.append(x)
        r2 = np.random.default_rng([seed, g, 62])
        if mode == 'uniform':
            while len(cands) < n: take(soup(r2, n), n)
        elif mode == 'gp':
            while len(cands) < n: take(gp(r2, good[-400:] + lines_of(G) * 3, n), n)
        else:
            W = Writer(M, good, bad[-1500:])
            for _ in range(4):
                if len(cands) >= n: break
                new = list(dict.fromkeys(W.write(over * n, int(r2.integers(1 << 62)))))
                v = np.array([W.judge(x) for x in new]); o = np.argsort(-v)
                take([new[i] for i in o], int(n * frac)); take([new[i] for i in r2.permutation(len(new))], n)
            if len(cands) < n: take(soup(r2, 4 * n), n)
        E1 = Ev(KIN['train'], [int(rng.integers(0, 3))], int(rng.integers(0, LEN))); E1.set(G)
        gains = np.array([(E1.base - (E1.score(R=E1.R + [E1.B.sel(c[1:])]) if c.startswith('!') else E1.score(extra=E1.B.slot(c)))).mean() for c in cands]); o = np.argsort(-gains)
        E2 = Ev(KIN['train'], [int(rng.integers(0, 3))], int(rng.integers(0, LEN))); E2.set(G)
        for i in o[:k_try]:
            c = cands[i]
            if c.startswith('!'): s, at = (E2.base - E2.score(R=E2.R + [E2.sel(c[1:])])).mean(), None
            elif len(G[0]) < MAXS: s, at = (E2.base - E2.score(extra=E2.col(c))).mean(), None
            else: r = [(E2.base - E2.score(extra=E2.col(c), at=j)).mean() for j in range(MAXS)]; at = int(np.argmax(r)); s = r[at]
            if s > 0: G = add(G, norm(S, c), at); E2.set(G)
        k = n // 10; good += [norm(S, cands[i]) for i in o[:k]][::-1]; bad += [cands[i] for i in o[k:]]
    return G
if __name__ == '__main__':
    part = int(sys.argv[1]); rec = json.load(open('l2_rec_1.json'))['hist']; S0 = Sample(0)
    src = json.load(open('l2_gp_1.json'))['hist']; g0 = 10           # the record of a run none of these improvers came from
    good, bad = [], []
    for g in range(g0):
        o = np.argsort(-np.array(src[g]['gains'])); c = src[g]['cands']; good += [norm(S0, c[i]) for i in o[:20]][::-1]; bad += [c[i] for i in o[20:]]
    imps = [('L0', ([''], ['']), 'writer')] + [(f'rec{g}', ([S0.shorten(p) for p in rec[g]['slots']], ['']), 'writer') for g in (0, 1, 2, 5, 17)] + [('hand15', HAND, 'writer'), ('gp', None, 'gp'), ('uniform', None, 'uniform')]
    mid = ([S0.shorten(p) for p in src[2]['slots']][:8], [''])
    T = {p: Ev(KIN[p], [0, 1, 2, 3], 4096) for p in ('train', 'gate')}
    out = []
    for seed in range(part, 6, 2):
        for an, A in (('blank', ([''], [''])), ('mid', mid)):
            j0 = [T[p].set(A).mean() for p in T]
            for name, M, mode in imps:
                t = time.process_time(); G = one_job(M, good, bad, A, 100 + seed, mode=mode); j = [T[p].set(G).mean() for p in T]
                out.append((seed, an, name, j0[0] - j[0], j0[1] - j[1])); print(f"{seed} {an:6s} {name:8s} gain train {j0[0]-j[0]:+.4f} gate {j0[1]-j[1]:+.4f}  {time.process_time()-t:.0f}s  S{len(G[0])}", flush=True)
    json.dump(out, open(f'swap1_{part}.json', 'w'))
