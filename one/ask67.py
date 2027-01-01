"""How far a net of the one hand is from its teachers on what is kept (the same draws for every net). argv: PROGRAM DIR NET.pkl.."""
import os, sys, pickle, glob
if __name__ == "__main__":
    open("/proc/self/oom_score_adj", "w").write("970"); program, at, *nets = sys.argv[1:]; S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [program, S + "one"]; sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn as nn
    import hand67 as h
    torch.set_num_threads(1); fs = sorted(os.path.basename(p)[:-5] for p in glob.glob(at + "/store/*.size")); fs = [f for f in fs if os.path.exists(f"{S}one/g67/looks/{f}") and os.path.exists(f"{at}/store/{f}.n")]; looks = {f: h.Looks(f"{S}one/g67/looks/{f}") for f in fs}
    for path in nets:
        k = pickle.load(open(path, "rb")); net = h.One(); net.load_state_dict({n: torch.from_numpy(v) for n, v in k["net"].items()}); h.d = np.random.default_rng(77); r = {}
        with torch.no_grad():
            for f in fs:
                D, J, much = map(int, open(f"{at}/store/{f}.size").read().split()); p = f"{S}one/g67/near/{f}"; s = [h.Lived(f"{at}/store/{f}", D, J, much)] + ([h.Lived(p, *map(int, open(p + ".size").read().split()))] if os.path.exists(p + ".size") else []); head = nn.ModuleList([h.Head(D), h.Head(J)]); a = [h.lesson(net, head, looks[f], x, 24, 48) for x in s if x.full()]; r[f] = [float(x[0]) for x in a] + [float(a[0][2])]
        print(f"{os.path.basename(path)} {k['lessons']} lessons: off {np.mean([x[0] for x in r.values()]):.4f} near {np.mean([x[-2] for x in r.values()]):.4f} worth {np.mean([x[-1] for x in r.values()]):.3f} | " + " ".join(f"{f[:-4][-12:]}:{r[f][0]:.3f},{r[f][-2]:.3f}" for f in fs), flush=True)
