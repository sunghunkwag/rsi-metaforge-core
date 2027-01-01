"""The one hand in visits of the life, told nothing about its wires: what it knows of them comes from the hands that are tried out anyway. Without a mind. argv: PROGRAM NET.pkl NAME TEACHER.pkl OUT WAYS.. ; ways: quick (sixteen held hands tried every eight moments, the best is held) | own (the practised hand, its wires told) | both (one copy
by the tries, three by the practised hand, the best goes on every SPAN moments) | one (the one hand alone; the looks go on) | four (four copies of it that sway more and more, the best goes on) | bone (one copy by the tries, three by the one hand); with V behind it: the one that goes on is chosen by what came and by what the hand itself says the place is worth to it ; env VISITS=2 FROM=0 LONGV=512 SPAN=16 NICE"""
import os, sys, pickle, zlib, time
S = "/tmp/claude-0/s/727497978870/scratchpad/"
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("970"); program, netpath, name, path, out_, ways = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6:]; sys.path[:0] = [program, S + "one"]; sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn.functional as F
    from studies.liquid_mind import bodies as B, forks, practice as P, worlds as W
    import hand67 as h
    torch.set_num_threads(1); forks.Brood.here = forks.Brood(); T, SPAN, weigh = int(E("LONGV", 512)), int(E("SPAN", 16)), (1., -1.27); laws = pickle.load(open(S + "spine/laws4344.pkl", "rb")); got = {}; known = pickle.load(open(netpath, "rb")); one = h.One(); one.load_state_dict({n: torch.from_numpy(v) for n, v in known["net"].items()})
    if os.path.exists(path): k = pickle.load(open(path, "rb")); D, J = len(k["know"]["mean"]) - P.CAME, len(k["loud"]); know = P.Hand(D, J, np.random.default_rng(0), k["know"]); w = {n: torch.from_numpy(np.array(v)) for n, v in k["hand"].items()}; net = lambda x: torch.tanh(F.linear(F.silu(F.linear(F.silu(F.linear(torch.from_numpy(x), w["a.weight"], w["a.bias"])), w["b.weight"], w["b.bias"])), w["c.weight"], w["c.bias"])).numpy()
    def visit(v, way):
        judged, way = way.endswith("V"), way.rstrip("V"); C, splits, looks, by1 = 4, way in ("both", "bone", "four"), way in ("quick", "both", "one", "bone", "four"), way in ("one", "bone", "four"); seed = zlib.crc32(name.encode()) % (1 << 20) + 6711 + 7919 * v; p = B.Twin(name, seed, 32, C); G, won = np.zeros(T), []; d = np.random.default_rng([seed, 5])
        try:
            out, at = W.blank(C, 256), np.arange(C); p.step(None, out, at); J = p.joints; x = [s for _, s in p.sheets]; o = np.concatenate([np.asarray(s.order[0]) + q for s, q in zip(x, np.cumsum([0] + [s.order.shape[1] for s in x[:-1]]))]); u = np.concatenate([np.asarray(s.unit[0]) for s in x]).astype(float); perm, turned, wait = p.perm[0].copy(), p.turned[0].copy(), np.full(C, int(p.delay[0])); D = len(o)
            def raw():
                if by1: return p.readings().astype(float)                                      # as the visit shows them
                r = np.zeros((C, D)); r[:, o] = p.readings() / u; return r
            now = np.concatenate([raw(), np.zeros((C, P.CAME))], 1); last, did, clock, dt, fresh, sheet, hold, H, hand = now, np.zeros((C, 6, J)), np.zeros(C), 1., np.zeros(C), B.Still(J, 1, laws, seed), None, None, h.Acts(one, C, D, J) if by1 else None
            loud, sway, worth, alive, far = np.array([0., 0., .25, .5] if way != 'four' else [0., .15, .3, .5])[:, None], d.normal(size=(C, J)), np.zeros(C), np.ones(C), 1.; best, grad, told = np.zeros((C, J)), np.zeros((C, J)), np.zeros((C, 2)); five = lambda: np.concatenate([did[:, :3], best[:, None], grad[:, None]], 1)
            for t in range(T):
                if t and t % SPAN == 0 and splits:
                    
                    if judged: worth = worth * (1 - P.FADE_) / float(hand.units["g"][0]) + far * hand.moves(now[:, :D], last[:, :D], dt, clock, now[:, D:], fresh, five(), told, False)[1]
                    far = 1.; b = int(np.argmax(worth + 1e-9 * d.random(C))) if worth.std() > 1e-9 else int(d.integers(C)); won.append(b); G[t - SPAN:t] = hist[:, b]; p.gather(b); now, last, did, clock, fresh = (np.repeat(z[b:b + 1], C, 0) for z in (now, last, did, clock, fresh)); worth[:], alive[:] = 0, 1; H = None; sway = d.normal(size=(C, J))
                    best, grad, told = (np.repeat(z[b:b + 1], C, 0) for z in (best, grad, told))
                    if by1: hand.sq = hand.sq[b:b + 1].repeat(C, 1)
                if t % SPAN == 0: hist = np.zeros((SPAN, C))
                do = np.zeros((C, J))
                if looks:
                    if hold is None: hold = P.settled(d.normal(size=J))
                    if H is None or t >= H + 8:
                        x = sheet.some(np.array([0]), hold[None])[0]
                        if by1:
                            m, ticks = p._moves(np.repeat(x[:, None, None], 16, 1).repeat(C, 2).astype(np.float32)); gain, cost, over, done, shown = p.engine.futures(m, ticks); sees = np.concatenate([s.units(np.concatenate([np.asarray(W.reach(shown, q))[:, -len(ticks):].reshape(16, 16, C, -1) for q in w_], -1)) for w_, s in p.sheets], -1)[:, :, 0].astype(float)
                        else: gain, cost, over, done, ticks, *_ = p.futures(np.repeat(x[:, None], C, 1), 16, False)
                        g = np.nan_to_num(np.asarray(gain, float)) * weigh[0] + np.nan_to_num(np.asarray(cost, float)) * weigh[1]; over = np.asarray(over)
                        y = (g * np.where(np.cumsum(over, 1) - over > 0, .3, 1.) * (P.FADE_ ** (np.cumsum(ticks) - ticks))[None, :, None]).sum(1)[:, 0]; y = np.where(np.asarray(done)[:, 0], y, -np.inf); sheet.heard(np.array([0]), np.arange(16)[None], y[:, None]); hold, H = x[int(y.argmax())] if np.ptp(y[np.isfinite(y)]) > 1e-9 else x[int(d.integers(16))], t
                        if by1:
                            ov = over[:, :, 0].astype(bool); al = (np.cumsum(ov, 1) - ov == 0) & np.asarray(done)[:, :1]; mean = (np.nan_to_num(sees) * al[..., None]).sum(0) / np.maximum(al.sum(0), 1)[:, None]; s = h.look(now[0, :D], mean, np.nan_to_num(sees - mean) * al[..., None], x, g[:, :, 0], al, ov, ticks); hand.hear({n: torch.from_numpy(z)[None].expand(C, *z.shape) for n, z in s.items()}); w_ = h.last_look(x, y); here = slice(0, C if t % SPAN == 0 or not splits else 1); best[here], grad[here], told[here] = w_
                    do[:(way != 'four') if splits else C] = hold
                if way not in ("quick",):
                    sway = P.sway(sway, dt, d); i = slice(1 if splits and way != 'four' else 0, C)
                    if by1: a, _ = hand.moves(now[:, :D], last[:, :D], dt, clock, now[:, D:], fresh, five(), told); do[i] = P.quarters(np.clip(a + (loud * sway if splits else 0.), -1, 1))[i]
                    else: a = P.quarters(np.clip(net(know.feel(now, (now - last) / dt ** .5, clock, did, dt, wait)) + (loud * sway if splits else 0.), -1, 1)); do[i] = a[i][:, perm] * turned
                p.step(do.astype(np.float32), out, at); g = out["gain"][:C] * weigh[0] + out["cost"][:C] * weigh[1]; ticks = float(out["dt"][0]); new = (out["ended"][:C] | out["cut"][:C]).astype(bool)
                if by1: home = do
                else: home = np.zeros((C, J)); home[:, perm] = do * turned
                did = np.concatenate([home[:, None], did[:, :-1]], 1); hist[t % SPAN] = g; worth += g * (far if judged else alive * P.FADE_ ** (t % SPAN)); far *= P.FADE_ ** ticks; alive = np.where(out["ended"][:C], .3, alive)
                if not splits: G[t] = g[0]
                came = P.tasted(now[:, D:], g / (1. if by1 else k["unit"]), ticks, new); y = np.concatenate([raw(), came], 1); last = np.where(new[:, None], y, now); now, dt, clock, fresh = y, ticks, clock + ticks / 20., new.astype(float); did[new, 1:] = 0; best[new], grad[new], told[new] = 0, 0, 0
            if splits: G[T - SPAN:] = hist[:, int(np.argmax(worth))]
        finally: p.close()
        return G, 0, won
    for way in ways:
        for v in range(int(E("FROM", 0)), int(E("FROM", 0)) + int(E("VISITS", 2))): t0 = time.time(); got[way, v] = (*visit(v, way), time.time() - t0)
    pickle.dump({"name": name, "got": got, "lessons": known["lessons"]}, open(out_, "wb")); s = np.sqrt(np.mean([np.var(np.concatenate([got[w_, v][0].reshape(-1, 64).sum(1) for v in sorted({q[1] for q in got})])) for w_ in ways])) + 1e-9
    for v in sorted({q[1] for q in got}): print(f"{name} visit {v}: " + " | ".join(f"{w_} {got[w_, v][0].mean():.4g}" + (f" ({(got[w_, v][0].mean() - got[ways[0], v][0].mean()) * 64 / s:+.2f})" if w_ != ways[0] else "") + (f" won {' '.join(f'{np.mean(np.array(got[w_, v][2]) == i):.2f}' for i in range(4))}" if got[w_, v][2] else "") + f" {got[w_, v][3]:.0f}s" for w_ in ways), flush=True)
