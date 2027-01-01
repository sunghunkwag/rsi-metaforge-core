import os, sys, time
sys.path[:0] = ["/tmp/claude-0/s/727497978870/scratchpad/ways/next55", "/tmp/claude-0/s/727497978870/scratchpad/one"]; sys.dont_write_bytecode = True
import numpy as np, torch
import hand63 as h
torch.set_num_threads(1); net = h.One(); h.use(net, {}); how = sys.argv[1]
for D, J in ((39, 4), (72, 2)):
    B, T = 256, h.CH; t = h.Ties(B, D, J); r = lambda *k: torch.randn(*k); z, w, did, luck, more, stats = r(B, T, D), r(B, T, D), r(B, T, 4, J), r(B, T, 4, J), r(B, T, h.MORE), r(B, D, 3); t.hear(z, w, did, luck, more[..., 3:5]); x = t.tell()
    with torch.autocast("cpu", torch.bfloat16, enabled=how == "bf16"):
        for _ in range(3): b = time.process_time(); c = net.codes(*x, stats); e = time.process_time(); y = net(c, z, w, did, more); f = time.process_time(); (y.float() ** 2).mean().backward(); g = time.process_time()
    print(how, D, J, f"codes {e - b:.3f} hand {f - e:.3f} backward {g - f:.3f} s for {B} visits", flush=True)
