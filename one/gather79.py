"""Visits of the life without a mind, led by the one hand of now beside the tries, as it will be led in the life; everything it has heard and seen there is put down for its lessons, with its teacher's word for every moment: what every look has shown (OUTDIR/looks/NAME.pkl) and what every copy has lived (OUTDIR/near/NAME.pkl.*, four rows a visit).
So the hand learns from where it comes to by itself, out of what it has heard there by itself. In the order and the units of home. argv: PROGRAM NET.pkl (read anew before every visit) OUTDIR TEACHER.pkl.. ; env VISITS=8 FROM=1300 LONGV=512 NICE ; several side by side, each takes what nobody has taken"""
import os, sys, pickle, zlib, time
S = "/tmp/claude-0/s/727497978870/scratchpad/"
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("968"); program, netpath, outdir, files = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]; sys.path.insert(0, program); sys.dont_write_bytecode = True
    import numpy as np
    from studies.liquid_mind import bodies as B, craft as K, forks, practice as P, worlds as W
    forks.Brood.here = forks.Brood(); T, C, weigh, first, many = int(E("LONGV", 512)), 4, (1., -1.27), int(E("FROM", 1300)), int(E("VISITS", 8)); laws = pickle.load(open(S + "spine/laws4344.pkl", "rb")); [os.makedirs(outdir + x, exist_ok=True) for x in ("/looks", "/near", "/took")]; sys.path.insert(1, S + "one"); import hand67 as h, ways76 as way_; FADE = np.exp(-1 / 100)
    def teacher(name):
        """The practised hand of this body alone, with its judge: it is told its wires."""
        f = next((q for q in (f"{x}/{name.replace('/', '_')}.pkl" for x in E("TEACH", S + "master/judged:" + S + "master/new").split(":")) if os.path.exists(q)), "nobody")
        if not os.path.exists(f): return None
        k = pickle.load(open(f, "rb")); know = P.Hand(len(k["know"]["mean"]) - P.CAME, len(k["loud"]), np.random.default_rng(0), k["know"]); w, j = ({n: np.array(x) for n, x in k[i].items()} for i in ("hand", "judge")); a, b, c = "abc" if "a.weight" in j else "024"; silu = lambda x: x / (1 + np.exp(-np.clip(x, -60, 60)))
        three = lambda x, w, a, b, c: silu(silu(x @ w[a + ".weight"].T + w[a + ".bias"]) @ w[b + ".weight"].T + w[b + ".bias"]) @ w[c + ".weight"].T + w[c + ".bias"]; return know, lambda x: np.tanh(three(x, w, "a", "b", "c")).astype(float), lambda x: three(x, j, a, b, c)[:, 0].astype(float), k["unit"]
    def spread(name):
        """How far the words about places lie apart in this body: read from what was put down before"""
        for q in ("r77/near", "r76/near", "k3/store"):
            f = f"{S}one/{q}/{name.replace('/', '_')}.pkl"
            if os.path.exists(f + ".size") and os.path.exists(f + ".n"): D, J, much = map(int, open(f + ".size").read().split()); st = h.Lived(f, D, J, much); full = st.full(); return float(np.array(st.m[np.linspace(0, full - 1, min(full, 24)).astype(int)])[:, :, 7].std()) if full else None
    def watch(p, name, way, off, rows, line):
        """From now on the guide of this pack is watched, or led by its teacher."""
        g, t, ways = p.guide, teacher(name), way_.ways(name.replace('/', '_') + '.pkl'); x = [s for _, s in p.sheets]; o = np.concatenate([np.asarray(s.order[0]) + q for s, q in zip(x, np.cumsum([0] + [s.order.shape[1] for s in x[:-1]]))]); u = np.concatenate([np.asarray(s.unit[0]) for s in x]).astype(float); perm, turned, wait = p.perm[0].copy(), p.turned[0].copy(), np.full(C, int(p.delay[0]))
        def home(r): y = np.zeros(r.shape); y[..., o] = r / u; return y
        def back(a): y = np.zeros(a.shape); y[..., perm] = a * turned; return y
        does, worth, moves = g.does, g.worth, g.moves
        def says():
            know, hand, judge, unit = t; each, now_, was_, did_ = [], home(g.x), home(g.was), back(np.concatenate([g.did, np.repeat(g.did[:, -1:], 6 - g.did.shape[1], 1)], 1))
            for w in ways: x_, w_, d_ = way_.seen(w, now_, was_, did_); now, was = np.concatenate([x_, g.came / unit], 1), np.concatenate([w_, g.before / unit], 1); f = know.feel(now, (now - was) / g.dt ** .5, g.clock, d_, g.dt, wait); each.append((way_.done(w, hand(f)), judge(f)))
            now = each[0][1].std(); g.wide = getattr(g, 'wide', None) or spread(name) or now; a, v, _ = way_.best(each, did_[:, 0], g.wide); return a[:, perm] * turned, v * unit
        g.before = g.came.copy(); see = g.see
        def seen(x, m, gain, cost, ticks, new): b = g.came.copy(); see(x, m, gain, cost, ticks, new); g.before = np.where(new[:, None], g.came, b)
        g.see = seen; follow = g.follow
        def goes(k): follow(k); g.before = np.repeat(g.before[k:k + 1], C, 0)
        g.follow = goes
        def go():
            if t is None: return moves()
            a, V = says(); mine = does(); off.append(float(((mine[0] - a) ** 2).mean())); line.append((np.concatenate([home(g.x), home(g.was)], 1), np.stack([np.full(C, g.dt), g.clock, g.came[:, 0], g.came[:, 1], g.fresh, g.told[:, 0], g.told[:, 1], V * (1 - P.FADE_)], 1), np.concatenate([back(g.did), back(g.best[:, None]), back(g.leans[:, None])], 1), back(a)))
            return K.quarters((a if "teacher" in way else mine[0]) + np.resize(K.SWAYS, C)[:, None] * g.sway)
        faith = K.Trust()
        if "faith" in way: one = type("One", (K.Trust,), {"__float__": lambda s: 1.}); faith = g.trust = one()        # its word about places counts in full, whatever comes
        hear = g.hear
        def hears(sees, hands, gain, cost, over, done, ticks):
            x0 = home(g.x[0]); z = home(np.nan_to_num(np.asarray(sees, float))); ov = np.asarray(over, bool); ok = np.asarray(done, bool) & np.isfinite(sees).all((1, 2)); alive = (np.cumsum(ov, 1) - ov == 0) & ok[:, None]; m = (z * alive[..., None]).sum(0) / np.maximum(alive.sum(0), 1)[:, None]
            rows.append({"x0": x0.astype(np.float32), "mean": m.astype(np.float32), "off": ((z - m) * alive[..., None]).astype(np.float32), "hands": np.rint(4 * back(np.asarray(hands, float))).astype(np.int8), "g": (np.nan_to_num(np.asarray(gain, float)) * weigh[0] + np.nan_to_num(np.asarray(cost, float)) * weigh[1]).astype(np.float32), "alive": alive, "over": ov, "ticks": np.asarray(ticks), "delay": int(p.delay[0]), "age": len(line), "visit": 0})
            hear(sees, hands, gain, cost, over, done, ticks)
            if t is None or "teacher" not in way: return
            know, _, judge, unit = t; ticks = np.asarray(ticks, float); b = np.nan_to_num(np.asarray(gain, float)) * weigh[0] + np.nan_to_num(np.asarray(cost, float)) * weigh[1]; n, late, e = len(hands), np.full(len(hands), g.came[0, 1]), np.concatenate([[0], np.cumsum(ticks)])
            for q in range(8): late = (f := np.exp(-ticks[q] / K.LATELY)) * late + (1 - f) * b[:, q] / ticks[q]
            x, y = (home(np.nan_to_num(np.asarray(sees[:, q], float))) for q in (7, 6)); c = np.stack([b[:, 7] / ticks[7], late], 1) / unit
            v = judge(know.feel(np.concatenate([x, c], 1), np.concatenate([x - y, np.zeros((n, 2))], 1) / ticks[7] ** .5, np.full(n, g.clock[0] + e[8] / K.BEAT), np.repeat(back(np.asarray(hands, float))[:, None], 6, 1), float(ticks[7]), np.full(n, wait[0]))) * unit
            faith.hear(v, (b[:, 8:] * K.KEEPS ** (e[8:-1] - e[8])).sum(1), e[-1] - e[8], np.asarray(done, bool) & np.isfinite(sees).all((1, 2)) & ~np.asarray(over, bool)[:, :8].any(1))
        g.hear = hears; g.moves = go; g.worth = (lambda: np.zeros(C)) if "blind" in way else (lambda: float(faith) * says()[1]) if "teacher" in way and t is not None else worth; g.faith = lambda: float(faith if "teacher" in way else g.trust)
    def visit(name, v, way, craft):
        off, lived, rows, line = [], [0, 0], [], []; seed = zlib.crc32(name.encode()) % (1 << 20) + 6711 + 7919 * v; p = W.Pack(name, C, C, seed, 256); G, led, _ = np.zeros((T, 2)), np.zeros(T), 0.
        try:
            out, at, J, d = W.blank(C, 256), np.arange(C), p.joints, np.random.default_rng([seed, 5]); can = p.lead(craft, weigh) if way != "quick" else None
            if can is False: return None
            assert "won" in out
            if way != "quick": watch(p, name, way, off, rows, line)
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
        return G, led, off, lived, kept, rows, line
    for path in files:
        k = pickle.load(open(path, "rb")); name = k["name"]; f_ = name.replace("/", "_") + ".pkl"; out_, MUCH = f"{outdir}/looks/{f_}", int(E("KEPT", 96))
        if os.path.exists(outdir + "/stop"): break
        try: os.mkdir(f"{outdir}/took/{f_}.{first}")        # done or taken
        except FileExistsError: continue
        looks, near, t0, told, brought = [], [], time.time(), [], {}
        try:
            for v in range(first, first + many):
                if os.path.exists(outdir + "/stop"): break
                known = pickle.load(open(netpath, "rb")); got = visit(name, v, "seldom", K.Craft(known["net"]))
                if got is None: print(name, "cannot be guided", flush=True); break
                G, led, off, lived, _, rows, line = got
                brought[v] = (G, lived, known["lessons"])                                        # beside today's way in the same visit it tells whether the hand may lead here (prove77.py)
                if len(line) < T: print(name, v, "only", len(line), "moments", flush=True); continue
                looks += [dict(r, visit=v) for r in rows if r["age"] < T]; near.append((v, rows[0]["delay"], *(np.stack([x[q] for x in line[:T]], 1).astype(np.float32) for q in range(4)))); told.append((led.mean(), np.mean(off), lived[1]))
            os.makedirs(outdir + "/gains", exist_ok=True); pickle.dump(brought, open(f"{outdir}/gains/{f_[:-4]}.{first}.pkl", "wb"))
            if near:
                D, J = near[0][2].shape[2] // 2, near[0][4].shape[3]; st = h.Lived(f"{outdir}/near/{f_}", D, J, MUCH); vs = f"{outdir}/near/{f_}.v.npy"; ids = np.load(vs) if os.path.exists(vs) else np.full(MUCH, -1)
                for v, delay, X, M, Q, L in near:
                    at = int(open(st.path + ".n").read()) if os.path.exists(st.path + ".n") else 0; ids[(at + np.arange(C)) % MUCH] = v; st.put(X[..., :D], X[..., D:], M, Q, np.full(C, delay), L)
                np.save(vs + ".tmp.npy", ids); os.replace(vs + ".tmp.npy", vs); open(f"{outdir}/near/{f_}.size", "w").write(f"{D} {J} {MUCH}"); keep = set(ids.tolist())
                if os.path.exists(out_): looks = [r for r in pickle.load(open(out_, "rb"))["looks"] if r["visit"] in keep] + looks
                pickle.dump({"name": name, "D": D, "J": J, "looks": looks}, open(out_ + ".new", "wb")); os.replace(out_ + ".new", out_)
            line = f"{name}: {len(near)} visits from {first}, {len(looks)} looks, {time.time() - t0:.0f} s, {known['lessons']} lessons" + ("" if E("BLIND") else f" | led {np.mean([x[0] for x in told]):.2f}, off {np.mean([x[1] for x in told]):.3f}, looks a visit {np.mean([x[2] for x in told]):.0f}"); print(line, flush=True); open(outdir + "/log.txt", "a").write(line + "\n")
        except Exception as e: print(name, "broke", repr(e)[:300], flush=True)
