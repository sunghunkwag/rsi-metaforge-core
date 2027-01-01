"""Does the wider hand do just the same? argv: ALL.pkl WIDER.pkl NAME (env WIDE)"""
import sys, os; os.nice(19)
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [S + "ways/next55", S + "one"]; sys.dont_write_bytecode = True
import numpy as np, torch, torch.nn as nn; torch.set_num_threads(1); import hand67 as h67
r = []
for path, W in ((sys.argv[1], 384), (sys.argv[2], int(os.environ["WIDE"]))):
    h67.W = W; import hand90 as h, shaken93 as Y; k = torch.load(path, weights_only=False); f = sys.argv[3] + ".pkl"; D, J, much = k["sizes"][f]; net = h.One(); net.load_state_dict(k["mean"]); head = nn.ModuleList([h.Head(D), h.Head(J)]); lived = h.Lived(f"{S}one/k3/store/{f}", D, J, much); h67.d = np.random.default_rng(7); looks = Y.Shaken(S + "one/g93/" + f)
    with torch.no_grad(): r.append([float(x) for _ in range(3) for x in (lambda q: (q[0], q[2]))(h.lesson(net, head, looks, lived, 12, 24))])
print(*(" ".join(f"{x:.5f}" for x in q) for q in r), sep=" | ")
