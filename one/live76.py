"""Lives visits of the bodies of a list, one body after the other, always the one that has been lived least, with the one hand of now, and puts down what they showed with the teacher's word for every moment. What the hand knows of its wires comes from looks that were made in packs of the life with the same body (gather67.py).
argv: PROGRAM DIR ; DIR/bodies.txt: a teacher's file a line, " left" behind it if the body is only asked and never taught; env NICE WORLDS=64 LAWS=4 KEPT=192 LOOKS"""
import os, sys, time, pickle, zlib, json
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("965"); program, at = sys.argv[1:3]; sys.path[:0] = [program, "/tmp/claude-0/s/727497978870/scratchpad/one"]; sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn.functional as F
    from studies.liquid_mind import practice as P, forks
    import hand75 as h, shaken75 as shaken, ways76 as way_
    LOOKS = E("LOOKS", "/tmp/claude-0/s/727497978870/scratchpad/one/g67/looks"); forks.Brood.here = forks.Brood(); torch.set_num_threads(1); d, N, LAWS, T, weigh = np.random.default_rng([66, os.getpid(), int(time.time())]), int(E("WORLDS", 64)), int(E("LAWS", 4)), h.VISIT, (1., -1.27); [os.makedirs(at + x, exist_ok=True) for x in ("/store", "/took")]; root = lambda f: zlib.crc32(os.path.basename(f).encode()) % (1 << 20); looks = {}
    while not os.path.exists(at + "/stop"):
        rows, count = [l.split() for l in open(at + "/bodies.txt") if l.strip()], {}
        for l in open(at + "/lives.txt") if os.path.exists(at + "/lives.txt") else []: r = json.loads(l); count[r["f"]] = count.get(r["f"], 0) + 1
        got = None
        for f, *left in sorted(rows, key=lambda r: (count.get(r[0], 0.) * (2 if len(r) > 1 else 1), d.random())):
            if not os.path.exists(f"{LOOKS}/{os.path.basename(f)}"): continue
            try: os.mkdir(at + "/took/" + os.path.basename(f)); got = f; break
            except FileExistsError: continue
        if got is None: time.sleep(5); continue
        try:
            f, k, net, lessons = got, int(1000 * time.time()) % (1 << 30), None, 0
            if os.path.exists(at + "/net.pkl"): known = pickle.load(open(at + "/net.pkl", "rb")); net = h.One(); net.load_state_dict({n: torch.from_numpy(v) for n, v in known["net"].items()}); lessons = known["lessons"]
            if f not in looks: looks[f] = shaken.Shaken(f"{LOOKS}/{os.path.basename(f)}")
            t0 = time.time(); q = pickle.load(open(f, "rb")); w, jd = ({n: torch.from_numpy(np.array(v)) for n, v in q[i].items()} for i in ("hand", "judge")); ja, jb, jc = "abc" if "a.weight" in jd else "024"; g = P.Ground(q["name"], N, LAWS, root(f) + k % 100003); n, J, D = g.n, g.joints, g.x.shape[1]; hand, unit, ways = P.Hand(D, J, np.random.default_rng(0), q["know"]), q["unit"], way_.ways(f)
            lead = d.choice(4, n, p=(.6, .1, .2, .1)); lead = np.where((lead == 0) & (net is None), 2, lead); x = last = np.concatenate([g.x, np.zeros((n, P.CAME))], 1); did, wait, clock, dt, fresh, sway = np.zeros((n, 6, J)), d.choice(P.WAITS, n, p=P.WAIT), d.random(n), 1., np.zeros(n), d.normal(size=(n, J)); loud = np.where(lead == 1, 0, d.choice([0., .1, .2, .4], n))[:, None]
            r, off, X, M, Q, L = np.zeros((T, n), np.float32), np.zeros(T), np.zeros((n, T, 2 * D), np.float32), np.zeros((n, T, 8), np.float32), np.zeros((n, T, 5, J), np.float32), np.zeros((n, T, J), np.float32); one = h.Acts(net, n, D, J)
            for t in range(T):
                if net is not None and t in h.AGES: looks[f].places = h.Places([h.Lived(at + "/store/" + os.path.basename(f), D, J, int(E("KEPT", 192)))]) if os.path.exists(at + "/store/" + os.path.basename(f) + ".n") else None; one.sums = None; looks[f].shake(64, d); one.hear(looks[f].some(wait, np.full(n, min(1 + t // 8, 24))))
                each = []
                for way in ways:
                  sx, sl, sd = way_.seen(way, x[:, :D], last[:, :D], did); sx, sl = np.concatenate([sx, x[:, D:]], 1), np.concatenate([sl, last[:, D:]], 1)
                  with torch.no_grad(): y = torch.from_numpy(hand.feel(sx, (sx - sl) / dt ** .5, clock, sd, dt, wait)); b = torch.tanh(F.linear(F.silu(F.linear(F.silu(F.linear(y, w["a.weight"], w["a.bias"])), w["b.weight"], w["b.bias"])), w["c.weight"], w["c.bias"])).numpy().astype(float); V = F.linear(F.silu(F.linear(F.silu(F.linear(y, jd[ja + ".weight"], jd[ja + ".bias"])), jd[jb + ".weight"], jd[jb + ".bias"])), jd[jc + ".weight"], jd[jc + ".bias"])[:, 0].numpy().astype(float); each.append((way_.done(way, b), V))
                wide = each[0][1].std() if t == 0 else .98 * wide + .02 * each[0][1].std(); b, V, _ = way_.best(each, did[:, 0], wide)
                five = np.concatenate([did[:, :3], np.zeros((n, 2, J))], 1); a = one.moves(x[:, :D], last[:, :D], dt, clock, x[:, D:] * unit, fresh, five, np.zeros((n, 2)))[0] if net is not None else b; off[t] = ((a - b) ** 2)[lead == 0].mean() if (lead == 0).any() else np.nan; sway = P.sway(sway, dt, d); X[:, t], M[:, t], Q[:, t], L[:, t] = np.concatenate([x[:, :D], last[:, :D]], 1), np.stack([np.full(n, dt), clock, x[:, D] * unit, x[:, D + 1] * unit, fresh, 0 * fresh, 0 * fresh, V * unit * (1 - P.FADE_)], 1), five, b
                own = np.where((lead > 0)[:, None], b, a); do = P.quarters(np.where((lead == 3)[:, None], P.settled(sway), own + loud * sway)); did = np.concatenate([do[:, None], did[:, :-1]], 1)
                ticks, gain, cost, over, cut = g.step(did[np.arange(n), wait].astype(np.float32)); got_ = gain * weigh[0] + cost * weigh[1]; new = g.anew; came = P.tasted(x[:, D:], got_ / unit, ticks, new); now = np.concatenate([g.x, came], 1); last = np.where(new[:, None], now, x); x, dt, clock, fresh = now, float(ticks), clock + ticks / hand.beat, new.astype(float); did[new, 1:] = 0; r[t] = got_
            g.close(); cut = [0, 32, 64, 128, 256, T]; line = {"f": f, "k": k, "lessons": lessons, "s": time.time() - t0, "left": bool(left), "off": [float(off[i:j].mean()) for i, j in zip(cut, cut[1:])]}
            for who, name in enumerate(("one", "home", "loud", "blind")):
                i = lead == who
                if i.any(): line[name] = [float(r[a:b][:, i].mean()) for a, b in zip(cut, cut[1:])]; line[name + "_"] = [float(r[128:][:, i].mean(0).std()), int(i.sum())]
            if not left: h.Lived(at + "/store/" + os.path.basename(f), D, J, int(E("KEPT", 192))).put(X[..., :D], X[..., D:], M, Q, wait, L); open(at + "/store/" + os.path.basename(f) + ".size", "w").write(f"{D} {J} {int(E('KEPT', 192))}")
            with open(at + "/lives.txt", "a") as o: o.write(json.dumps(line) + "\n")
        except Exception as e:
            print(f, "broke", repr(e)[:300], flush=True)
            with open(at + "/lives.txt", "a") as o: o.write(json.dumps({"f": f, "k": 0, "lessons": 0, "broke": repr(e)[:200]}) + "\n")
        finally: os.rmdir(at + "/took/" + os.path.basename(got))
        if int(open("/proc/self/statm").read().split()[1]) * 4096 > 1.1e9: sys.stdout.flush(); os.execv(sys.executable, [sys.executable, "-u", "-W", "ignore", os.path.abspath(sys.argv[0]), *sys.argv[1:]])
