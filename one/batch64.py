"""How many visits in a lesson teach most for the same computing? argv: STOREDIR NAME SECONDS ; ways: visits a lesson : moments of each : pace"""
import os, sys, time
sys.path[:0] = ["/tmp/claude-0/s/727497978870/scratchpad/ways/next55", "/tmp/claude-0/s/727497978870/scratchpad/one"]; sys.dont_write_bytecode = True
import numpy as np, torch, torch.nn as nn
import hand64 as h
torch.set_num_threads(1); at, names, secs = sys.argv[1], sys.argv[2].split(","), float(sys.argv[3]); kept = {}
for f in names: D, J, much = map(int, open(f"{at}/{f}.size").read().split()); kept[f] = h.Kept(f"{at}/{f}", D, J, much)
for way in sys.argv[4:]:
    B, M, keen, AUX = (float(x) for x in way.split(":")); B, M = int(B), int(M); torch.manual_seed(0); d = np.random.default_rng(0); h.d = np.random.default_rng(1); net = h.One(); heads = {f: nn.ModuleList([h.Head(k.D), h.Head(k.J)]) for f, k in kept.items()}; opt = torch.optim.Adam([*net.parameters(), *[p for x in heads.values() for p in x.parameters()]], keen, betas=(.9, .98), eps=1e-6); t0, n, tale, next_ = time.process_time(), 0, [], secs / 4
    while time.process_time() - t0 < secs:
        opt.zero_grad(); k = keen * min(1, (n + 10) / 200); [g.__setitem__("lr", k) for g in opt.param_groups]
        f = names[int(d.integers(len(names)))]
        for j in (int(d.integers(1, 7)), int(d.integers(7, 12))): l, s = h.lesson(net, heads[f], kept[f], B, M, j); ((l + AUX * s) / 2).backward()
        nn.utils.clip_grad_norm_(net.parameters(), 1.); opt.step(); n += 1
        if time.process_time() - t0 > next_:
            next_ += secs / 4
            with torch.no_grad(): r = [np.mean([float(h.lesson(net, heads[f], kept[f], 64, 24, j)[0]) for f in names for _ in range(3)]) for j in (3, 6, 11)]
            tale.append(" ".join(f"{x:.3f}" for x in r))
    print(f"{way}: {n} lessons | off at ages 24 64 384: " + " | ".join(tale), flush=True)
