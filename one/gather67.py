"""Visits of known bodies in packs of the life, with sixteen hands tried every eight moments; for every moment the teacher's word: what it would do, and what the place is worth to it. In the order and the units of home. argv: PROGRAM OUTDIR TEACHER.pkl.. (with its judge) ; env VISITS=12 FROM=0 NET (a net.pkl: then the one hand leads too) NICE
Writes OUTDIR/looks/NAME.pkl (some whole looks, for what goes with what) and OUTDIR/near/NAME.pkl.* (what was lived, with the last look)."""
import os, sys, pickle, zlib, time
S = "/tmp/claude-0/s/727497978870/scratchpad/"; WHOLE = (0, 8, 16, 24, 32, 48, 64, 96, 128, 192, 256, 384)
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("972"); program, outdir, files = sys.argv[1], sys.argv[2], sys.argv[3:]; sys.path[:0] = [program, S + "one"]; sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn.functional as F
    from studies.liquid_mind import bodies as B, forks, practice as P, worlds as W
    import hand67 as h
    torch.set_num_threads(1); forks.Brood.here = forks.Brood(); weigh, T, MANY = (1., -1.27), h.VISIT, int(E("VISITS", 12)); laws = pickle.load(open(S + "spine/laws4344.pkl", "rb")); [os.makedirs(outdir + x, exist_ok=True) for x in ("/looks", "/near", "/took")]; one = None
    if E("NET"): one = h.One(); one.load_state_dict({n: torch.from_numpy(v) for n, v in pickle.load(open(E("NET"), "rb"))["net"].items()})
    for path in files:
        k = pickle.load(open(path, "rb")); name = k["name"]; f_ = name.replace("/", "_") + ".pkl"; out_ = f"{outdir}/looks/{f_}"; first = int(E("FROM", 0))
        try: os.mkdir(f"{outdir}/took/{f_}.{first}")
        except FileExistsError: continue
        D, J, unit = len(k["know"]["mean"]) - P.CAME, len(k["loud"]), k["unit"]; know = P.Hand(D, J, np.random.default_rng(0), k["know"]); w, jd = ({n: torch.from_numpy(np.array(v)) for n, v in k[i].items()} for i in ("hand", "judge")); rows, t0 = [], time.time()
        three = lambda x, w, a, b, c: F.linear(F.silu(F.linear(F.silu(F.linear(torch.from_numpy(x), w[a + ".weight"], w[a + ".bias"])), w[b + ".weight"], w[b + ".bias"])), w[c + ".weight"], w[c + ".bias"]); net, judge = lambda x: torch.tanh(three(x, w, "a", "b", "c")).numpy().astype(float), lambda x: three(x, jd, *("abc" if "a.weight" in jd else "024"))[:, 0].numpy().astype(float)
        X, M, Q, L, wait_ = np.zeros((MANY, T, 2 * D), np.float32), np.zeros((MANY, T, 8), np.float32), np.zeros((MANY, T, 5, J), np.float32), np.zeros((MANY, T, J), np.float32), np.arange(MANY) % 4; r = np.zeros((MANY, T))
        try:
            for v in range(MANY):
                seed = zlib.crc32(name.encode()) % (1 << 20) + 6711 + 7919 * (v + 1000 + first); p = B.Twin(name, seed, 32, 1); d = np.random.default_rng([seed, 67])
                try:
                    p.delay[:] = v % 4; out, at = W.blank(1, 256), np.arange(1); p.step(None, out, at); x = [s for _, s in p.sheets]; o = np.concatenate([np.asarray(s.order[0]) + q for s, q in zip(x, np.cumsum([0] + [s.order.shape[1] for s in x[:-1]]))]); u = np.concatenate([np.asarray(s.unit[0]) for s in x]).astype(float); perm, turned, wait = p.perm[0].copy(), p.turned[0].copy(), np.array([v % 4])
                    def home(r): y = np.zeros((*r.shape[:-1], D)); y[..., o] = r / u; return y
                    now = np.concatenate([home(p.readings()), np.zeros((1, P.CAME))], 1); last, did, clock, dt, fresh, sheet, hold, lead, sway = now, np.zeros((1, 6, J)), d.random(1), 1., 0., B.Still(J, 1, laws, seed), P.settled(d.normal(size=J)), 0, d.normal(size=(1, J)); best, grad, told = np.zeros(J), np.zeros(J), np.zeros(2); hand = h.Acts(one, 1, D, J) if one is not None else None
                    for t in range(T):
                        if t % 8 == 0:
                            x = sheet.some(np.array([0]), hold[None])[0]; raw, ticks = p._moves(np.repeat(x[:, None, None], 16, 1).astype(np.float32)); gain, cost, over, done, shown = p.engine.futures(raw, ticks); e = np.concatenate([[0], np.cumsum(ticks)])
                            sees = np.concatenate([s.units(np.concatenate([np.asarray(W.reach(shown, q))[:, -len(ticks):].reshape(16, 16, 1, -1) for q in way], -1)) for way, s in p.sheets], -1)[:, :, 0]; g = np.nan_to_num(np.asarray(gain, float)[..., 0]) + weigh[1] * np.nan_to_num(np.asarray(cost, float)[..., 0]); over = np.asarray(over)[..., 0].astype(bool); ok = np.asarray(done)[:, 0] & np.isfinite(sees).all((1, 2)); z = home(np.nan_to_num(sees.astype(float))); hh = np.zeros((16, J)); hh[:, perm] = x * turned
                            cm = P.tasted(np.repeat(now[:, D:], 16, 0), g[:, -1] / unit, float(ticks[-1]), np.zeros(16, bool)); two = np.concatenate([z[:, -2:], np.stack([cm, cm], 1)], -1); y = (g * P.FADE_ ** e[:-1][None]).sum(1) + P.FADE_ ** e[-1] * unit * judge(know.feel(two[:, 1], (two[:, 1] - two[:, 0]) / float(ticks[-1]) ** .5, np.full(16, clock[0] + e[-1] / know.beat), np.repeat(hh[:, None], 6, 1), float(ticks[-1]), np.full(16, wait[0])))
                            y = np.where(ok, y, -np.inf); sheet.heard(np.array([0]), np.arange(16)[None], y[:, None]); i = int(y.argmax()) if ok.any() and np.ptp(y[ok]) > 1e-9 else int(d.integers(16)); hold = x[i]; best, grad, told = h.last_look(hh, y); alive = (np.cumsum(over, 1) - over == 0) & ok[:, None]
                            if t in WHOLE or hand is not None:
                                m = (z * alive[..., None]).sum(0) / np.maximum(alive.sum(0), 1)[:, None]; off = (z - m) * alive[..., None]
                                if t in WHOLE: rows.append({"x0": now[0, :D].astype(np.float32), "mean": m.astype(np.float32), "off": off.astype(np.float32), "hands": np.rint(4 * hh).astype(np.int8), "g": g.astype(np.float32), "alive": alive, "over": over, "ticks": np.asarray(ticks), "delay": v % 4, "age": t, "visit": v + first})
                                if hand is not None: hand.hear({n: torch.from_numpy(q)[None] for n, q in h.look(now[0, :D], m, off, hh, g, alive, over, ticks).items()})
                            lead = int(d.choice(4, p=(.2, .25, .25, .3) if hand is not None else (.35, .35, .3, 0.)))
                        f = know.feel(now, (now - last) / dt ** .5, clock, did, dt, wait); a, V = net(f), judge(f) * unit; five = np.concatenate([did[:, :3], best[None, None], grad[None, None]], 1); X[v, t], M[v, t], Q[v, t], L[v, t] = np.concatenate([now[0, :D], last[0, :D]]), (dt, clock[0], now[0, D] * unit, now[0, D + 1] * unit, fresh, *told, V[0] * (1 - P.FADE_)), five[0], a[0]
                        if hand is not None: b, _ = hand.moves(now[:, :D], last[:, :D], dt, clock, now[:, D:] * unit, np.array([fresh]), five, told[None])
                        sway = P.sway(sway, dt, d); c = b if lead == 3 else a; c = P.quarters(np.clip(c + (.35 * sway if lead in (1, 3) and t % 16 >= 8 or lead == 1 else 0), -1, 1)); do = hold if lead == 2 else c[0, perm] * turned; back = np.zeros((1, J)); back[:, perm] = do * turned; p.step(do[None].astype(np.float32), out, at); got = out["gain"][:1] + weigh[1] * out["cost"][:1]; ticks = float(out["dt"][0]); new = (out["ended"][:1] | out["cut"][:1]).astype(bool); r[v, t] = got[0]
                        did = np.concatenate([back[:, None], did[:, :-1]], 1); came = P.tasted(now[:, D:], got / unit, ticks, new); y = np.concatenate([home(p.readings()), came], 1); last = np.where(new[:, None], y, now); now, dt, clock, fresh = y, ticks, clock + ticks / 20., float(new[0]); did[new, 1:] = 0
                        if new[0]: best, grad, told = np.zeros(J), np.zeros(J), np.zeros(2)
                finally: p.close()
            if os.path.exists(out_): rows = (pickle.load(open(out_, "rb"))["looks"] + rows)[-36 * len(WHOLE):]
            pickle.dump({"name": name, "D": D, "J": J, "looks": rows}, open(out_ + ".new", "wb")); os.replace(out_ + ".new", out_); much = int(E("KEPT", 36)); h.Lived(f"{outdir}/near/{f_}", D, J, much).put(X[..., :D], X[..., D:], M, Q, wait_, L); open(f"{outdir}/near/{f_}.size", "w").write(f"{D} {J} {much}"); print(f"{name}: {MANY} visits, {len(rows)} whole looks, {time.time() - t0:.0f} s; a moment brings {r.mean():.4g}", flush=True)
        except Exception as e: print(name, "broke", repr(e)[:300], flush=True)
