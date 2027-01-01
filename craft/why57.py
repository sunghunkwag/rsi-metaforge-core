"""One visit of the smoke trial without the mind: what the copies that go ahead bring, what the hand says their places are worth, and who wins. argv: PROGRAM NET NAME ROOT INDEX [MOMENTS] ; env TEACH=1: its teacher leads"""
import os, sys, pickle, zlib
S = "/tmp/claude-0/s/727497978870/scratchpad/"
if __name__ == "__main__":
    E = os.environ.get; open("/proc/self/oom_score_adj", "w").write("970"); program, net, name, root, index = sys.argv[1:6]; T = int(sys.argv[6]) if len(sys.argv) > 6 else 128; sys.path.insert(0, program); sys.dont_write_bytecode = True
    import numpy as np
    from studies.liquid_mind import bodies as B, craft as K, forks, practice as P, worlds as W
    forks.Brood.here = forks.Brood(); C, weigh = 4, (1., -1.27); known = pickle.load(open(net, "rb")); craft = K.Craft(known["net"]); laws = pickle.load(open(S + "spine/laws4344.pkl", "rb")); seed = int(np.random.default_rng([int(root), int(index)]).integers(2 ** 31)) if int(index) >= 0 else zlib.crc32(name.encode()) % (1 << 20) + 6711 + 7919 * int(root)
    p = W.Pack(name, C, C, seed, 256); print(name, "seed", seed, "delay", p.delay[0], "pace", p.pace, "joints", p.joints, "can", p.lead(craft, weigh), flush=True); g = p.guide; worth, rows = g.worth, []
    def says(): w = worth(); rows.append(w); return w
    g.worth = says; gather = p.engine.gather; picks = []
    def gathers(b): picks.append(b); return gather(b)
    p.engine.gather = gathers
    out, at, J, d = W.blank(C, 256), np.arange(C), p.joints, np.random.default_rng([seed, 5]); p.step(None, out, at); sheet, hold, G, led = B.Still(J, 1, laws, seed), P.settled(d.normal(size=J)), np.zeros((T, 2)), np.zeros(T)
    for t in range(T):
        if t % 8 == 0 and not out["lent"][0]:
            x = sheet.some(np.array([0]), hold[None])[0]; hands = np.stack([x[:8], x[8:], x[:8], x[8:]], 1).astype(np.float32); gain, cost, over, done, ticks, *_ = p.futures(hands, 16, False, 2)
            q = np.concatenate([np.nan_to_num(gain[:, :, b]) * weigh[0] + np.nan_to_num(cost[:, :, b]) * weigh[1] for b in range(2)]); y = q.sum(1); y = np.where(np.concatenate([done[:, 0], done[:, 1]]), y, -np.inf); sheet.heard(np.array([0]), np.arange(16)[None], y[:, None]); hold = x[int(y.argmax())]
            if t < 24 or t % 64 == 0: print(f"  look at {t}: best of the tries {y.max():.3g}, mean {y[np.isfinite(y)].mean():.3g} in {ticks.sum()} ticks; the unit of what comes {g.units['came']:.3g}, readings alive {(g.units['live'] > 0).sum()} of {len(g.units['live'])}", flush=True)
        p.step(np.repeat(hold[None], C, 0).astype(np.float32), out, at); G[t] = out["gain"][0], out["cost"][0]; led[t] = out["lent"][0] or out["taken"][0]
        if t % 8 == 0 and rows: print(f"  {t}: worth of the places {np.round(rows[-1], 3)} best {picks[-1]} won {p.won}", flush=True)
    print("led", led.mean(), "a moment brings", (G @ np.array(weigh)).mean()); p.close()
