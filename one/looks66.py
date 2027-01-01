"""Looks of bodies in packs of the life: what sixteen hands that were tried from one place have done in sixteen moments, in the order and the units of home. argv: PROGRAM OUTDIR HAND.pkl.. ; env VISITS=24 FROM=0 NICE
The visits are led now by the practised hand, now by that hand with sways, now by the best of the tried hands. Every look: x0 (D), mean (16, D), off (16 hands, 16 moments, D: what sets them apart), hands (16, J), g (16, 16), over, ticks (16), delay, age, before (4, J)."""
import os, sys, pickle, zlib, time
S = "/tmp/claude-0/s/727497978870/scratchpad/"; WHEN = (0, 8, 16, 32, 64, 128)
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("972"); program, outdir, files = sys.argv[1], sys.argv[2], sys.argv[3:]; sys.path.insert(0, program); sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn.functional as F
    from studies.liquid_mind import bodies as B, forks, practice as P, worlds as W
    torch.set_num_threads(1); forks.Brood.here = forks.Brood(); weigh = (1., -1.27); laws = pickle.load(open(S + "spine/laws4344.pkl", "rb")); os.makedirs(outdir, exist_ok=True)
    for path in files:
        k = pickle.load(open(path, "rb")); name = k["name"]; out_ = f"{outdir}/{name.replace('/', '_')}.pkl"
        if os.path.exists(out_) or os.path.exists(out_ + ".busy"): continue
        open(out_ + ".busy", "w").close(); D, J = len(k["know"]["mean"]) - P.CAME, len(k["loud"]); know = P.Hand(D, J, np.random.default_rng(0), k["know"]); w = {n: torch.from_numpy(np.array(v)) for n, v in k["hand"].items()}; rows, t0 = [], time.time()
        net = lambda x: torch.tanh(F.linear(F.silu(F.linear(F.silu(F.linear(torch.from_numpy(x), w["a.weight"], w["a.bias"])), w["b.weight"], w["b.bias"])), w["c.weight"], w["c.bias"])).numpy()
        try:
            for v in range(int(E("FROM", 0)), int(E("FROM", 0)) + int(E("VISITS", 24))):
                seed = zlib.crc32(name.encode()) % (1 << 20) + 6711 + 7919 * (v + 1000); p = B.Twin(name, seed, 32, 1); d = np.random.default_rng([seed, 66])
                try:
                    p.delay[:] = v % 4; out, at = W.blank(1, 256), np.arange(1); p.step(None, out, at); x = [s for _, s in p.sheets]; o = np.concatenate([np.asarray(s.order[0]) + q for s, q in zip(x, np.cumsum([0] + [s.order.shape[1] for s in x[:-1]]))]); u = np.concatenate([np.asarray(s.unit[0]) for s in x]).astype(float); perm, turned, wait = p.perm[0].copy(), p.turned[0].copy(), np.array([v % 4])
                    def home(r): y = np.zeros((*r.shape[:-1], D)); y[..., o] = r / u; return y
                    now = np.concatenate([home(p.readings()), np.zeros((1, P.CAME))], 1); last, did, clock, dt, sheet, hold, lead, sway = now, np.zeros((1, 6, J)), np.zeros(1), 1., B.Still(J, 1, laws, seed), P.settled(d.normal(size=J)), 0, d.normal(size=(1, J))
                    for t in range(WHEN[-1] + 1):
                        if t in WHEN:
                            x = sheet.some(np.array([0]), hold[None])[0]; raw, ticks = p._moves(np.repeat(x[:, None, None], 16, 1).astype(np.float32)); gain, cost, over, done, shown = p.engine.futures(raw, ticks)
                            sees = np.concatenate([s.units(np.concatenate([np.asarray(W.reach(shown, q))[:, -len(ticks):].reshape(16, 16, 1, -1) for q in way], -1)) for way, s in p.sheets], -1)[:, :, 0]; g = np.nan_to_num(np.asarray(gain, float)[..., 0]) + weigh[1] * np.nan_to_num(np.asarray(cost, float)[..., 0]); over = np.asarray(over)[..., 0].astype(bool); ok = np.asarray(done)[:, 0] & np.isfinite(sees).all((1, 2))
                            y = np.where(ok, (g * np.where(np.cumsum(over, 1) - over > 0, .3, 1.) * P.FADE_ ** (np.cumsum(ticks) - ticks)).sum(1), -np.inf); sheet.heard(np.array([0]), np.arange(16)[None], y[:, None]); best = int(y.argmax()) if np.ptp(y[np.isfinite(y)]) > 1e-9 else int(d.integers(16)); hold = x[best]; h = np.zeros((16, J)); h[:, perm] = x * turned; z = home(sees.astype(float)); alive = (np.cumsum(over, 1) - over == 0) & ok[:, None]
                            m = (z * alive[..., None]).sum(0) / np.maximum(alive.sum(0), 1)[:, None]; rows.append({"x0": now[0, :D].astype(np.float32), "mean": m.astype(np.float32), "off": (np.nan_to_num(z - m) * alive[..., None]).astype(np.float32), "hands": np.rint(4 * h).astype(np.int8), "g": g.astype(np.float32), "alive": alive, "over": over, "ticks": np.asarray(ticks), "delay": v % 4, "age": t, "visit": v, "before": did[0, :4].astype(np.float32)}); lead = int(d.integers(3))
                        sway = P.sway(sway, dt, d); a = P.quarters(np.clip(net(know.feel(now, (now - last) / dt ** .5, clock, did, dt, wait)) + (.35 * sway if lead == 1 else 0), -1, 1)); do = hold if lead == 2 else a[0, perm] * turned; back = np.zeros((1, J)); back[:, perm] = do * turned; p.step(do[None].astype(np.float32), out, at); got = out["gain"][:1] + weigh[1] * out["cost"][:1]; ticks = float(out["dt"][0]); new = (out["ended"][:1] | out["cut"][:1]).astype(bool)
                        did = np.concatenate([back[:, None], did[:, :-1]], 1); came = P.tasted(now[:, D:], got / k["unit"], ticks, new); y = np.concatenate([home(p.readings()), came], 1); last = np.where(new[:, None], y, now); now, dt, clock = y, ticks, clock + ticks / know.beat; did[new, 1:] = 0
                finally: p.close()
            pickle.dump({"name": name, "D": D, "J": J, "looks": rows}, open(out_, "wb")); print(f"{name}: {len(rows)} looks, {time.time() - t0:.0f} s", flush=True)
        except Exception as e: print(name, "broke", repr(e)[:300], flush=True)
        finally: os.remove(out_ + ".busy")
