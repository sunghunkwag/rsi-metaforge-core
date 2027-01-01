import os, sys, time
sys.path[:0] = ["/tmp/claude-0/s/727497978870/scratchpad/ways/next55", "/tmp/claude-0/s/727497978870/scratchpad/one"]; sys.dont_write_bytecode = True
import numpy as np, torch
import hand64 as h
torch.set_num_threads(1); net = h.One(); how = sys.argv[1] if len(sys.argv) > 1 else "f32"; r = lambda *k: torch.randn(*k)
for D, J in ((11, 3), (39, 4), (72, 2), (111, 8)):
    for B in (32, 64):
        A = np.zeros(5); n = 4
        with torch.autocast("cpu", torch.bfloat16, enabled=how == "bf16"):
            for i in range(n + 1):
                a = 160; z, w, did, luck, more, stats = r(B, a, D), r(B, a, D), r(B, a, 4, J), r(B, a, 4, J), r(B, a, h.MORE), r(B, D, h.STAT); b = time.process_time(); t = h.Ties(B, D, J); t.hear(z, w, did, luck, more[..., 3:5]); c = time.process_time(); x = t.tell(stats); e = time.process_time(); k = net.codes(*x); f = time.process_time(); m = 24; y = net(k, z[:, :m], w[:, :m], z[:, :m], did[:, :m], more[:, :m]); g = time.process_time(); (y.float() ** 2).mean().backward(); q = time.process_time()
                if i: A += np.array([c - b, e - c, f - e, g - f, q - g])
        print(how, D, J, B, "hear {:.0f} tell {:.0f} codes {:.0f} hand {:.0f} backward {:.0f} us a visit".format(*(A / n / B * 1e6)), f"| in all {A.sum() / n / B * 1e6:.0f}", flush=True)
