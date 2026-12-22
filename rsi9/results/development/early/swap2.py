from loop3 import *
import sys
def draw_cands(M, good, bad, G, seed, n, over=10, frac=0.8, mode='writer', S=None):
    r2 = np.random.default_rng([seed, 62]); tried = {mean_id(S, l) for l in lines_of(G)}; cands, seen = [], set()
    def take(c, limit):
        for x in c:
            if len(cands) >= limit: return
            if x in seen: continue
            seen.add(x); m = mean_id(S, x)
            if m in tried: continue
            tried.add(m); cands.append(x)
    if mode == 'uniform':
        while len(cands) < n: take(soup(r2, n), n)
    elif mode == 'gp':
        while len(cands) < n: take(gp(r2, good[-400:] + lines_of(G) * 3, n), n)
    else:
        W = M
        for _ in range(6):
            if len(cands) >= n: break
            new = list(dict.fromkeys(W.write(over * n, int(r2.integers(1 << 62)))))
            v = np.array([W.judge(x) for x in new]); o = np.argsort(-v)
            take([new[i] for i in o], int(n * frac)); take([new[i] for i in r2.permutation(len(new))], n)
        if len(cands) < n: take(soup(r2, 4 * n), n)
    return cands
if __name__ == '__main__':
    part, n, jobs = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]); S0 = Sample(0)
    rec = json.load(open('l2_rec_1.json'))['hist']; src = json.load(open('l2_gp_1.json'))['hist']; good, bad = [], []
    for g in range(10):
        o = np.argsort(-np.array(src[g]['gains'])); c = src[g]['cands']; good += [norm(S0, c[i]) for i in o[:20]][::-1]; bad += [c[i] for i in o[20:]]
    imps = [('L0', ([''], ['']), 'writer')] + [(f'rec{g}', ([S0.shorten(p) for p in rec[g]['slots']], ['']), 'writer') for g in (0, 1, 2, 5, 17)] + [('hand15', HAND, 'writer'), ('gp', None, 'gp'), ('uniform', None, 'uniform')]
    arts = {'one': ([''], ['']), 'mid': ([S0.shorten(p) for p in src[2]['slots']][:8], ['']), 'late': ([S0.shorten(p) for p in src[10]['slots']], [''])}
    B1 = Ev(KIN['train'], [0], 2048); B2 = Ev(KIN['train'], [1, 2], 5000); B3 = Ev(KIN['gate'], [1, 2], 5000)
    res = []
    for an, G in arts.items():
        if (list(arts).index(an)) % 2 != part % 2 and part < 2: continue
        for b in (B1, B2, B3): b.set(G)
        for name, M, mode in imps:
            W = Writer(M, good, bad[-1500:]) if mode == 'writer' else None
            y1, y2, allg = [], [], []
            for j in range(jobs):
                c = draw_cands(W, good, bad, G, 1000 + j, n, mode=mode, S=S0)
                def gain(E, x):
                    if x.startswith('!'): return (E.base - E.score(R=E.R + [E.B.sel(x[1:])])).mean()
                    return (E.base - E.score(extra=E.B.slot(x))).mean()
                g1 = np.array([gain(B1, x) for x in c]); k = int(np.argmax(g1)); allg += list(g1); y1.append(gain(B2, c[k])); y2.append(gain(B3, c[k]))
            y1, y2, allg = map(np.array, (y1, y2, allg))
            res.append((an, name, y1.tolist(), y2.tolist())); print(f"{an:5s} {name:8s} best of {n}: train {y1.mean():+.5f} ({y1.std(ddof=1)/len(y1)**.5:.5f}) gate {y2.mean():+.5f} ({y2.std(ddof=1)/len(y2)**.5:.5f})   all: mean {allg.mean():+.5f} q90 {np.quantile(allg,.9):+.5f} q99 {np.quantile(allg,.99):+.5f}", flush=True)
    json.dump(res, open(f'swap2_{part}_{n}.json', 'w'))
