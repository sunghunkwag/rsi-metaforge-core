"""Is what stands in a store the same kind of thing? argv: PROGRAM NET.pkl LOOKS.pkl STORE.."""
import os, sys, pickle
if __name__ == "__main__":
    open("/proc/self/oom_score_adj", "w").write("970"); program, path, looks, *stores = sys.argv[1:]; S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [program, S + "one"]; sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn as nn
    import hand67 as h
    torch.set_num_threads(1); k = pickle.load(open(path, "rb")); net = h.One(); net.load_state_dict({n: torch.from_numpy(v) for n, v in k["net"].items()}); looks = h.Looks(looks)
    for p in stores:
        D, J, much = map(int, open(p + ".size").read().split()); s = h.Lived(p, D, J, much); head = nn.ModuleList([h.Head(D), h.Head(J)]); h.d = np.random.default_rng(3)
        with torch.no_grad(): r = np.array([[float(x) for x in h.lesson(net, head, looks, s, 8, 64, 8)] for _ in range(6)]).mean(0)
        i = slice(0, s.full()); m = np.asarray(s.m[i]); x = np.asarray(s.x[i]).reshape(-1, 2 * D); print(f"{p[-40:]}: {s.full()} visits | off {r[0]:.3f} worth {r[2]:.3f} | label size {np.abs(np.asarray(s.r[i]) / 125.).mean():.2f} | dt {m[..., 0].mean():.2f} came {m[..., 2].mean():.3f} lately {m[..., 3].mean():.3f} told {m[..., 5].mean():.2f} {m[..., 6].mean():.2f} worth {m[..., 7].mean():.3f} {m[..., 7].std():.3f} | x {np.round(x.mean(0)[:4], 2)} {np.round(x.std(0)[:4], 2)} | moved {np.round(np.abs(x[:, :D] - x[:, D:]).mean(0)[:4], 3)}", flush=True)
