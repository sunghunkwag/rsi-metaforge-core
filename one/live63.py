"""Lives visits of the bodies of a list, one body after the other, always the one that has been lived least, with the one hand of now, and puts down what the visits showed. argv: PROGRAM DIR ; DIR/bodies.txt: a teacher's file a line, with " left" behind it if the body is only asked and never taught; env NICE WORLDS=64 LAWS=4"""
import os, sys, time, pickle, zlib, json
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("965"); program, at = sys.argv[1:3]; sys.path[:0] = [program, "/tmp/claude-0/s/727497978870/scratchpad/one"]; sys.dont_write_bytecode = True
    import numpy as np, torch
    from studies.liquid_mind import practice as P, forks
    import hand63 as h
    forks.Brood.here = forks.Brood(); torch.set_num_threads(1); d, N, LAWS = h.d, int(E("WORLDS", 64)), int(E("LAWS", 4)); os.makedirs(at + "/in", exist_ok=True); os.makedirs(at + "/took", exist_ok=True); root = lambda f: zlib.crc32(os.path.basename(f).encode()) % (1 << 20)
    while not os.path.exists(at + "/stop"):
        rows = [l.split() for l in open(at + "/bodies.txt") if l.strip()]; count = {}
        for l in open(at + "/lives.txt") if os.path.exists(at + "/lives.txt") else []: r = json.loads(l); count[r["f"]] = count.get(r["f"], 0) + r["w"]
        got = None
        for f, *left in sorted(rows, key=lambda r: (count.get(r[0], 0.) * (2 if len(r) > 1 else 1), d.random())):
            try: os.mkdir(at + "/took/" + os.path.basename(f)); got = f; break
            except FileExistsError: continue
        if got is None: time.sleep(5); continue
        try:
            f, k = got, int(1000 * time.time()) % (1 << 30); known = None
            if os.path.exists(at + "/net.pkl"): known = pickle.load(open(at + "/net.pkl", "rb")); net = h.One(); net.load_state_dict({n: torch.from_numpy(v) for n, v in known["net"].items()}); h.use(net)
            t0 = time.time(); g = h.Folk(f, root(f) + k % 100003, N, LAWS); n = g.n; kinds = (.6, .25, .15, 0) if not left else (.6, .2, 0, .2); g.lead = d.choice(4, n, p=kinds) if known else 1 + np.arange(n) % 2; q = None if left else h.Store(g.D, g.J); base = torch.arange(n); got_, luck, off = np.zeros((h.VISIT, n), np.float32), d.normal(size=(n, g.J)), np.zeros(h.VISIT)
            if q is not None and q.much < n: raise SystemExit("KEPT too small")
            with torch.no_grad():
                for t in range(h.VISIT):
                    b = g.teacher(); shown = g.senses(); a = g.moves(shown).numpy() * g.sign if known else b.numpy(); luck = P.sway(luck, g.dt, d); off[t] = ((a - b.numpy()) ** 2)[g.lead == 0].mean() if (g.lead == 0).any() else np.nan
                    if q is not None: q.add(base, t, shown, b)
                    own = np.where((g.lead > 0)[:, None], b.numpy(), a); done = np.where((g.lead == 1)[:, None], own, np.where((g.lead == 2)[:, None], own + .4 * d.normal(size=own.shape), np.where((g.lead == 3)[:, None], P.settled(luck), g.sways(own, .1)))); got_[t] = g.step(own, done)
            g.close(); cut = [0, 32, 64, 128, 256, h.VISIT]; line = {"f": f, "k": k, "w": n / 64, "lessons": known["lessons"] if known else 0, "s": time.time() - t0, "left": bool(left), "off": [float(off[i:j].mean()) for i, j in zip(cut, cut[1:])]}
            for who, name in enumerate(("one", "home", "loud", "blind")):
                i = g.lead == who
                if i.any(): line[name] = [float(got_[a:b][:, i].mean()) for a, b in zip(cut, cut[1:])]; line[name + "_"] = float(got_[128:][:, i].mean(0).std() / max(i.sum(), 1) ** .5)
            if q is not None: torch.save([v[:n].clone() for v in q.v], at + f"/in/{os.path.basename(f)}.{k}.tmp"); os.rename(at + f"/in/{os.path.basename(f)}.{k}.tmp", at + f"/in/{os.path.basename(f)}.{k}.pt")
            with open(at + "/lives.txt", "a") as o: o.write(json.dumps(line) + "\n")
        except Exception as e:
            print(f, "broke", repr(e)[:300], flush=True)
            with open(at + "/lives.txt", "a") as o: o.write(json.dumps({"f": f, "k": 0, "w": 1., "lessons": 0, "broke": repr(e)[:200]}) + "\n")
        finally: os.rmdir(at + "/took/" + os.path.basename(got))
        if int(open("/proc/self/statm").read().split()[1]) * 4096 > 1.1e9: sys.stdout.flush(); os.execv(sys.executable, [sys.executable, "-u", "-W", "ignore", os.path.abspath(sys.argv[0]), *sys.argv[1:]])                       # the engines of bodies that are done with are not given back
