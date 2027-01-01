"""Do the sturdier lessons run, and is the net the same in use? argv: NAMES.."""
import sys, os, pickle, time; os.nice(19)
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [S + "ways/next55", S + "one"]; sys.dont_write_bytecode = True
import numpy as np, torch, torch.nn as nn; torch.set_num_threads(1); import hand91 as h, shaken90 as Z
k = torch.load(S + "one/k3/all_80.pkl", weights_only=False); net = h.One(); net.load_state_dict(k["mean"]); at = S + "one/k3"
for name in sys.argv[1:]:
    f = name + ".pkl"; D, J, much = k["sizes"][f]; head = nn.ModuleList([h.Head(D), h.Head(J)]); head.load_state_dict(k["heads"][f]); lived = h.Lived(f"{at}/store/{f}", D, J, much); looks = Z.Shaken(S + "one/held/looks/" + f); r = []
    for less, gaps in ((0., 0.), (1., 0.), (0., .1), (0., .3), (1., .1)):
        h.LESS, h.GAPS = less, gaps; h.h.d = np.random.default_rng(7); t = time.time(); x = [h.lesson(net, head, looks, lived, 12, 48) for _ in range(4)]; sum(l + .05 * n + .1 * v for l, n, v in x).backward(); r.append(f"{less:.0f}/{gaps:.1f}: off {np.mean([float(q[0]) for q in x]):.3f} named {np.mean([float(q[1]) for q in x]):.2f} ({time.time() - t:.1f} s)")
    with torch.no_grad(): h.h.d = np.random.default_rng(7); h.LESS = 0.; y = np.mean([float(h.lesson(net, head, looks, lived, 12, 48)[0]) for _ in range(4)])
    print(name, " | ".join(r), f"| in use {y:.3f}", flush=True)
