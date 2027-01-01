"""Where does a lesson of the one hand spend its time? argv: PROGRAM DIR [half]"""
import os, sys, time
if __name__ == "__main__":
    open("/proc/self/oom_score_adj", "w").write("970"); program, at = sys.argv[1:3]; half = len(sys.argv) > 3; S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [program, S + "one"]; sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn as nn
    from torch.profiler import profile, ProfilerActivity
    import hand67 as h
    torch.set_num_threads(1); k = torch.load(at + "/all.pkl", weights_only=False); net = h.One(); net.load_state_dict(k["net"]); fs = [f for f in k["sizes"] if "Hopper" in f or "Coffee" in f or "Panda" in f or "WalkerRun" in f]; heads, looks, lived = {}, {}, {}
    for f in fs: D, J, much = k["sizes"][f]; heads[f] = nn.ModuleList([h.Head(D), h.Head(J)]); looks[f] = h.Looks(f"{S}one/g67/looks/{f}"); lived[f] = h.Lived(at + "/store/" + f, D, J, much)
    def one(i):
        f = fs[i % len(fs)]; net.zero_grad()
        with torch.autocast("cpu", dtype=torch.bfloat16, enabled=half): l, s, m = h.lesson(net, heads[f], looks[f], lived[f], 12, 48)
        (l + .05 * s + .1 * m).backward()
    [one(i) for i in range(4)]
    with profile(activities=[ProfilerActivity.CPU], record_shapes=False) as p:
        for i in range(8): one(i)
    print(p.key_averages().table(sort_by="self_cpu_time_total", row_limit=22, max_name_column_width=46))
