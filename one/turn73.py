"""Whether it helps to hear what a joint does where: the net of now learns on with a few bodies only, with and without it, and is read on looks laid aside. argv: PROGRAM DIR WAY(with|without) SECONDS NAMES(files, with commas) ; env KEEN=7e-4 BATCH=48 MANY=24"""
import os, sys, time, pickle
if __name__ == "__main__":
    E = os.environ.get; open("/proc/self/oom_score_adj", "w").write("985"); program, at, way, secs, names = sys.argv[1:6]; S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [program, S + "one"]; sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn as nn
    import hand73 as h, shaken73 as shaken
    if way == "without": h.h.tell = lambda s, D, J, f=h.tell: (*(t := f({k: v for k, v in s.items() if k != "T"}, D, J))[:-2], None, t[-1])
    torch.set_num_threads(1); torch.manual_seed(1); h.h.d = d = np.random.default_rng(1); k = torch.load(at + "/all.pkl", weights_only=False); net = h.One(); net.load_state_dict(k["mean"]); lr, B, MANY = float(E("KEEN", 7e-4)), int(E("BATCH", 48)), int(E("MANY", 24))
    bodies = {}
    for f in names.split(","):
        D, J, much = k["sizes"][f + ".pkl"]; head = nn.ModuleList([h.Head(D), h.Head(J)]); head.load_state_dict(k["heads"][f + ".pkl"]); near = [h.Lived(f"{q}/{f}.pkl", *map(int, open(f"{q}/{f}.pkl.size").read().split())) for q in (S + "one/g67/near", S + "one/p68/near", S + "one/p72/near") if os.path.exists(f"{q}/{f}.pkl.size")]
        bodies[f] = (head, shaken.Shaken(f"{S}one/g67/looks/{f}.pkl"), h.Lived(f"{at}/store/{f}.pkl", D, J, much), [x for x in near if x.full()], h.Looks(f"{S}one/held/looks/{f}.pkl"))
    pid = shaken.shaker({f: b[1] for f, b in bodies.items()}, 5); two = [p for p in net.parameters() if p.ndim == 2 and min(p.shape) > 1]; ids = {id(p) for p in two}; rest = torch.optim.Adam([p for p in net.parameters() if id(p) not in ids] + [p for b in bodies.values() for p in b[0].parameters()], lr, betas=(.9, .98), eps=1e-6); m_, mean = [torch.zeros_like(p) for p in two], {n: p.detach().clone() for n, p in net.state_dict().items()}
    def read(n):
        now = {a: p.detach().clone() for a, p in net.state_dict().items()}; net.load_state_dict(mean); keep, out = h.h.d, []
        for f, (head, _, lived, near, held) in bodies.items():
            h.h.d = np.random.default_rng(7)
            with torch.no_grad(): out.append(np.mean([float(h.lesson(net, head, held, lived, 24, 48, q)[0]) for q in (2, 4, 8, 8) for _ in range(6)]))
        h.h.d = keep; net.load_state_dict(now); print(f"{way:8s} {n:5d} lessons {time.time() - t0:4.0f} s | " + " ".join(f"{f[-14:]} {x:.3f}" for f, x in zip(bodies, out)) + f" | {np.mean(out):.4f}", flush=True)
    t0, n, last = time.time(), 0, 0.; read(0); t0 = time.time(); last = t0
    while time.time() - t0 < float(secs):
        net.zero_grad(set_to_none=True); rest.zero_grad(set_to_none=True)
        for f, (head, looks, lived, near, _) in bodies.items():
            for store in [lived] + ([near[int(d.integers(len(near)))]] if near else []): l, a, v = h.lesson(net, head, looks, store, B // 2, MANY); ((l + .05 * a + .1 * v) / len(bodies) / 2).backward()
        rest.step()
        with torch.no_grad():
            for p, m in zip(two, m_):
                if p.grad is None: continue
                m.mul_(.95).add_(p.grad); g = p.grad + .95 * m; tall = g.shape[0] > g.shape[1]; x = g.T if tall else g; x = x / (x.norm() + 1e-12)
                for _ in range(5): y = x @ x.T; z = y @ x; x = 3.4445 * x - 4.7750 * z + 2.0315 * (y @ z)
                p.add_(x.T if tall else x, alpha=-lr / 2e-3 * .02 * max(1, p.shape[0] / p.shape[1]) ** .5)
            r = min(.99, n / (n + 10)); [mean[a].mul_(r).add_(p, alpha=1 - r) for a, p in net.state_dict().items()]
        n += 1
        if time.time() - last > 60: read(n); last = time.time()
    read(n); os.kill(pid, 9)
