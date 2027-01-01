"""Do several guesses help? The net of now learns on with a few bodies only, with GUESSES guesses or with one, and is read on looks laid aside: how far off is the best of its guesses, and how far the first. argv: PROGRAM ALL.pkl SECONDS NAMES(files, with commas) ; env GUESSES KEEN=7e-4 BATCH=48 MANY=24 OUT"""
import os, sys, time, pickle
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("985"); program, at, secs, names = sys.argv[1:5]; S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [program, S + "one"]; sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn as nn
    import hand77 as h, shaken76 as shaken, hand74
    torch.set_num_threads(1); torch.manual_seed(1); h.h.d = d = np.random.default_rng(1); k = torch.load(at, weights_only=False); net = h.One(); net.load_state_dict(k["mean"]); lr, B, MANY = float(E("KEEN", 7e-4)), int(E("BATCH", 48)), int(E("MANY", 24)); bodies = {}
    for f in names.split(","):
        D, J, much = k["sizes"][f + ".pkl"]; head = nn.ModuleList([h.Head(D), h.Head(J)]); head.load_state_dict(k["heads"][f + ".pkl"]); near = [h.Lived(f"{q}/{f}.pkl", *map(int, open(f"{q}/{f}.pkl.size").read().split())) for q in (S + "one/g67/near", S + "one/p68/near", S + "one/p72/near") if os.path.exists(f"{q}/{f}.pkl.size")]
        bodies[f] = (head, shaken.Shaken(f"{S}one/g67/looks/{f}.pkl"), h.Lived(f"{S}one/k3/store/{f}.pkl", D, J, much), [x for x in near if x.full()], hand74.Looks(f"{S}one/held/looks/{f}.pkl"))
    pid = shaken.shaker({f: b[1] for f, b in bodies.items()}, 5); two = [p for p in net.parameters() if p.ndim == 2 and min(p.shape) > 1]; ids = {id(p) for p in two}; rest = torch.optim.Adam([p for p in net.parameters() if id(p) not in ids] + [p for b in bodies.values() for p in b[0].parameters()], lr, betas=(.9, .98), eps=1e-6); m_, mean = [torch.zeros_like(p) for p in two], {n: p.detach().clone() for n, p in net.state_dict().items()}
    def read(n):
        now = {a: p.detach().clone() for a, p in net.state_dict().items()}; net.load_state_dict(mean); keep, out, first, shares = h.h.d, [], [], np.zeros(net.many)
        for f, (head, _, lived, near, held) in bodies.items():
            e = []
            with torch.no_grad():
                for q in (1, 2, 4, 8):
                    for z in range(4):
                        h.h.d = np.random.default_rng([7, q, z])
                        if net.many == 1: each = h.h.lesson(net, head, held, lived, 24, 48, q)[0]; e.append((float(each), float(each)))
                        else: *_, (codes, which, best), each = h.lesson(net, head, held, lived, 24, 48, q, True); shares += np.bincount(best.numpy(), minlength=net.many); e.append((float(each.min(1)[0].mean()), float(each.mean(0).min())))
            out.append(np.mean([x[0] for x in e])); first.append(np.mean([x[1] for x in e]))
        h.h.d = keep; net.load_state_dict(now); print(f"{net.many} guesses {n:5d} lessons {time.time() - t0:4.0f} s | the nearest guess " + " ".join(f"{f[-14:]} {x:.3f}" for f, x in zip(bodies, out)) + f" | {np.mean(out):.4f} | one and the same guess {' '.join(f'{x:.3f}' for x in first)} | {np.mean(first):.4f} | taught {np.round(shares / max(shares.sum(), 1), 2)}", flush=True)
    t0, n, last = time.time(), 0, 0.; read(0); t0 = time.time(); last = t0
    while time.time() - t0 < float(secs):
        net.zero_grad(set_to_none=True); rest.zero_grad(set_to_none=True)
        for f, (head, looks, lived, near, _) in bodies.items():
            for store in [lived] + ([near[int(d.integers(len(near)))]] if near else []):
                l, a, v, *_ = h.lesson(net, head, looks, store, B // 2, MANY, None, True) if net.many > 1 else h.h.lesson(net, head, looks, store, B // 2, MANY); ((l + .05 * a + .1 * v) / len(bodies) / 2).backward()
        rest.step()
        with torch.no_grad():
            for p, m in zip(two, m_):
                if p.grad is None: continue
                m.mul_(.95).add_(p.grad); g = p.grad + .95 * m; tall = g.shape[0] > g.shape[1]; x = g.T if tall else g; x = x / (x.norm() + 1e-12)
                for _ in range(5): y = x @ x.T; z = y @ x; x = 3.4445 * x - 4.7750 * z + 2.0315 * (y @ z)
                p.add_(x.T if tall else x, alpha=-lr / 2e-3 * .02 * max(1, p.shape[0] / p.shape[1]) ** .5)
            r = min(.99, n / (n + 10)); [mean[a].mul_(r).add_(p, alpha=1 - r) for a, p in net.state_dict().items()]
        n += 1
        if time.time() - last > 75: read(n); last = time.time()
    read(n); os.kill(pid, 9)
    if E("OUT"): pickle.dump({"net": {a: p.numpy() for a, p in mean.items()}, "lessons": k["lessons"] + n}, open(E("OUT"), "wb"))
