"""Do crossed lessons go through, and how far off is the hand there? argv: PROGRAM NET NAMES.."""
import os, sys, pickle, time
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [sys.argv[1], S + "one"]; sys.dont_write_bytecode = True
import numpy as np, torch, hand80 as h, shaken76 as sh
torch.set_num_threads(1); k = pickle.load(open(sys.argv[2], "rb")); net = h.One(); net.load_state_dict({n: torch.from_numpy(v) for n, v in k["net"].items()}); h.h.d = np.random.default_rng(3)
for f in sys.argv[3:]:
    L = sh.Shaken(f"{S}one/g67/looks/{f}.pkl"); led = h.led_by(f"{S}one/r76/near/{f}.pkl", 300000); head = torch.nn.ModuleList([h.Head(led.D), h.Head(led.J)]); L.places = h.Places([led])
    for c in ("0", "1", ".5"):
        os.environ["CROSS"] = c; t = time.time(); x = [[float(y) for y in h.own_lesson(net, head, L, led, 24, 24)] for _ in range(6)]; print(f, "crossed", c, np.round(np.mean(x, 0), 3), f"{(time.time() - t) / 6:.2f} s", flush=True)
    l, n, v = h.own_lesson(net, head, L, led, 24, 24); (l + .05 * n + .1 * v).backward(); print("  gradients are numbers:", all(torch.isfinite(p.grad).all() for p in net.parameters() if p.grad is not None))
