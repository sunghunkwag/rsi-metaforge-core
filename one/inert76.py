"""Two ways of leading the same body, equally good: does it help to keep to the way one is on? At every place the way whose judge says most, less LAMBDA times how far its word lies from what was done last. argv: PROGRAM TEACHER.pkl P,G(reading:sign,..) Q,Z(joint:sign,..) LAMBDAS.. ; env LONG=256"""
import os, sys
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [sys.argv[1], S + "one"]; sys.dont_write_bytecode = True
import numpy as np, torch, even76 as v, ways76 as w
torch.set_num_threads(1); te = v.Teacher(sys.argv[2]); (P, G), (Q, Z) = (map(np.array, zip(*[(abs(int(a)), 1. if int(b) > 0 else -1.) for a, b in (x.split(":") for x in s.split(","))])) for s in sys.argv[3:5]); ways = [None, (P, G, Q, Z)]; long = int(os.environ.get("LONG", 256))


def pool(ways, lam, seed, blind=False):
    Pr = te.P; g = Pr.Ground(te.name, 64, 4, seed); n, J = g.n, g.joints; d = np.random.default_rng(seed); x = last = g.x.copy(); came, did, wait, clock, dt, got, much, turns, old, wide = np.zeros((n, 2)), np.zeros((n, 6, J)), d.choice(Pr.WAITS, n, p=Pr.WAIT), d.random(n), 1., np.zeros(n), 0., 0., None, 1.; hold = d.integers(-4, 5, (n, J)) / 4.
    for t in range(long):
        if blind: a = hold
        else:
            each = [te.words(x, last, came, did[:, :3], np.full(n, dt), clock, wait, c) for c in ways]; val = np.stack([e[1] for e in each]); wide = val[0].std() if t == 0 else .98 * wide + .02 * val[0].std()
            far = np.stack([((e[0] - did[:, 0]) ** 2).mean(1) for e in each]) if t else 0.; i = (val / (wide + 1e-12) - lam * far).argmax(0); a = np.stack([e[0] for e in each])[i, np.arange(n)]; turns += 0. if old is None else (i != old).mean(); old = i
        if t % 16 == 0: hold = d.integers(-4, 5, (n, J)) / 4.
        did = np.concatenate([Pr.quarters(a)[:, None], did[:, :-1]], 1); ticks, gain, cost, over, cut = g.step(did[np.arange(n), wait].astype(np.float32)); y = gain - 1.27 * cost; new = g.anew; came = Pr.tasted(came, y / te.unit, ticks, new); last = np.where(new[:, None], g.x, x); x, dt, clock = g.x.copy(), float(ticks), clock + ticks / 20.; did[new, 1:] = 0; got += y; much += ticks
    g.close(); return got / much, turns / long


if __name__ == "__main__":
    out = {}
    for seed in (76, 78):
        blind, own, mirror = pool(ways, 0, seed, True)[0].mean(), pool(ways[:1], 0, seed)[0].mean(), pool(ways[1:], 0, seed)[0].mean(); out.setdefault("mirror", []).append((mirror - blind) / (own - blind))
        for lam in map(float, sys.argv[5:]): r, t = pool(ways, lam, seed); out.setdefault(lam, []).append((r.mean() - blind) / (own - blind)); out.setdefault(f"turns {lam}", []).append(t)
        print(te.name, seed, f"teacher {own:.4f} chance {blind:.4f} |", " | ".join(f"{k} {x[-1]:.2f}" for k, x in out.items()), flush=True)
