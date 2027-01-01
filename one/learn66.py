"""The one hand learns from all that was lived with all bodies. argv: PROGRAM DIR ; env NICE THREADS=1 BODIES=4 (in a lesson) BATCH=24 (visits of each) MANY=48 (moments of every visit) AUX=.05 KEEN=2e-3 (or what stands in DIR/keen) LOOKS"""
import os, sys, time, pickle, glob
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("940"); program, at = sys.argv[1:3]; sys.path[:0] = [program, "/tmp/claude-0/s/727497978870/scratchpad/one"]; sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn as nn
    import hand66 as h
    LOOKS = E("LOOKS", "/tmp/claude-0/s/727497978870/scratchpad/one/looks"); torch.set_num_threads(int(E("THREADS", 1))); torch.manual_seed(int(E("SEED", 0))); d = np.random.default_rng([67, os.getpid()]); net, heads = h.One(), {}; keen = float(E("KEEN", 2e-3)); opt = torch.optim.Adam(net.parameters(), keen, betas=(.9, .98), eps=1e-6); kept, looks, off, lessons, B, MANY, BODIES, AUX, t0, saved, said, t_lesson = {}, {}, {}, 0, int(E("BATCH", 24)), int(E("MANY", 48)), int(E("BODIES", 4)), float(E("AUX", .05)), time.time(), 0., 0, 0.
    def meet(f, D, J, much): heads[f] = nn.ModuleList([h.Head(D), h.Head(J)]); opt.add_param_group({"params": list(heads[f].parameters())}); kept[f] = h.Lived(at + "/store/" + f, D, J, much); looks[f] = h.Looks(f"{LOOKS}/{f}")
    if os.path.exists(at + "/all.pkl"):
        k = torch.load(at + "/all.pkl", weights_only=False); net.load_state_dict(k["net"]); mean, lessons = k["mean"], k["lessons"]
        for f, (D, J, much) in k["sizes"].items(): meet(f, D, J, much); heads[f].load_state_dict(k["heads"][f])
        opt.load_state_dict(k["opt"]); print("goes on after", lessons, "lessons", flush=True)
    else: mean = {n: p.detach().clone() for n, p in net.state_dict().items()}
    print(sum(p.numel() for p in net.parameters()), "numbers", flush=True)
    def save():
        pickle.dump({"net": {n: x.numpy() for n, x in mean.items()}, "lessons": lessons}, open(at + "/net.tmp", "wb")); os.replace(at + "/net.tmp", at + "/net.pkl")
        torch.save({"net": net.state_dict(), "mean": mean, "lessons": lessons, "sizes": {f: (s.D, s.J, s.much) for f, s in kept.items()}, "heads": {f: x.state_dict() for f, x in heads.items()}, "opt": opt.state_dict()}, at + "/all.tmp"); os.replace(at + "/all.tmp", at + "/all.pkl")
    while not os.path.exists(at + "/stop"):
        who = {os.path.basename(l.split()[0]) for l in open(at + "/bodies.txt") if l.strip() and len(l.split()) == 1}
        for p in sorted(glob.glob(at + "/store/*.size")):
            f = os.path.basename(p)[:-5]
            if f in who and f not in kept and os.path.exists(at + "/store/" + f + ".n"): meet(f, *map(int, open(p).read().split()))
        every = [f for f in kept if f in who]
        if not every: time.sleep(2); continue
        k = float(open(at + "/keen").read()) if os.path.exists(at + "/keen") else keen
        for _ in range(50):
            for g in opt.param_groups: g["lr"] = k * min(1., (lessons + 10) / 300)
            a = time.process_time(); opt.zero_grad(); some = every if len(every) <= BODIES else [every[j] for j in d.permutation(len(every))[:BODIES]]
            for f in some: l, n = h.lesson(net, heads[f], looks[f], kept[f], B, MANY); ((l + AUX * n) / len(some)).backward(); o = off.setdefault(f, [float(l), float(n)]); o[0] += .05 * (float(l) - o[0]); o[1] += .05 * (float(n) - o[1])
            nn.utils.clip_grad_norm_(net.parameters(), 1.); opt.step(); lessons += 1; keep = min(.998, lessons / (lessons + 20)); t_lesson += time.process_time() - a
            with torch.no_grad():
                for n, p in net.state_dict().items(): mean[n].mul_(keep).add_(p, alpha=1 - keep)
        if time.time() - saved > 30: save(); saved = time.time()
        if lessons - said >= 250 or lessons <= 50: said = lessons; m = lambda i: np.mean([x[i] for x in off.values()]); print(f"{lessons} lessons, {time.time() - t0:.0f} s ({t_lesson / max(lessons, 1):.3f} s a lesson), {len(every)} bodies | off {m(0):.4f} named {m(1):.2f} | " + " ".join(f"{f[:-4][-14:]}:{v[0]:.3f}/{v[1]:.1f}" for f, v in sorted(off.items(), key=lambda x: -x[1][0])[:20]), flush=True)
    save(); print("end", flush=True)
