"""Is a lesson of the one hand quicker in half precision (AMX)? argv: PROGRAM DIR"""
import os, sys, time, pickle, glob
if __name__ == "__main__":
    open("/proc/self/oom_score_adj", "w").write("970"); program, at = sys.argv[1:3]; S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [program, S + "one"]; sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn as nn
    import hand67 as h
    torch.set_num_threads(1); k = torch.load(at + "/all.pkl", weights_only=False); net = h.One(); net.load_state_dict(k["net"]); fs = [f for f in k["sizes"] if "Hopper" in f or "Coffee" in f or "SafetyAnt" in f or "Panda" in f]; heads, looks, lived = {}, {}, {}
    for f in fs: D, J, much = k["sizes"][f]; heads[f] = nn.ModuleList([h.Head(D), h.Head(J)]); heads[f].load_state_dict(k["heads"][f]); looks[f] = h.Looks(f"{S}one/g67/looks/{f}"); lived[f] = h.Lived(at + "/store/" + f, D, J, much)
    print([x for x in open("/proc/cpuinfo").read().split("flags", 1)[1].split("\n", 1)[0].split() if "amx" in x or "bf16" in x], fs)
    def run(half, n=12, B=12, MANY=48):
        h.d = np.random.default_rng(5); a = time.process_time(); out = []
        for i in range(n):
            f = fs[i % len(fs)]; net.zero_grad()
            with torch.autocast("cpu", dtype=torch.bfloat16, enabled=half): l, s, m = h.lesson(net, heads[f], looks[f], lived[f], B, MANY)
            (l + .05 * s + .1 * m).backward(); out.append(float(l))
        g = torch.cat([p.grad.flatten() for p in net.parameters() if p.grad is not None]); return (time.process_time() - a) / n, np.mean(out), g.clone()
    run(False, 4); run(True, 4)
    for B, MANY in ((12, 48), (24, 48), (24, 96), (48, 96)):
        a, b = run(False, 8, B, MANY), run(True, 8, B, MANY); print(f"{B} visits x {MANY} moments: full {a[0] * 1e3:.0f} ms, half {b[0] * 1e3:.0f} ms a body | off {a[1]:.4f} {b[1]:.4f} | gradients go together {float(torch.cosine_similarity(a[2], b[2], 0)):.4f}", flush=True)
