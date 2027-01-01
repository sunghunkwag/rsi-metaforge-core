"""How soon does the one hand learn from what is kept of many bodies? One way of learning a process, all from nothing and on the same stores, by CPU time. argv: PROGRAM DIR NAME SECONDS(cpu) ; env HAND=hand67|hand68 SETS OPT=adam|muon KEEN BODIES BATCH MANY OUT"""
import os, sys, time, pickle, glob, importlib
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("950"); program, at, name, most = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]); S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [program, S + "one"]; sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn as nn
    import hand67 as h
    torch.set_num_threads(1); torch.manual_seed(0); One = importlib.import_module(E("HAND", "hand67")).One; net = One(); mean = {n: p.detach().clone() for n, p in net.state_dict().items()}; B, MANY, BODIES, keen = int(E("BATCH", 24)), int(E("MANY", 48)), int(E("BODIES", 4)), float(E("KEEN", 2e-3))
    fs = sorted(os.path.basename(p)[:-5] for p in glob.glob(at + "/store/*.size")); fs = [f for f in fs if os.path.exists(f"{S}one/g67/looks/{f}") and os.path.exists(f"{at}/store/{f}.n")]; looks, store, near, heads = {}, {}, {}, {}
    for f in fs:
        D, J, much = map(int, open(f"{at}/store/{f}.size").read().split()); store[f] = h.Lived(f"{at}/store/{f}", D, J, much); looks[f] = h.Looks(f"{S}one/g67/looks/{f}"); heads[f] = nn.ModuleList([h.Head(D), h.Head(J)]); p = f"{S}one/g67/near/{f}"; near[f] = h.Lived(p, *map(int, open(p + ".size").read().split())) if os.path.exists(p + ".size") else None
    fs = [f for f in fs if store[f].full()]
    class Muon:
        """Steps along the orthogonal part of the gradient's running mean for every matrix; Adam for the rest."""
        def __init__(s, named, lr): s.two = [p for n, p in named if p.ndim == 2 and min(p.shape) > 1 and not n.startswith("gate")]; ids = {id(p) for p in s.two}; s.rest = torch.optim.Adam([p for n, p in named if id(p) not in ids], lr, betas=(.9, .98), eps=1e-6); s.m = {p: torch.zeros_like(p) for p in s.two}; s.param_groups = s.rest.param_groups; s.base = lr
        def zero_grad(s): s.rest.zero_grad(); [setattr(p, "grad", None) for p in s.two]
        @torch.no_grad()
        def step(s):
            s.rest.step(); k = s.rest.param_groups[0]["lr"] / s.base * float(E("MUON", .02))
            for p in s.two:
                if p.grad is None: continue
                g = p.grad; s.m[p].mul_(.95).add_(g); g = g + .95 * s.m[p]; tall = g.shape[0] > g.shape[1]; x = g.T if tall else g; x = x / (x.norm() + 1e-12)
                for _ in range(5): y = x @ x.T; x = 1.5 * 0 + 3.4445 * x - 4.7750 * (y @ x) + 2.0315 * (y @ (y @ x))
                p.add_(x.T if tall else x, alpha=-k * max(1, p.shape[0] / p.shape[1]) ** .5)
    params = [(n, p) for n, p in net.named_parameters()] + [("head", p) for f in fs for p in heads[f].parameters()]; opt = Muon(params, keen) if E("OPT") == "muon" else torch.optim.Adam([p for _, p in params], keen, betas=(.9, .98), eps=1e-6); dice = np.random.default_rng(1); tale, spent, lessons, said = [], 0., 0, 0.
    def ask():
        kept = h.d; h.d = np.random.default_rng(77); test = One(); test.load_state_dict(mean); r = {}
        with torch.no_grad():
            for f in fs: a = [h.lesson(test, heads[f], looks[f], s, 24, 64) for s in (store[f], near[f]) if s is not None and s.full()]; r[f] = [float(a[0][0]), float(a[-1][0]), float(a[0][1]), float(a[0][2])]
        h.d = kept; return r
    print(name, sum(p.numel() for p in net.parameters()), "numbers", len(fs), "bodies", flush=True)
    while spent < most:
        a = time.process_time()
        for g in opt.param_groups: g["lr"] = keen * min(1., (lessons + 10) / 300) * (1. if spent < .7 * most else max(.1, (most - spent) / (.3 * most)))
        opt.zero_grad(); some = fs if len(fs) <= BODIES else [fs[j] for j in dice.permutation(len(fs))[:BODIES]]
        for f in some:
            for s in (store[f], near[f]):
                if s is None or not s.full(): continue
                with torch.autocast('cpu', dtype=torch.bfloat16, enabled=bool(E('HALF'))): l, n, v = h.lesson(net, heads[f], looks[f], s, B // 2, MANY)
                ((l + .05 * n + .1 * v) / len(some) / 2).backward()
        nn.utils.clip_grad_norm_(net.parameters(), 1.); opt.step(); lessons += 1; keep = min(.995, lessons / (lessons + 20))
        with torch.no_grad():
            for n, p in net.state_dict().items(): mean[n].mul_(keep).add_(p, alpha=1 - keep)
        spent += time.process_time() - a
        if spent - said > most / 6 or spent >= most: said = spent; r = ask(); tale.append((spent, lessons, r)); m = lambda i: np.mean([x[i] for x in r.values()]); print(f"{name}: {spent:.0f} s cpu, {lessons} lessons | off {m(0):.4f} near {m(1):.4f} named {m(2):.2f} worth {m(3):.3f} | " + " ".join(f"{f[:-4][-12:]}:{r[f][0]:.3f}" for f in fs), flush=True); pickle.dump({"name": name, "tale": tale}, open(E("OUT", S + "one/bench") + f"_{name}.pkl", "wb"))
