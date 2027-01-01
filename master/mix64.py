"""A practised hand (its wires told) together with today's tries, in the visits of the life, without a mind. The four copies of a world really live different things for some moments, and all go on from where most has come. argv: PROGRAM NAME HAND.pkl OUT WAYS.. ; ways: quick (sixteen held hands tried every eight moments) | own (the
practised hand alone) | four (four of it that sway differently, the best after every SPAN moments) | both (one copy by today's tries, three by the practised hand) ; env VISITS=2 FROM=0 LONGV=512 SPAN=16 NICE"""
import os, sys, pickle, zlib, time
S = "/tmp/claude-0/s/727497978870/scratchpad/"
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("970"); program, name, path, out_, ways = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:]; sys.path.insert(0, program); sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn.functional as F
    from studies.liquid_mind import bodies as B, forks, practice as P, worlds as W
    torch.set_num_threads(1); forks.Brood.here = forks.Brood(); T, SPAN, weigh = int(E("LONGV", 512)), int(E("SPAN", 16)), (1., -1.27); k = pickle.load(open(path, "rb")); D, J = len(k["know"]["mean"]) - P.CAME, len(k["loud"]); know = P.Hand(D, J, np.random.default_rng(0), k["know"]); w = {n: torch.from_numpy(np.array(v)) for n, v in k["hand"].items()}; laws = pickle.load(open(S + "spine/laws4344.pkl", "rb"))
    net = lambda x: torch.tanh(F.linear(F.silu(F.linear(F.silu(F.linear(torch.from_numpy(x), w["a.weight"], w["a.bias"])), w["b.weight"], w["b.bias"])), w["c.weight"], w["c.bias"])).numpy(); got = {}
    def visit(v, way):
        seed = zlib.crc32(name.encode()) % (1 << 20) + 6711 + 7919 * v; C, splits = 4, way in ("four", "both", "swayed", "next"); p = B.Twin(name, seed, 32, C); G, tried, won = np.zeros(T), 0, []; d = np.random.default_rng([seed, 5])
        try:
            out, at = W.blank(C, 256), np.arange(C); p.step(None, out, at); x = [s for _, s in p.sheets]; o = np.concatenate([np.asarray(s.order[0]) + q for s, q in zip(x, np.cumsum([0] + [s.order.shape[1] for s in x[:-1]]))]); u = np.concatenate([np.asarray(s.unit[0]) for s in x]).astype(float); perm, turned, wait = p.perm[0].copy(), p.turned[0].copy(), np.full(C, int(p.delay[0]))
            def raw(): r = np.zeros((C, D)); r[:, o] = p.readings() / u; return r
            now = np.concatenate([raw(), np.zeros((C, P.CAME))], 1); last, did, clock, dt, sheet, hold, H = now, np.zeros((C, 6, J)), np.zeros(C), 1., B.Still(J, 1, laws, seed), None, None
            loud, sway, gains = np.array([0., 0., .25, .5])[:C, None] if way in ("both", "swayed") else np.array([0., .15, .3, .5])[:C, None], d.normal(size=(C, J)), np.zeros(C); worth = np.zeros(C); alive = np.ones(C)
            for t in range(T):
                if t and t % SPAN == 0 and splits:
                    b = int(np.argmax(worth + 1e-9 * d.random(C))) if worth.std() > 1e-9 else int(d.integers(C)); won.append(b); G[t - SPAN:t] = hist[:, b]; p.gather(b); now, last, did, clock = (np.repeat(z[b:b + 1], C, 0) for z in (now, last, did, clock)); worth[:], alive[:] = 0, 1; hold, H = hold, None; sway = d.normal(size=(C, J))
                if t % SPAN == 0: hist = np.zeros((SPAN, C))
                do = np.zeros((C, J))
                if way in ("quick", "both", "swayed", "next"):
                    if hold is None: hold = P.settled(d.normal(size=J))
                    if H is None or t >= H + 8:
                        x = sheet.some(np.array([0]), hold[None])[0]; gain, cost, over, done, ticks, *_ = p.futures(np.repeat(x[:, None], C, 1), 16, False); g = np.nan_to_num(np.asarray(gain, float)) * weigh[0] + np.nan_to_num(np.asarray(cost, float)) * weigh[1]; over = np.asarray(over)
                        y = (g * np.where(np.cumsum(over, 1) - over > 0, .3, 1.) * (P.FADE_ ** (np.cumsum(ticks) - ticks))[None, :, None]).sum(1)[:, 0]; y = np.where(np.asarray(done)[:, 0], y, -np.inf); sheet.heard(np.array([0]), np.arange(16)[None], y[:, None]); hold, H = x[int(y.argmax())] if y.std() > 1e-9 else x[int(d.integers(16))], t; tried += 256
                        if t % SPAN == 0: others = x[np.argsort(-y, kind="stable")[1:4]] if y.std() > 1e-9 else x[d.permutation(16)[:3]]
                    do[:1 if splits else C] = hold                                             # in the order of the visit
                if way == "next": do[1:] = others
                if way == "swayed": sway = P.sway(sway, dt, d); do[1:] = np.rint(4 * np.clip(hold + (loud * sway)[1:], -1, 1)) / 4
                if way not in ("quick", "swayed", "next"):
                    sway = P.sway(sway, dt, d); a = P.quarters(np.clip(net(know.feel(now, (now - last) / dt ** .5, clock, did, dt, wait)) + (loud * sway if splits else 0.), -1, 1)); i = slice(1 if way == "both" else 0, C); do[i] = a[i][:, perm] * turned
                p.step(do.astype(np.float32), out, at); g = out["gain"][:C] * weigh[0] + out["cost"][:C] * weigh[1]; ticks = float(out["dt"][0]); new = (out["ended"][:C] | out["cut"][:C]).astype(bool); home = np.zeros((C, J)); home[:, perm] = do * turned; did = np.concatenate([home[:, None], did[:, :-1]], 1); hist[t % SPAN] = g; worth += g * alive * P.FADE_ ** (t % SPAN); alive = np.where(out["ended"][:C], .3, alive)
                if not splits: G[t] = g[0]
                came = P.tasted(now[:, D:], g / k["unit"], ticks, new); y = np.concatenate([raw(), came], 1); last = np.where(new[:, None], y, now); now, dt, clock = y, ticks, clock + ticks / know.beat; did[new, 1:] = 0
            if splits: G[T - SPAN:] = hist[:, int(np.argmax(worth))]
        finally: p.close()
        return G, tried, won
    for way in ways:
        for v in range(int(E("FROM", 0)), int(E("FROM", 0)) + int(E("VISITS", 2))): t0 = time.time(); got[way, v] = (*visit(v, way), time.time() - t0)
    pickle.dump({"name": name, "got": got}, open(out_, "wb")); s = np.concatenate([got[k][0].reshape(-1, 64).sum(1) for k in got if k[0] == ways[0]]).std() + 1e-9
    for v in sorted({k[1] for k in got}): print(f"{name} visit {v}: " + " | ".join(f"{w} {got[w, v][0][16:].mean():.4g}" + (f" ({(got[w, v][0][16:].mean() - got[ways[0], v][0][16:].mean()) * 64 / s:+.2f})" if w != ways[0] else "") + (f" won {' '.join(f'{np.mean(np.array(got[w, v][2]) == i):.2f}' for i in range(4))}" if got[w, v][2] else "") + f" {got[w, v][3]:.0f}s" for w in ways), flush=True)
