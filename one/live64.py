"""Lives visits of the bodies of a list, one body after the other, always the one that has been lived least, with the one hand of now, and puts down what the visits showed. argv: PROGRAM DIR ; DIR/bodies.txt: a teacher's file a line, with " left" behind it if the body is only asked and never taught; env NICE WORLDS=64 LAWS=4 KEPT=128"""
import os, sys, time, pickle, zlib, json
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("965"); program, at = sys.argv[1:3]; sys.path[:0] = [program, "/tmp/claude-0/s/727497978870/scratchpad/one"]; sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn.functional as F
    from studies.liquid_mind import practice as P, forks
    import hand64 as h
    forks.Brood.here = forks.Brood(); torch.set_num_threads(1); d, N, LAWS, T = np.random.default_rng([64, os.getpid(), int(time.time())]), int(E("WORLDS", 64)), int(E("LAWS", 4)), h.VISIT; [os.makedirs(at + x, exist_ok=True) for x in ("/store", "/took")]; root = lambda f: zlib.crc32(os.path.basename(f).encode()) % (1 << 20)
    while not os.path.exists(at + "/stop"):
        rows = [l.split() for l in open(at + "/bodies.txt") if l.strip()]; count = {}
        for l in open(at + "/lives.txt") if os.path.exists(at + "/lives.txt") else []: r = json.loads(l); count[r["f"]] = count.get(r["f"], 0) + 1
        got = None
        for f, *left in sorted(rows, key=lambda r: (count.get(r[0], 0.) * (2 if len(r) > 1 else 1), d.random())):
            try: os.mkdir(at + "/took/" + os.path.basename(f)); got = f; break
            except FileExistsError: continue
        if got is None: time.sleep(5); continue
        try:
            f, k, net = got, int(1000 * time.time()) % (1 << 30), None; lessons = 0
            if os.path.exists(at + "/net.pkl"): known = pickle.load(open(at + "/net.pkl", "rb")); net = h.One(); net.load_state_dict({n: torch.from_numpy(v) for n, v in known["net"].items()}); lessons = known["lessons"]
            t0 = time.time(); q = pickle.load(open(f, "rb")); w = {n: torch.from_numpy(np.array(v)) for n, v in q["hand"].items()}; g = P.Ground(q["name"], N, LAWS, root(f) + k % 100003); n, J, D = g.n, g.joints, g.x.shape[1]; hand, unit = P.Hand(D, J, np.random.default_rng(0), q["know"]), q["unit"]
            lead = d.choice(4, n, p=(.55, .15, .2, .1)); lead = np.where((lead == 0) & (net is None), 2, lead); one, sense = h.Acts(net, n, D, J, k), h.Sense(n, D); x = last = np.concatenate([g.x, np.zeros((n, P.CAME))], 1); did, luck, wait, clock, dt, fresh, sway = np.zeros((n, 6, J)), np.zeros((n, 4, J)), d.choice(P.WAITS, n, p=P.WAIT), d.random(n), 1., np.zeros(n), d.normal(size=(n, J))
            r, off, parts, more_, stats_ = np.zeros((T, n), np.float32), np.zeros(T), [np.zeros((n, T, m), np.float32) for m in (D, D, D, 4 * J, 4 * J, J)], np.zeros((n, T, h.MORE), np.float16), np.zeros((n, len(h.AGES), D, h.STAT), np.float16)
            for t in range(T):
                with torch.no_grad(): y = torch.from_numpy(hand.feel(x, (x - last) / dt ** .5, clock, did, dt, wait)); b = torch.tanh(F.linear(F.silu(F.linear(F.silu(F.linear(y, w["a.weight"], w["a.bias"])), w["b.weight"], w["b.bias"])), w["c.weight"], w["c.bias"])).numpy().astype(float)
                z, ch, u, more, stats = sense.see(x[:, :D], last[:, :D], dt, clock, x[:, D:], fresh); a = one.moves(z, ch, u, more, stats, did[:, :4], luck) if net is not None else b; off[t] = ((a - b) ** 2)[lead == 0].mean() if (lead == 0).any() else np.nan; sway = P.sway(sway, dt, d)
                for p, v in zip(parts, (z, ch, u, did[:, :4].reshape(n, -1), luck.reshape(n, -1), b)): p[:, t] = v
                more_[:, t] = more
                if t in h.AGES: stats_[:, h.AGES.index(t)] = stats
                own = np.where((lead > 0)[:, None], b, a); loud = np.where(lead == 1, 0, np.maximum(one.sways(t), .1))[:, None]; do = P.quarters(np.where((lead == 3)[:, None], P.settled(sway), own + loud * d.normal(size=own.shape))); did = np.concatenate([do[:, None], did[:, :-1]], 1); luck = np.concatenate([(do - own)[:, None], luck[:, :-1]], 1)
                ticks, gain, cost, over, cut = g.step(did[np.arange(n), wait].astype(np.float32)); got_ = gain * h.weigh[0] + cost * h.weigh[1]; new = g.anew; came = P.tasted(x[:, D:], got_ / unit, ticks, new); now = np.concatenate([g.x, came], 1); last = np.where(new[:, None], now, x); x, dt, clock, fresh = now, float(ticks), clock + ticks / hand.beat, new.astype(float); did[new, 1:] = 0; luck[new, 1:] = 0; r[t] = got_
            g.close(); cut = [0, 32, 64, 128, 256, T]; line = {"f": f, "k": k, "lessons": lessons, "s": time.time() - t0, "left": bool(left), "off": [float(off[i:j].mean()) for i, j in zip(cut, cut[1:])]}
            for who, name in enumerate(("one", "home", "loud", "blind")):
                i = lead == who
                if i.any(): line[name] = [float(r[a:b][:, i].mean()) for a, b in zip(cut, cut[1:])]; line[name + "_"] = [float(r[128:][:, i].mean(0).std()), int(i.sum())]
            if not left: h.Kept(at + "/store/" + os.path.basename(f), D, J, int(E("KEPT", 128))).put([p.reshape(n, T, -1) for p in parts], more_, stats_); open(at + "/store/" + os.path.basename(f) + ".size", "w").write(f"{D} {J} {int(E('KEPT', 128))}")
            with open(at + "/lives.txt", "a") as o: o.write(json.dumps(line) + "\n")
        except Exception as e:
            print(f, "broke", repr(e)[:300], flush=True)
            with open(at + "/lives.txt", "a") as o: o.write(json.dumps({"f": f, "k": 0, "lessons": 0, "broke": repr(e)[:200]}) + "\n")
        finally: os.rmdir(at + "/took/" + os.path.basename(got))
        if int(open("/proc/self/statm").read().split()[1]) * 4096 > 1.1e9: sys.stdout.flush(); os.execv(sys.executable, [sys.executable, "-u", "-W", "ignore", os.path.abspath(sys.argv[0]), *sys.argv[1:]])                       # the engines of bodies that are done with are not given back
