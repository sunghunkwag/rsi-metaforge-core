"""Visits of the life without a mind, in the very pack of the new program (next56): today's tries (two times eight held hands every eight moments, the best is held), alone and with the one practised hand beside them (Pack.lead). Same wires, same dice.
argv: PROGRAM NET.pkl OUTDIR NAMES.. ; env VISITS=2 FROM=0 LONGV=512 NICE WAYS="quick guided" ; OUTDIR/NAME.pkl, OUTDIR/visits.txt; several side by side, each takes what nobody has taken; QUICK=DIR: today's way is read from there if it was lived with the same visits"""
import os, sys, pickle, zlib, time
S = "/tmp/claude-0/s/727497978870/scratchpad/"
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("968"); program, netpath, outdir, names = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]; sys.path.insert(0, program); sys.dont_write_bytecode = True
    import numpy as np
    from studies.liquid_mind import bodies as B, craft as K, forks, practice as P, worlds as W
    forks.Brood.here = forks.Brood(); T, C, weigh, first, many = int(E("LONGV", 512)), 4, (1., -1.27), int(E("FROM", 0)), int(E("VISITS", 2)); laws = pickle.load(open(S + "spine/laws4344.pkl", "rb")); known = pickle.load(open(netpath, "rb")); craft = K.Craft(known["net"]); FADE = np.exp(-1 / 100)
    def teacher(name):
        """The practised hand of this body alone, with its judge: it is told its wires."""
        f = next((q for q in (f"{x}/{name.replace('/', '_')}.pkl" for x in E("TEACH", S + "master/judged:" + S + "master/new").split(":")) if os.path.exists(q)), "nobody")
        if not os.path.exists(f): return None
        k = pickle.load(open(f, "rb")); know = P.Hand(len(k["know"]["mean"]) - P.CAME, len(k["loud"]), np.random.default_rng(0), k["know"]); w, j = ({n: np.array(x) for n, x in k[i].items()} for i in ("hand", "judge")); a, b, c = "abc" if "a.weight" in j else "024"; silu = lambda x: x / (1 + np.exp(-np.clip(x, -60, 60)))
        three = lambda x, w, a, b, c: silu(silu(x @ w[a + ".weight"].T + w[a + ".bias"]) @ w[b + ".weight"].T + w[b + ".bias"]) @ w[c + ".weight"].T + w[c + ".bias"]; return know, lambda x: np.tanh(three(x, w, "a", "b", "c")).astype(float), lambda x: three(x, j, a, b, c)[:, 0].astype(float), k["unit"]
    def watch(p, name, way, off):
        """From now on the guide of this pack is watched, or led by its teacher."""
        g, t = p.guide, teacher(name); x = [s for _, s in p.sheets]; o = np.concatenate([np.asarray(s.order[0]) + q for s, q in zip(x, np.cumsum([0] + [s.order.shape[1] for s in x[:-1]]))]); u = np.concatenate([np.asarray(s.unit[0]) for s in x]).astype(float); perm, turned, wait = p.perm[0].copy(), p.turned[0].copy(), np.full(C, int(p.delay[0]))
        def home(r): y = np.zeros(r.shape); y[..., o] = r / u; return y
        def back(a): y = np.zeros(a.shape); y[..., perm] = a * turned; return y
        does, worth, moves = g.does, g.worth, g.moves
        def says():
            know, hand, judge, unit = t; now, was = (np.concatenate([home(q), c / unit], 1) for q, c in ((g.x, g.came), (g.was, g.before))); did = back(np.concatenate([g.did, np.repeat(g.did[:, -1:], 6 - g.did.shape[1], 1)], 1)); f = know.feel(now, (now - was) / g.dt ** .5, g.clock, did, g.dt, wait); return hand(f)[:, perm] * turned, judge(f) * unit
        g.before = g.came.copy(); see = g.see
        def seen(x, m, gain, cost, ticks, new): b = g.came.copy(); see(x, m, gain, cost, ticks, new); g.before = np.where(new[:, None], g.came, b)
        g.see = seen; follow = g.follow
        def goes(k): follow(k); g.before = np.repeat(g.before[k:k + 1], C, 0)
        g.follow = goes
        def go():
            if t is None: return moves()
            a, _ = says(); mine = does(); REC.append({"label": a.copy(), "sums": g.sums, "seen": g.seen, "dt": g.dt, "trust": float(g.trust), **{k: np.copy(getattr(g, k)) for k in ("x", "was", "did", "came", "fresh", "clock", "best", "leans", "told", "still")}}); off.append((g.seen, float(((mine[0] - a) ** 2)[1:].mean()), float(((mine[0] - a) ** 2)[0].mean())))
            return K.quarters((a if "teacher" in way else mine[0]) + np.resize(K.SWAYS, C)[:, None] * g.sway)
        faith = K.Trust()
        if "faith" in way: one = type("One", (K.Trust,), {"__float__": lambda s: 1.}); faith = g.trust = one()        # its word about places counts in full, whatever comes
        hear = g.hear
        def hears(sees, hands, gain, cost, over, done, ticks):
            hear(sees, hands, gain, cost, over, done, ticks)
            if t is None or "teacher" not in way: return
            know, _, judge, unit = t; ticks = np.asarray(ticks, float); b = np.nan_to_num(np.asarray(gain, float)) * weigh[0] + np.nan_to_num(np.asarray(cost, float)) * weigh[1]; n, late, e = len(hands), np.full(len(hands), g.came[0, 1]), np.concatenate([[0], np.cumsum(ticks)])
            for q in range(8): late = (f := np.exp(-ticks[q] / K.LATELY)) * late + (1 - f) * b[:, q] / ticks[q]
            x, y = (home(np.nan_to_num(np.asarray(sees[:, q], float))) for q in (7, 6)); c = np.stack([b[:, 7] / ticks[7], late], 1) / unit
            v = judge(know.feel(np.concatenate([x, c], 1), np.concatenate([x - y, np.zeros((n, 2))], 1) / ticks[7] ** .5, np.full(n, g.clock[0] + e[8] / K.BEAT), np.repeat(back(np.asarray(hands, float))[:, None], 6, 1), float(ticks[7]), np.full(n, wait[0]))) * unit
            faith.hear(v, (b[:, 8:] * K.KEEPS ** (e[8:-1] - e[8])).sum(1), e[-1] - e[8], np.asarray(done, bool) & np.isfinite(sees).all((1, 2)) & ~np.asarray(over, bool)[:, :8].any(1))
        g.hear = hears; g.moves = go; g.worth = (lambda: np.zeros(C)) if "blind" in way else (lambda: float(faith) * says()[1]) if "teacher" in way and t is not None else worth; g.faith = lambda: float(faith if "teacher" in way else g.trust)
    def visit(name, v, way):
        off, lived = [], [0, 0]; seed = zlib.crc32(name.encode()) % (1 << 20) + 6711 + 7919 * v; p = W.Pack(name, C, C, seed, 256); G, led, _ = np.zeros((T, 2)), np.zeros(T), 0.
        try:
            out, at, J, d = W.blank(C, 256), np.arange(C), p.joints, np.random.default_rng([seed, 5]); can = p.lead(craft, weigh) if way != "quick" else None
            if can is False: return None
            assert "won" in out
            if way != "quick": watch(p, name, way, off)
            p.step(None, out, at); sheet, hold, stands = B.Still(J, 1, laws, seed), P.settled(d.normal(size=J)), None
            gap, due, at_, MOST_ = 8, 0, 0, int(E("MOSTGAP", 64))
            for t in range(T):
                if t % 8 == 0:
                    lived[0] += 8 * (C if way != "quick" and t else 1)
                    if "seldom" in way and t:
                        won = bool(out["won"][0])
                        if not won: gap, due = 8, t
                        elif at_ == t - 8: gap = min(2 * gap, MOST_); due = at_ + gap
                    else: due = t
                if t % 8 == 0 and t >= due:
                    at_ = t; lived[0] += 256; lived[1] += 1
                    if E("STANDS") and stands is not None and way != "quick": sheet.now[:] = -1
                    x = sheet.some(np.array([0]), (hold if stands is None or way == "quick" or not E("STANDS") else stands)[None])[0]; hands = np.stack([x[:8], x[8:], x[:8], x[:8]], 1).astype(np.float32); gain, cost, over, done, ticks, *_ = p.futures(hands, 16, False, 2)
                    g = np.concatenate([np.nan_to_num(gain[:, :, b]) * weigh[0] + np.nan_to_num(cost[:, :, b]) * weigh[1] for b in range(2)]); ov = np.concatenate([over[:, :, b] for b in range(2)]).astype(bool); ok = np.concatenate([done[:, 0], done[:, 1]])
                    y = (g * np.where(np.cumsum(ov, 1) - ov > 0, .3, 1.) * FADE ** (np.cumsum(ticks) - ticks)).sum(1); y = np.where(ok, y, -np.inf); sheet.heard(np.array([0]), np.arange(16)[None], y[:, None]); hold = x[int(y.argmax())] if ok.any() and np.ptp(y[ok]) > 1e-9 else x[int(d.integers(16))]
                p.step(np.repeat(hold[None], C, 0).astype(np.float32), out, at); G[t] = out["gain"][0], out["cost"][0]; led[t] = out["lent"][0] or out["taken"][0]; stands = (out["led"][0, :J].astype(float) - 4) / 4 if out["led"][0, 0] < 255 else hold
            kept = p.guide.faith() if way != "quick" else 0.
        finally: p.close()
        return G, led, off, lived, kept
    REC, every = [], {}
    for name in names:
        for v in range(first, first + many):
            for way in E("WAYS", "seldom teacherseldom").split(): REC = []; got = visit(name, v, way); every[name, v, way] = (REC, got); print(name, v, way, "brings", round(float((got[0] @ weigh).mean()), 2), "looks", got[3][1], flush=True)
    pickle.dump(every, open(outdir, "wb"), 5); sys.exit()
    for name in names:
        f = f"{outdir}/{name.replace('/', '_')}"
        if os.path.exists(outdir + "/stop"): break
        try: os.mkdir(f"{f}.{first}.taken")
        except FileExistsError: continue
        try:
            got, t0 = {}, time.time(); q = E("QUICK") and f"{E('QUICK')}/{name.replace('/', '_')}.{first}.pkl"; old = pickle.load(open(q, "rb"))["got"] if q and os.path.exists(q) else {}
            for v in range(first, first + many):
                for way in E("WAYS", "quick guided").split(): got[way, v] = old[way, v] if way == "quick" and (way, v) in old else visit(name, v, way)
            if any(x is None for x in got.values()): print(name, "cannot be guided", flush=True); continue
            pickle.dump({"name": name, "got": got, "lessons": known["lessons"], "s": time.time() - t0}, open(f"{f}.{first}.pkl", "wb")); w = np.array([1, -1.27]); r = {way: np.stack([(got[a, v][0] @ w).reshape(-1, 64).sum(1) for a, v in got if a == way]) for way in E("WAYS", "quick guided").split()}; s = np.concatenate([x.ravel() for x in r.values()]).std() + 1e-9
            line = f"{name}: " + " | ".join(f"{way} {' '.join(f'{y / 64:.4g}' for y in x.mean(1))}" for way, x in r.items()) + "".join(f" | {way} {(r[way].mean() - r['quick'].mean()) / s:+.2f}, led {np.mean([x[1].mean() for (a, _), x in got.items() if a == way]):.2f}, off {np.mean([q[1] for (a, _), x in got.items() if a == way for q in x[2]] or [np.nan]):.3f}, moments {np.mean([x[3][0] for (a, _), x in got.items() if a == way]) / np.mean([x[3][0] for (a, _), x in got.items() if a == 'quick']):.2f} ({np.mean([x[3][1] for (a, _), x in got.items() if a == way]):.0f} looks), believed {np.mean([x[4] for (a, _), x in got.items() if a == way]):.2f}" for way in r if way != "quick" and "quick" in r) + f" | {time.time() - t0:.0f} s, {known['lessons']} lessons"
            print(line, flush=True); open(outdir + "/visits.txt", "a").write(line + "\n")
        except Exception as e: print(name, "broke", repr(e)[:300], flush=True)
