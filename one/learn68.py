"""The one hand learns from all that was lived with all bodies. argv: PROGRAM DIR ; matrices go along the orthogonal part of what their gradients have in common (Muon), the rest by Adam; bodies in which it is farther off are taken oftener ; env NICE THREADS=1 MUON=.02 BODIES=4 (in a lesson) BATCH=24 (visits of each) MANY=48 (moments of every visit) AUX=.05 KEEN=2e-3 (or what stands in DIR/keen) LOOKS"""
import os, sys, time, pickle, glob
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("940"); program, at = sys.argv[1:3]; sys.path[:0] = [program, "/tmp/claude-0/s/727497978870/scratchpad/one"]; sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn as nn
    import hand67 as h
    class Muon:
        def __init__(s, named, lr):
            named = list(named); s.two = [p for _, p in named if p.ndim == 2 and min(p.shape) > 1]; ids = {id(p) for p in s.two}; s.rest = torch.optim.Adam([p for _, p in named if id(p) not in ids], lr, betas=(.9, .98), eps=1e-6); s.m = [torch.zeros_like(p) for p in s.two]; s.base = lr; s.param_groups = s.rest.param_groups; s.add_param_group = s.rest.add_param_group
        def zero_grad(s):
            s.rest.zero_grad()
            for p in s.two: p.grad = None
        def state_dict(s): return {"rest": s.rest.state_dict(), "m": s.m}
        def load_state_dict(s, k): s.rest.load_state_dict(k["rest"]); [a.copy_(b) for a, b in zip(s.m, k["m"])]; s.param_groups = s.rest.param_groups
        @torch.no_grad()
        def step(s):
            s.rest.step(); k = s.rest.param_groups[0]["lr"] / s.base * float(E("MUON", .02))
            for p, m in zip(s.two, s.m):
                if p.grad is None: continue
                m.mul_(.95).add_(p.grad); g = p.grad + .95 * m; tall = g.shape[0] > g.shape[1]; x = g.T if tall else g; x = x / (x.norm() + 1e-12)
                for _ in range(5): y = x @ x.T; z = y @ x; x = 3.4445 * x - 4.7750 * z + 2.0315 * (y @ z)
                p.add_(x.T if tall else x, alpha=-k * max(1, p.shape[0] / p.shape[1]) ** .5)
    LOOKS, NEAR, WORTH = E("LOOKS", "/tmp/claude-0/s/727497978870/scratchpad/one/g67/looks"), E("NEAR", "/tmp/claude-0/s/727497978870/scratchpad/one/g67/near"), float(E("WORTH", .1)); near, age = {}, {}; torch.set_num_threads(int(E("THREADS", 1))); torch.manual_seed(int(E("SEED", 0))); d = np.random.default_rng([67, os.getpid()]); net, heads = h.One(), {}; keen = float(E("KEEN", 2e-3)); opt = Muon(net.named_parameters(), keen); kept, looks, off, lessons, B, MANY, BODIES, AUX, t0, saved, said, t_lesson = {}, {}, {}, 0, int(E("BATCH", 24)), int(E("MANY", 48)), int(E("BODIES", 4)), float(E("AUX", .05)), time.time(), 0., 0, 0.
    def meet(f, D, J, much): heads[f] = nn.ModuleList([h.Head(D), h.Head(J)]); opt.add_param_group({"params": list(heads[f].parameters())}); kept[f] = h.Lived(at + "/store/" + f, D, J, much); again(f)
    def again(f): looks[f] = h.Looks(f"{LOOKS}/{f}"); age[f] = os.path.getmtime(f"{LOOKS}/{f}"); near[f] = [h.Lived(f"{q}/{f}", *map(int, open(f"{q}/{f}.size").read().split())) for q in NEAR.split(":") if os.path.exists(f"{q}/{f}.size")]
    if os.path.exists(at + "/all.pkl"):
        k = torch.load(at + "/all.pkl", weights_only=False); net.load_state_dict(k["net"]); mean, lessons = k["mean"], k["lessons"]
        for f, (D, J, much) in k["sizes"].items(): meet(f, D, J, much); heads[f].load_state_dict(k["heads"][f])
        if "m" in k["opt"]: opt.load_state_dict(k["opt"])
        begun = lessons if "m" not in k["opt"] else -1000; print("goes on after", lessons, "lessons", flush=True)
    else: begun, mean = 0, {n: p.detach().clone() for n, p in net.state_dict().items()}
    print(sum(p.numel() for p in net.parameters()), "numbers", flush=True)
    def save():
        pickle.dump({"net": {n: x.numpy() for n, x in mean.items()}, "lessons": lessons}, open(at + "/net.tmp", "wb")); os.replace(at + "/net.tmp", at + "/net.pkl")
        torch.save({"net": net.state_dict(), "mean": mean, "lessons": lessons, "sizes": {f: (s.D, s.J, s.much) for f, s in kept.items()}, "heads": {f: x.state_dict() for f, x in heads.items()}, "opt": opt.state_dict()}, at + "/all.tmp"); os.replace(at + "/all.tmp", at + "/all.pkl")
    while not os.path.exists(at + "/stop"):
        who = {os.path.basename(l.split()[0]) for l in open(at + "/bodies.txt") if l.strip() and len(l.split()) == 1}
        for p in sorted(glob.glob(at + "/store/*.size")):
            f = os.path.basename(p)[:-5]
            if f in who and f not in kept and os.path.exists(at + "/store/" + f + ".n") and os.path.exists(f"{LOOKS}/{f}"): meet(f, *map(int, open(p).read().split()))
        for f in kept:
            if os.path.getmtime(f"{LOOKS}/{f}") > age[f]: again(f)
        every = [f for f in kept if f in who]
        if not every: time.sleep(2); continue
        k = float(open(at + "/keen").read()) if os.path.exists(at + "/keen") else keen
        for _ in range(50):
            for g in opt.param_groups: g["lr"] = k * min(1., (lessons - begun + 10) / 300)
            a = time.process_time(); opt.zero_grad(); far = np.array([(off.get((f, 0), [.3])[0] + .005) ** .5 for f in every]); some = every if len(every) <= BODIES else [every[j] for j in d.choice(len(every), BODIES, False, far / far.sum())]
            for f in some:
                for where, store in enumerate((kept[f], near[f][int(d.integers(len(near[f])))] if near[f] else None)):
                    if store is None or not store.full(): continue
                    l, n, v = h.lesson(net, heads[f], looks[f], store, B // 2, MANY); ((l + AUX * n + WORTH * v) / len(some) / 2).backward(); o = off.setdefault((f, where), [float(l), float(n), float(v)]); o[:] = [a_ + .05 * (float(b_) - a_) for a_, b_ in zip(o, (l, n, v))]
            nn.utils.clip_grad_norm_(net.parameters(), 1.); opt.step(); lessons += 1; keep = min(.998, lessons / (lessons + 20)); t_lesson += time.process_time() - a
            with torch.no_grad():
                for n, p in net.state_dict().items(): mean[n].mul_(keep).add_(p, alpha=1 - keep)
        if time.time() - saved > 30: save(); saved = time.time()
        if lessons - said >= 250 or lessons <= 50: said = lessons; m = lambda i, w: np.mean([x[i] for (f, q), x in off.items() if q == w] or [np.nan]); print(f"{lessons} lessons, {time.time() - t0:.0f} s ({t_lesson / max(lessons, 1):.3f} s a lesson), {len(every)} bodies | off {m(0, 0):.4f}, where looks are near {m(0, 1):.4f} | named {m(1, 0):.2f} | worth {m(2, 0):.3f} {m(2, 1):.3f} | " + " ".join(f"{f[:-4][-14:]}:{off[f, 0][0]:.3f},{off.get((f, 1), [np.nan])[0]:.3f}/{off[f, 0][1]:.1f}" for f in sorted(every, key=lambda f: -off[f, 0][0]) if (f, 0) in off), flush=True)
    save(); print("end", flush=True)
