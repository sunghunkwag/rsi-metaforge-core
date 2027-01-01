import os, sys, time
sys.path[:0] = ["/tmp/claude-0/s/727497978870/scratchpad/ways/next55", "/tmp/claude-0/s/727497978870/scratchpad/one"]; sys.dont_write_bytecode = True
import numpy as np, torch
import hand63 as h
torch.set_num_threads(1); net = h.One(); h.use(net, {}); D, J = 39, 4
for how in ("f32", "bf16"):
    for B in (16, 32, 64, 128, 256):
        T = h.CH; t = h.Ties(B, D, J); r = lambda *k: torch.randn(*k); z, w, did, luck, more, stats = r(B, T, D), r(B, T, D), r(B, T, 4, J), r(B, T, 4, J), r(B, T, h.MORE), r(B, D, 3); t.hear(z, w, did, luck, more[..., 3:5]); x = t.tell(); n = 768 // B; A = [0., 0., 0.]
        with torch.autocast("cpu", torch.bfloat16, enabled=how == "bf16"):
            for i in range(n + 1):
                b = time.process_time(); c = net.codes(*x, stats); e = time.process_time(); y = net(c, z, w, did, more); f = time.process_time(); (y.float() ** 2).mean().backward(); g = time.process_time()
                if i: A[0] += e - b; A[1] += f - e; A[2] += g - f
        print(how, B, " ".join(f"{a / n / B * 1e6:.0f}" for a in A), f"us a visit, in all {sum(A) / n / B * 1e6:.0f}", flush=True)
