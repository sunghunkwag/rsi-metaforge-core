"""a neutral life on the train kinds (hand-written variation), then every improver on the gate kinds with that record"""
from life2 import *
if __name__ == '__main__':
    S0 = Sample(0); part = int(sys.argv[1]); budget, n = 300, 30
    import os
    if not os.path.exists('record_gp.json'):
        if part == 0:
            rng = np.random.default_rng(3); good, bad = [], []; t = time.time()
            order = [(k, i) for i in range(3) for k in KIN['train']]
            for e, j in enumerate(rng.permutation(len(order))):
                k, i = order[j]; o = int(rng.integers(0, 8192)); x = np.ascontiguousarray(Z[k][i][o:o + 8192])
                G, kept, dropped, tr = episode(Improver('gp'), good, bad, HAND, x, budget, n, e, S0); good += kept; bad += dropped
                if e % 8 == 0: print(e, k, f"{np.log(tr[0]/tr[-1])*100:.2f}%", kept[-6:], f"{time.time()-t:.0f}s", flush=True)
            json.dump((good, bad), open('record_gp.tmp', 'w')); os.rename('record_gp.tmp', 'record_gp.json')
        else:
            while not os.path.exists('record_gp.json'): time.sleep(1)
    good, bad = json.load(open('record_gp.json')); print(len(good), len(bad), good[-20:])
    rec = json.load(open('l2_rec_1.json'))['hist']; g = lambda i: ([S0.shorten(p) for p in rec[i]['slots']], [''])
    imps = {'L0': Improver('writer', ([''], [''])), 'rec0': Improver('writer', g(0)), 'rec1': Improver('writer', g(1)), 'rec5': Improver('writer', g(5)), 'rec17': Improver('writer', g(17)), 'hand15': Improver('writer', HAND),
            'rec17-nocritic': Improver('writer', g(17), critic=False), 'gp': Improver('gp'), 'soup': Improver('soup')}
    out = {m: [] for m in imps}
    for ki, k in enumerate(KIN['gate']):
        if ki % 2 != part: continue
        for inst in (0, 2):
            x = np.ascontiguousarray(Z[k][inst]); h = 8192; b0 = second_half(HAND, x, h); row = []
            for name, im in imps.items():
                G, kept, dropped, tr = episode(im, good, bad, HAND, x[:h], budget, n, inst + 1, S0); out[name].append(float(np.log(b0 / second_half(G, x, h))))
            print(f"{k:26s} {inst} " + '  '.join(f"{m} {out[m][-1]*100:+.2f}" for m in imps), flush=True)
    json.dump(out, open(f'life2a_{part}.json', 'w'))
    print('mean', '  '.join(f"{m} {np.mean(v)*100:+.2f}" for m, v in out.items()))
