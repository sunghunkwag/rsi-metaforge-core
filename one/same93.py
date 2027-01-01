"""Does a lesson out of the store on the disk say the same as one out of the older form? argv: NAMES.."""
import sys, os, pickle, time; os.nice(19)
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [S + "ways/next55", S + "one"]; sys.dont_write_bytecode = True
import numpy as np, torch, torch.nn as nn; torch.set_num_threads(1); import hand90 as h, shaken92 as Z, shaken93 as Y
k = torch.load(S + "one/k3/all_80.pkl", weights_only=False); net = h.One(); net.load_state_dict(k["mean"]); at = S + "one/k3"; rss = lambda: int(open("/proc/self/statm").read().split()[1]) * 4096 / 1e6
for name in sys.argv[1:]:
    f = name + ".pkl"; D, J, much = k["sizes"][f]; head = nn.ModuleList([h.Head(D), h.Head(J)]); head.load_state_dict(k["heads"][f]); lived = h.Lived(f"{at}/store/{f}", D, J, much); r = []
    for K, where in ((Z, S + "one/g67/looks/" + f), (Y, S + "one/g93/" + f)):
        looks = K.Shaken(where); h.h.d = np.random.default_rng(7); t = time.process_time()
        with torch.no_grad(): r.append(([float(h.lesson(net, head, looks, lived, 24, 48)[0]) for _ in range(4)], time.process_time() - t, rss()))
    print(name, "| ".join(" ".join(f"{x:.4f}" for x in a) + f" in {b:.1f} s, {c:.0f} MB " for a, b, c in r), flush=True)
