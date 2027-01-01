"""Which ways should the copies go that run ahead beside what was found by trying? All of them from the very same place, in visits without a mind. One pack of nine copies: 0 what was found | 1 the practised hand and what the visit has added to it (b: one number a joint) | 2, 3 that with an offset held for the eight moments |
4 the practised hand as it is | 5, 6 that, swaying by .25 and .5 (the form of now) | 7 half of it and half of what was found | 8 what was found, with an offset. All go on from the best of 0-3 ; b goes half way to the offset that won against 1.
argv: PROGRAM NET.pkl OUTDIR NAMES.. ; env VISITS FROM LONGV NICE LOUD=.25 TAKES=.5 FOLLOW=b (or now: 0, 4, 5, 6 are followed) ; OUTDIR/NAME.FROM.pkl: for every choice (moment, moments since the look, what each of them brought, what the place was said to be worth)"""
import os, sys, pickle, zlib, time
S = "/tmp/claude-0/s/727497978870/scratchpad/"
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("968"); program, netpath, outdir, names = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]; sys.path.insert(0, program); sys.dont_write_bytecode = True
    import numpy as np
    from studies.liquid_mind import bodies as B, craft as K, forks, practice as P, worlds as W
    forks.Brood.here = forks.Brood(); T, C, weigh, first, many, LOUD, TAKES = int(E("LONGV", 512)), 9, (1., -1.27), int(E("FROM", 0)), int(E("VISITS", 2)), float(E("LOUD", .25)), float(E("TAKES", .5)); laws = pickle.load(open(S + "spine/laws4344.pkl", "rb")); known = pickle.load(open(netpath, "rb")); craft = K.Craft(known["net"]); os.makedirs(outdir, exist_ok=True); FADE = np.exp(-1 / 100); FOLLOW = np.array([0, 1, 2, 3] if E("FOLLOW", "b") == "b" else [0, 4, 5, 6])
    def visit(name, v):
        lived = [0, 0]; seed = zlib.crc32(name.encode()) % (1 << 20) + 6711 + 7919 * v; p = W.Pack(name, C, C, seed, 256); G, led, kept = np.zeros((T, 2)), np.zeros(T), []
        try:
            out, at, J, d = W.blank(C, 256), np.arange(C), p.joints, np.random.default_rng([seed, 5]); can = p.lead(craft, weigh)
            if not can: return None
            g = p.guide; e = np.random.default_rng([seed, 87]); s = type("Now", (), {})(); s.b, s.e, s.found, s.brought, s.left, s.t, s.look = np.zeros(J), e.normal(size=(3, J)), np.zeros(J), np.zeros(C), 1., 0, 0; see, follow, worth = g.see, g.follow, g.worth
            def moves():
                a = g.does()[0].astype(float); q = a.copy(); q[1:4] += s.b; q[2] += LOUD * s.e[0]; q[3] += LOUD * s.e[1]; q[5] += .25 * g.sway[5]; q[6] += .5 * g.sway[6]; q[7] = (a[7] + s.found) / 2; q[8] = s.found + LOUD * s.e[2]; return K.quarters(q)
            def seen(x, m, gain, cost, ticks, new): s.brought, s.left = s.brought + s.left * (gain * g.weigh[0] + cost * g.weigh[1]), s.left * K.KEEPS ** ticks; see(x, m, gain, cost, ticks, new)
            def says():
                w = worth(); good = s.brought + s.left * w; kept.append((s.t, s.t - s.look, s.brought.copy(), (s.left * w).copy(), float(g.trust), s.b.copy())); out_ = np.full(C, -1e12); out_[FOLLOW] = w[FOLLOW]
                i = 1 + int(good[1:4].argmax()); s.b = np.clip(s.b + TAKES * LOUD * s.e[i - 2], -1, 1) if i > 1 and np.ptp(good[1:4]) > 1e-9 else s.b; s.e, s.brought, s.left = e.normal(size=(3, J)), np.zeros(C), 1.; return out_
            g.moves, g.see, g.worth = moves, seen, says; hear = g.hear
            def hears(*q): g.worth = worth; hear(*q); g.worth = says
            g.hear = hears; p.step(None, out, at); sheet, hold = B.Still(J, 1, laws, seed), P.settled(d.normal(size=J)); gap, due, at_ = 8, 0, 0
            for t in range(T):
                if t % 8 == 0:
                    won = bool(len(kept) and (lambda x: np.ptp(x[FOLLOW]) > 1e-9 and x[FOLLOW[1]] >= x[0] - 1e-9)(kept[-1][2] + kept[-1][3])) if t else False
                    if t:
                        if not won: gap, due = 8, t
                        elif at_ == t - 8: gap = min(2 * gap, 64); due = at_ + gap
                    if t >= due:
                        at_ = t; lived[1] += 1; x = sheet.some(np.array([0]), hold[None])[0]; hands = np.stack([x[:8], x[8:], *[x[:8]] * (C - 2)], 1).astype(np.float32); gain, cost, over, done, ticks, *_ = p.futures(hands, 16, False, 2)
                        q = np.concatenate([np.nan_to_num(gain[:, :, b]) * weigh[0] + np.nan_to_num(cost[:, :, b]) * weigh[1] for b in range(2)]); ov = np.concatenate([over[:, :, b] for b in range(2)]).astype(bool); ok = np.concatenate([done[:, 0], done[:, 1]])
                        y = (q * np.where(np.cumsum(ov, 1) - ov > 0, .3, 1.) * FADE ** (np.cumsum(ticks) - ticks)).sum(1); y = np.where(ok, y, -np.inf); sheet.heard(np.array([0]), np.arange(16)[None], y[:, None]); hold = x[int(y.argmax())] if ok.any() and np.ptp(y[ok]) > 1e-9 else x[int(d.integers(16))]; s.look = t
                s.found, s.t = hold, t; p.step(np.repeat(hold[None], C, 0).astype(np.float32), out, at); G[t] = out["gain"][0], out["cost"][0]; led[t] = out["lent"][0] or out["taken"][0]
        finally: p.close()
        return G, led, lived, kept
    for name in names:
        f = f"{outdir}/{name.replace('/', '_')}.{first}"
        if os.path.exists(outdir + "/stop"): break
        try: os.mkdir(f + ".taken")
        except FileExistsError: continue
        try:
            t0 = time.time(); got = {v: visit(name, v) for v in range(first, first + many)}; pickle.dump({"name": name, "got": got, "lessons": known["lessons"]}, open(f + ".pkl", "wb")); ok = [x for x in got.values() if x]
            if not ok: print(name, "cannot be led", flush=True); continue
            a = np.concatenate([np.stack([k[2] + k[3] for k in x[3]]) for x in ok]); u = a[:, 0].std() + 1e-12; print(f"{name}: {time.time() - t0:.0f} s, {np.mean([x[2][1] for x in ok]):.0f} looks a visit | beside what was found, in its spreads: {' '.join(f'{x:+.2f}' for x in ((a - a[:, :1]) / u).mean(0)[1:])} | best of 0-3 {((a[:, :4].max(1) - a[:, 0]) / u).mean():+.2f}, of now {((a[:, [0, 4, 5, 6]].max(1) - a[:, 0]) / u).mean():+.2f}, of 0 4 5 7 {((a[:, [0, 4, 5, 7]].max(1) - a[:, 0]) / u).mean():+.2f}", flush=True)
        except Exception as ex: print(name, "broke:", repr(ex)[:300], flush=True); import traceback; traceback.print_exc()
