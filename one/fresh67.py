"""Does the one hand know a body as well from looks it has never learned from? argv: PROGRAM DIR NET.pkl NEWLOOKS(dir) NAMES.."""
import os, sys, pickle
if __name__ == "__main__":
    open("/proc/self/oom_score_adj", "w").write("970"); program, at, path, new, *names = sys.argv[1:]; S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [program, S + "one"]; sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn as nn
    import hand67 as h
    torch.set_num_threads(1); k = pickle.load(open(path, "rb")); net = h.One(); net.load_state_dict({n: torch.from_numpy(v) for n, v in k["net"].items()})
    for name in names:
        f = name.replace("/", "_") + ".pkl"; D, J, much = map(int, open(f"{at}/store/{f}.size").read().split()); lived = h.Lived(f"{at}/store/{f}", D, J, much); head = nn.ModuleList([h.Head(D), h.Head(J)])
        for what, where in (("learned from", S + "one/g67/looks/" + f), ("new", new + "/looks/" + f)):
            looks, r = h.Looks(where), []
            for n in (1, 2, 4, 8, 12):
                h.d = np.random.default_rng(7)
                with torch.no_grad(): r.append(np.mean([float(h.lesson(net, head, looks, lived, 24, 48, n)[0]) for _ in range(6)]))
            print(f"{name:28s} looks {what:13s} ({len(looks.visit)}): off after 1 2 4 8 12 looks " + " ".join(f"{x:.3f}" for x in r), flush=True)
