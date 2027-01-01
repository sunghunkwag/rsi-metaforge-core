"""The one hand learns from all that was lived with all bodies. argv: PROGRAM DIR ; env NICE THREADS=1 BATCH=256 BODIES=4 (in a lesson) AUX=.1 KEEN=1e-3 (or what stands in DIR/keen) KEPT=256 (visits of every body)"""
import os, sys, time, pickle, json, glob
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("940"); program, at = sys.argv[1:3]; sys.path[:0] = [program, "/tmp/claude-0/s/727497978870/scratchpad/one"]; sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn as nn
    import hand63 as h
    torch.set_num_threads(int(E("THREADS", 1))); torch.manual_seed(int(E("SEED", 0))); net, heads = h.One(), {}; h.use(net, heads); opt = torch.optim.Adam(net.parameters(), float(E("KEEN", 1e-3)), eps=1e-6); store, pupils, off, lessons, B, MANY, AUX, t0, saved, said = {}, {}, {}, 0, int(E("BATCH", 256)), int(E("BODIES", 4)), float(E("AUX", .1)), time.time(), 0., 0; mean = {n: p.detach().clone() for n, p in net.state_dict().items()}; spent = [0., 0.]
    def meet(f, D, J):
        heads[f] = nn.ModuleList([nn.Linear(h.R, D + 1), nn.Linear(h.R, J + 1)]); opt.add_param_group({"params": list(heads[f].parameters())}); store[f] = h.Store(D, J)
    if os.path.exists(at + "/all.pkl"):
        k = torch.load(at + "/all.pkl", weights_only=False); net.load_state_dict(k["net"]); mean = k["mean"]; lessons = k["lessons"]
        for f, (D, J) in k["sizes"].items(): meet(f, D, J); heads[f].load_state_dict(k["heads"][f])
        opt.load_state_dict(k["opt"]); print("goes on after", lessons, "lessons", flush=True)
    names = lambda: {os.path.basename(l.split()[0]): l.split()[0] for l in open(at + "/bodies.txt") if l.strip()}
    def save():
        for p, v in ((at + "/net.pkl", {"net": {n: x.numpy() for n, x in mean.items()}, "lessons": lessons}),): pickle.dump(v, open(p + ".tmp", "wb")); os.replace(p + ".tmp", p)
        torch.save({"net": net.state_dict(), "mean": mean, "lessons": lessons, "sizes": {f: (s.v[0].shape[2], s.v[-1].shape[2]) for f, s in store.items()}, "heads": {f: x.state_dict() for f, x in heads.items()}, "opt": opt.state_dict()}, at + "/all.tmp"); os.replace(at + "/all.tmp", at + "/all.pkl")
    while not os.path.exists(at + "/stop"):
        t1 = time.time(); who = names()
        for p in sorted(glob.glob(at + "/in/*.pt")):
            f = who.get(os.path.basename(p).rsplit(".", 2)[0]); v = torch.load(p); os.remove(p)
            if f is None: continue
            if f not in store: meet(f, v[0].shape[2], v[-1].shape[2])
            base = store[f].room(len(v[0]))
            for a, b in zip(store[f].v, v): a[base] = b
            if f not in pupils: pupils[f] = h.Pupils(f, store[f], v[0].shape[2], v[-1].shape[2], B)
        spent[0] += time.time() - t1
        if not pupils: time.sleep(5); continue
        if os.path.exists(at + "/keen"):
            for g in opt.param_groups: g["lr"] = float(open(at + "/keen").read())
        t1 = time.time(); every = list(pupils)
        for _ in range(50):
            opt.zero_grad(); some = every if len(every) <= MANY else [every[j] for j in h.d.permutation(len(every))[:MANY]]
            for f in some: loss, aux = pupils[f].lesson(); ((loss + AUX * aux) / len(some)).backward(); o = off.setdefault(f, [float(loss), float(aux)]); o[0] += .05 * (float(loss) - o[0]); o[1] += .05 * (float(aux) - o[1])
            nn.utils.clip_grad_norm_(net.parameters(), 1.); opt.step(); lessons += 1; keep = min(.998, lessons / (lessons + 20))
            with torch.no_grad():
                for n, p in net.state_dict().items(): mean[n].mul_(keep).add_(p, alpha=1 - keep)
        spent[1] += time.time() - t1
        if time.time() - saved > 45: save(); saved = time.time()
        if lessons - said >= 500: said = lessons; print(f"{lessons} lessons, {time.time() - t0:.0f} s (reading {spent[0]:.0f}, learning {spent[1]:.0f}), {len(pupils)} bodies, {sum(s.full for s in store.values())} visits | off {np.mean([v[0] for v in off.values()]):.4f} named {np.mean([v[1] for v in off.values()]):.3f} | " + " ".join(f"{os.path.basename(f)[:-4][-14:]}:{v[0]:.3f}" for f, v in sorted(off.items(), key=lambda x: -x[1][0])[:8]), flush=True)
    save(); print("end", flush=True)
