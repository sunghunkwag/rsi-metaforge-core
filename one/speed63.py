import os, sys, time
sys.path[:0] = ["/tmp/claude-0/s/727497978870/scratchpad/ways/next55", "/tmp/claude-0/s/727497978870/scratchpad/one"]; sys.dont_write_bytecode = True
import numpy as np, torch
import hand63 as h
torch.set_num_threads(1); net = h.One(); h.use(net, {}); print(sum(p.numel() for p in net.parameters()), "numbers")
for D, J in ((11, 3), (39, 4), (72, 2), (111, 8)):
    B, T = 128, h.CH; t = h.Ties(B, D, J); r = lambda *k: torch.randn(*k); z, w, did, luck, more, stats = r(B, T, D), r(B, T, D), r(B, T, 4, J), r(B, T, 4, J), r(B, T, h.MORE), r(B, D, 3); t.hear(z, w, did, luck, more[..., 3:5])
    for _ in range(2): a = time.process_time(); x = t.tell(); b = time.process_time(); c = net.codes(*x, stats); e = time.process_time(); y = net(c, z, w, did, more); f = time.process_time(); (y ** 2).mean().backward(); g = time.process_time(); t.hear(z, w, did, luck, more[..., 3:5]); k = time.process_time()
    print(D, J, f"tell {b - a:.3f} codes {e - b:.3f} hand {f - e:.3f} backward {g - f:.3f} hear {k - g:.3f} s for {B} visits, {(k - a) / B / T * 1e6:.0f} us a moment", flush=True)
