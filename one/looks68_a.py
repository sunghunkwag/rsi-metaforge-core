"""Looks of a body without end, out of plain pools: sixteen worlds that begin alike and are led alike stand in one and the same place, as copies do; then each of them holds a hand of its own for sixteen moments, as in a look of the life. Then all begin anew, alike again. One such row of looks is a visit: the same laws, the same delay, and the tries of today (the sheet of a visit hears what came).
argv: PROGRAM OUTDIR TEACHER.pkl.. ; env ROUNDS=4 (with other laws) LOOKS=16 (in a visit) GROUPS=8 (visits side by side, in two engines) NICE TAKEN ; writes OUTDIR/looks/NAME.pkl, in the order and the units of home, like gather67.py"""
import os, sys, pickle, zlib, time
S = "/tmp/claude-0/s/727497978870/scratchpad/"
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("972"); program, outdir, files = sys.argv[1], sys.argv[2], sys.argv[3:]; sys.path[:0] = [program, S + "one"]; sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn.functional as F
    from studies.liquid_mind import bodies as B, forks, practice as P, worlds as W
    torch.set_num_threads(1); forks.Brood.here = forks.Brood(); ROUNDS, LOOKS, GROUPS, LONG = int(E("ROUNDS", 4)), int(E("LOOKS", 16)), int(E("GROUPS", 8)), 16; laws = pickle.load(open(S + "spine/laws4344.pkl", "rb")); [os.makedirs(outdir + x, exist_ok=True) for x in ("/looks", "/took")]; weigh = (1., -1.27)
    class Alike:
        """An engine in which every sixteen worlds begin alike, and can be brought back to it."""
        def __init__(s, name, seeds, dice): s.e = W.Pool(name, np.repeat(seeds, 16).tolist(), dice, 1); s.n = s.e.n; s.said = s.e.start(); s.paths = P.numbers(s.said[0], [np.random.default_rng(0) for _ in range(s.n)]); s.began, s.gone = np.ones(s.n, int), np.zeros(s.n, bool); s.x = P.read(s.said[0], s.paths)
        def step(s, raw, ticks):
            gain, cost, over, cut, new = np.zeros(s.n), np.zeros(s.n), np.zeros(s.n, bool), np.zeros(s.n, bool), np.zeros(s.n, bool)
            for _ in range(ticks): s.began += s.gone; new |= s.gone; sight, g, c, e, u, _ = s.e.step(raw); gain, cost = gain + np.nan_to_num(g), cost + np.nan_to_num(c); over, cut, s.gone = over | (np.asarray(e) > 0), cut | (np.asarray(u) > 0), (np.asarray(e) > 0) | (np.asarray(u) > 0)
            s.x = P.read(sight, s.paths); return gain, cost, over, cut & ~over, new
        def anew(s):
            """All begin a new life, and sixteen by sixteen they begin alike: who has begun less often does it again."""
            most = np.repeat(s.began.reshape(-1, 16).max(1) + 1, 16); x = s.x.copy()
            while (s.began < most).any(): i = np.flatnonzero(s.began < most); sight = s.e.env.reset(i.astype(np.int32))[0]; x[i] = P.read(sight, s.paths)[:len(i)]; s.began[i] += 1
            s.x, s.gone = x, np.zeros(s.n, bool); return x
    for path in files:
        k = pickle.load(open(path, "rb")); name = k["name"]; f_ = name.replace("/", "_") + ".pkl"; out_ = f"{outdir}/looks/{f_}"
        try: os.mkdir(f"{outdir}/took/{f_}")
        except FileExistsError: continue
        D, J, unit = len(k["know"]["mean"]) - P.CAME, len(k["loud"]), k["unit"]; know = P.Hand(D, J, np.random.default_rng(0), k["know"]); w = {n: torch.from_numpy(np.array(v)) for n, v in k["hand"].items()}; net = lambda x: torch.tanh(F.linear(F.silu(F.linear(F.silu(F.linear(torch.from_numpy(x), w["a.weight"], w["a.bias"])), w["b.weight"], w["b.bias"])), w["c.weight"], w["c.bias"])).numpy().astype(float); rows, t0, apart, visit = [], time.time(), 0, 0; root = zlib.crc32(name.encode()) % (1 << 20)
        try:
            for r in range(ROUNDS):
                d = np.random.default_rng([root, 68, r]); es = [Alike(name, d.integers(1, 2 ** 31 - 1, GROUPS // 2), np.random.default_rng([root, 68, r, q])) for q in range(2)]; G, n = GROUPS, sum(e.n for e in es); still = [B.Still(J, 1, laws, root + 97 * r + g) for g in range(G)]; hold = P.settled(d.normal(size=(G, J))); wait = np.arange(G) % 4; way = d.permutation(G) % 4; ages = np.sort(np.r_[0, np.rint(np.exp(d.uniform(0, np.log(256), LOOKS - 1))).astype(int)]) if r % 2 == 0 else np.rint(np.exp(d.uniform(0, np.log(200), LOOKS))).astype(int)
                for look in range(LOOKS):
                    x = np.concatenate([e.x if look == 0 else e.anew() for e in es]); first = np.arange(0, n, 16); x = x[first]; now = np.concatenate([x, np.zeros((G, P.CAME))], 1); last, did, clock, dt, sway, pace = now, np.zeros((G, 6, J)), d.random(G), 1., d.normal(size=(G, J)), int(d.choice(P.PACES)); loud = d.choice([0., .2, .4], G)[:, None]
                    for t in range(int(ages[look])):        # they are led to where the hands will be tried out
                        if t % 16 == 0: lead = np.where(d.random(G) < .25, 1, 0)        # a held hand, or what the teacher does, more or less loudly
                        a = net(know.feel(now, (now - last) / dt ** .5, clock, did, dt, wait)); sway = P.sway(sway, dt, d); do = P.quarters(np.where((lead == 1)[:, None], hold, a + loud * sway)); did = np.concatenate([do[:, None], did[:, :-1]], 1); ticks = (pace if pace == 1 else 1 + int(d.poisson(pace - 1))) + (int(d.integers(1, 5)) if d.random() < .04 else 0)
                        raw = np.repeat(did[np.arange(G), wait], 16, 0).astype(np.float32); m = G // 2 * 16; got = [e.step(raw[i * m:(i + 1) * m], ticks) for i, e in enumerate(es)]; gain, cost, over, cut, new = (np.concatenate([g[j] for g in got])[first] for j in range(5)); every = np.concatenate([e.x for e in es]); apart += float((np.abs(every - np.repeat(every[first], 16, 0)).max(1) > 1e-6).mean())
                        came = P.tasted(now[:, D:], (gain * weigh[0] + cost * weigh[1]) / unit, ticks, new); y = np.concatenate([every[first], came], 1); last = np.where(new[:, None], y, now); now, dt, clock = y, float(ticks), clock + ticks / 20.; did[new, 1:] = 0
                    hands = np.stack([s.some(np.array([0]), h[None])[0] for s, h in zip(still, did[np.arange(G), 0])]); line, ticks = did.copy(), pace; z, g_, ov, al = np.zeros((G, 16, LONG, D)), np.zeros((G, 16, LONG)), np.zeros((G, 16, LONG), bool), np.ones((G, 16), bool); x0 = np.concatenate([e.x for e in es]).reshape(G, 16, D)
                    for t in range(LONG):
                        raw = np.where((t >= wait)[:, None, None], hands, np.repeat(line[np.arange(G), np.maximum(wait - t - 1, 0)][:, None], 16, 1)).reshape(n, J).astype(np.float32); m = G // 2 * 16; got = [e.step(raw[i * m:(i + 1) * m], ticks) for i, e in enumerate(es)]; gain, cost, over, cut, new = (np.concatenate([g[j] for g in got]).reshape(G, 16) for j in range(5)); z[:, :, t], g_[:, :, t], ov[:, :, t] = np.concatenate([e.x for e in es]).reshape(G, 16, D), gain * weigh[0] + cost * weigh[1], over | cut
                    for g in range(G):
                        if np.abs(x0[g] - x0[g, :1]).max() > 1e-6 * (1 + np.abs(x0[g, 0]).max()): continue        # these did not begin alike
                        alive = np.cumsum(ov[g], 1) - ov[g] == 0; m = (z[g] * alive[..., None]).sum(0) / np.maximum(alive.sum(0), 1)[:, None]; off = (z[g] - m) * alive[..., None]; y = (g_[g] * P.FADE_ ** (ticks * np.arange(LONG))[None]).sum(1); still[g].heard(np.array([0]), np.arange(16)[None], y[:, None]); hold[g] = hands[g, int(y.argmax())] if np.ptp(y) > 1e-9 else hands[g, int(d.integers(16))]
                        rows.append({"x0": x0[g, 0].astype(np.float32), "mean": m.astype(np.float32), "off": off.astype(np.float32), "hands": np.rint(4 * hands[g]).astype(np.int8), "g": g_[g].astype(np.float32), "alive": alive, "over": ov[g], "ticks": np.full(LONG, ticks), "delay": int(wait[g]), "age": int(ages[look]), "visit": visit + g})
                visit += G; [e.e.close() for e in es]
            pickle.dump({"name": name, "D": D, "J": J, "looks": rows}, open(out_ + ".tmp", "wb")); os.replace(out_ + ".tmp", out_); line = f"{name}: {len(rows)} looks of {ROUNDS * GROUPS * LOOKS} in {visit} visits, {time.time() - t0:.0f} s, apart while led {apart:.3f}"
        except Exception as e: line = f"{name} broke after {len(rows)} looks: {e!r}"[:300]
        finally: os.rmdir(f"{outdir}/took/{f_}")
        print(line, flush=True); open(outdir + "/log.txt", "a").write(line + "\n")
