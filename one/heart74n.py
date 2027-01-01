"""Off with looks out of several folders, for one body after the other: argv: PROGRAM DIR NET.pkl NAMES(with commas) LOOKS_DIR.."""
import os, sys, pickle
if __name__ == "__main__":
    open("/proc/self/oom_score_adj", "w").write("970"); program, at, path, names, *dirs = sys.argv[1:]; S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [program, S + "one"]; sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn as nn
    import hand74 as h
    torch.set_num_threads(1); k = pickle.load(open(path, "rb")); net = h.One(); net.load_state_dict({n: torch.from_numpy(v) for n, v in k["net"].items()})
    for name in names.split(","):
        f = name.replace("/", "_") + ".pkl"; D, J, much = map(int, open(f"{at}/store/{f}.size").read().split()); lived = h.Lived(f"{at}/store/{f}", D, J, much); head = nn.ModuleList([h.Head(D), h.Head(J)])
        for where in dirs:
            if not os.path.exists(f"{where}/{f}"): continue
            looks, r = h.Looks(f"{where}/{f}"), []
            for n in tuple(map(int, os.environ.get('NS', '1,2,4,8').split(','))):
                h.h.d = np.random.default_rng(7)
                with torch.no_grad(): r.append(np.mean([float(h.lesson(net, head, looks, lived, 24, 48, n)[0]) for _ in range(8)]))
            print(f"{name[-22:]:22s} {where.split('/one/')[-1]:16s} ({len(looks.visit)} looks, {len(set(looks.visit.tolist()))} visits): off after " + os.environ.get('NS', '1,2,4,8') + " looks " + " ".join(f"{x:.3f}" for x in r) + f" | {np.mean(r):.3f}", flush=True)
