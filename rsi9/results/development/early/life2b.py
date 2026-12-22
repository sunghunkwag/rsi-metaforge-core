"""how much an improver gains from a longer record"""
from life2 import *
if __name__ == '__main__':
    S0 = Sample(0); part = int(sys.argv[1]); budget, n = 300, 30
    good, bad = json.load(open('record_gp.json')); rec = json.load(open('l2_rec_1.json'))['hist']; g = lambda i: ([S0.shorten(p) for p in rec[i]['slots']], [''])
    conds = []
    for size in (0, 60, 200, 631):
        gg = good[:size]; bb = bad[:int(len(bad) * size / 631)]
        conds += [(f'rec17@{size}', Improver('writer', g(17)), gg, bb), (f'L0@{size}', Improver('writer', ([''], [''])), gg, bb), (f'gp@{size}', Improver('gp'), gg, bb)]
    out = {c[0]: [] for c in conds}
    for ki, k in enumerate(KIN['gate']):
        if ki % 2 != part: continue
        for inst in (1, 3):
            x = np.ascontiguousarray(Z[k][inst]); h = 8192; b0 = second_half(HAND, x, h)
            for name, im, gg, bb in conds:
                G, kept, dropped, tr = episode(im, gg, bb, HAND, x[:h], budget, n, inst + 11, S0); out[name].append(float(np.log(b0 / second_half(G, x, h))))
    json.dump(out, open(f'life2b_{part}.json', 'w'))
