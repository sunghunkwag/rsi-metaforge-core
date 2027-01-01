"""The practised hand in plain numbers (craft.py of a program copy) beside the one of the loops (hand67.py): one visit of a pack, both hear the same looks and see the same moments. argv: PROGRAM NET.pkl NAME [MOMENTS]"""
import os, sys, pickle, time
S = "/tmp/claude-0/s/727497978870/scratchpad/"
if __name__ == "__main__":
    open("/proc/self/oom_score_adj", "w").write("970"); program, netpath, name = sys.argv[1:4]; long = int(sys.argv[4]) if len(sys.argv) > 4 else 128; sys.path[:0] = [program, S + "one"]; sys.dont_write_bytecode = True
    import numpy as np, torch
    import types, studies.liquid_mind as pkg                                                       # hand67 names the practice, but does not use it
    m = types.ModuleType('studies.liquid_mind.practice'); sys.modules[m.__name__] = m; pkg.practice = m
    from studies.liquid_mind import craft as K, forks, worlds as W
    import hand67 as h
    torch.set_num_threads(1); forks.Brood.here = forks.Brood(); known = pickle.load(open(netpath, "rb")); one = h.One(); one.load_state_dict({n: torch.from_numpy(v) for n, v in known["net"].items()}); craft = K.Craft(known["net"]); C, weigh = 4, (1., -1.27)
    p = W.Pack(name, C, C, 12345, 256); out, at = W.blank(C, 256), np.arange(C); p.step(None, out, at); J = p.joints; d = np.random.default_rng(3)
    p.lead(craft, weigh); print(name, "readings", p.reads().shape, "joints", J, "guide", p.guide is not None); g = p.guide
    D = p.reads().shape[1]; hand = h.Acts(one, C, D, J); x = p.reads().astype(float); now, last, did, clock, dt, came, fresh = x, x, np.zeros((C, 3, J)), g.clock.copy(), 1., np.zeros((C, 2)), np.zeros(C); best, grad, told = np.zeros((C, J)), np.zeros((C, J)), np.zeros((C, 2))
    g.sway[:] = 0; p.runs = False; real = p.guide.hear; heard = []
    def hear(sees, hands, gain, cost, over, done, ticks): heard.append((sees.copy(), hands.copy(), np.array(gain), np.array(cost), np.array(over), np.array(done), np.array(ticks))); real(sees, hands, gain, cost, over, done, ticks)
    g.hear = hear; worst = [0., 0., 0.]; spent = [0., 0.]
    for t in range(long):
        if t % 8 == 0 and t:
            hands = np.repeat(d.choice(np.arange(-4, 5) / 4, (8, 1, J)), C, 1); hands[:, 1] = d.choice(np.arange(-4, 5) / 4, (8, J)); a = time.time(); p.futures(hands.astype(np.float32), 16, False, 2); spent[0] += time.time() - a; p.runs = False
            sees, hh, gain, cost, over, done, ticks = heard[-1]; sees = sees.astype(float); y = np.nan_to_num(gain.astype(float)) * weigh[0] + np.nan_to_num(cost.astype(float)) * weigh[1]; ov = over.astype(bool); al = (np.cumsum(ov, 1) - ov == 0) & done[:, None]; mean = (sees * al[..., None]).sum(0) / np.maximum(al.sum(0), 1)[:, None]
            s = h.look(now[0], mean, (sees - mean) * al[..., None], hh, y, al, ov, ticks); hand.hear({n: torch.from_numpy(q)[None].expand(C, *q.shape) for n, q in s.items()})
            # the worth of the ends as the loops reckon it
            n = len(hh); e = np.concatenate([[0], np.cumsum(ticks)]); q = h.Acts(one, n, D, J); q.units = {k: v[:1].expand(n, *v.shape[1:]) for k, v in hand.units.items()}; q.codes = tuple(c[:1].expand(n, *c.shape[1:]) for c in hand.codes); q.age, q.sq = hand.age, hand.sq[:1].expand(n, -1)
            cm = np.repeat(y[:, -1:] / ticks[-1], 2, 1); dd = np.concatenate([np.repeat(hh[:, None], 3, 1), np.zeros((n, 2, J))], 1); v = q.moves(sees[:, -1], sees[:, -2], float(ticks[-1]), np.full(n, clock[0] + e[-1] / 20), cm, np.zeros(n), dd, np.zeros((n, 2)), False)[1] * float(hand.units["g"][0]) / .01
            b, l, w = h.last_look(hh, np.where(done, (y * .99 ** e[:-1]).sum(1) + .99 ** e[-1] * v, -np.inf)); best[:], grad[:], told[:] = b, l, w; worst[2] = max(worst[2], np.abs(g.best - best).max(), np.abs(g.leans - grad).max(), np.abs(g.told - told).max())
        if heard:
            a = time.time(); does, w = g.does(); spent[1] += time.time() - a; x, y = hand.moves(now, last, dt, clock, came, fresh, np.concatenate([did, best[:, None], grad[:, None]], 1), told); worst[0], worst[1] = max(worst[0], np.abs(does - x).max()), max(worst[1], np.abs(w - y).max() / (np.abs(y).max() + 1e-3))
            do = K.quarters(does + np.array([0, .1, .25, .5])[:, None] * d.normal(size=(C, J)))
        else: hand.sq += torch.from_numpy(now.astype(np.float32)) ** 2; hand.age += 1; do = d.choice(np.arange(-4, 5) / 4, (C, J))
        p.step(do.astype(np.float32), out, at); got = out["gain"][:C] * weigh[0] + out["cost"][:C] * weigh[1]; dt = float(out["dt"][0]); new = (out["ended"][:C] | out["cut"][:C]).astype(bool); x = p.reads().astype(float)
        q = np.exp(-dt / 20); came = np.where(new[:, None], 0, np.stack([got / dt, q * came[:, 1] + (1 - q) * got / dt], -1)); last = np.where(new[:, None], x, now); now = x; did = np.concatenate([do[:, None], did[:, :-1]], 1); did[new, 1:] = 0; best[new], grad[new], told[new] = 0, 0, 0; fresh = new.astype(float); clock = clock + dt / 20
        # copies go apart here on purpose, so looks are no longer made from one place: from here on only the first copy's place is heard
        if t % 8 == 7: p.engine.gather(0); p.log = [r[[0] * C] for r in p.log]; [setattr(p, k, getattr(p, k)[[0] * C]) for k in p.OWN]; g.follow(0); g.sway[:] = 0; now, last, did, came, best, grad, told, fresh, clock = (np.repeat(z[:1], C, 0) for z in (now, last, did, came, best, grad, told, fresh, clock)); hand.sq = hand.sq[:1].repeat(C, 1)
    p.close(); print(f"farthest apart: moves {worst[0]:.2e}, worth {worst[1]:.2e}, last look {worst[2]:.2e}; {len(heard)} looks; {1e3 * spent[0] / max(len(heard), 1):.1f} ms a look, {1e3 * spent[1] / long:.2f} ms a moment for what it does")
