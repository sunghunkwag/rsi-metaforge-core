"""How long lessons take, and how much room, when every sum is made anew. argv: NAMES.."""
import sys, os, pickle, time, resource; os.nice(19)
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [S + "ways/next55", S + "one"]; sys.dont_write_bytecode = True
import numpy as np, torch, torch.nn as nn; torch.set_num_threads(1); import hand90 as h, shaken93 as Z
k = torch.load(S + "one/" + (os.environ.get('ALL') or 'k3/all_80.pkl'), weights_only=False); net = h.One(); net.load_state_dict(k["mean"]); at = S + "one/k3"; rss = lambda: int(open("/proc/self/statm").read().split()[1]) * 4096 / 1e6
for name in sys.argv[1:]:
    f = name + ".pkl"; D, J, much = k["sizes"][f]; head = nn.ModuleList([h.Head(D), h.Head(J)]); head.load_state_dict(k["heads"][f]); lived = h.Lived(f"{at}/store/{f}", D, J, much); a = rss(); looks = Z.Shaken(S + "one/g93/" + f); b = rss(); h.h.d = np.random.default_rng(7); r = []
    for _ in range(4): t = time.process_time(); looks.some(lived.w[np.zeros(24, int)], np.array([1, 1, 2, 2, 3, 4, 6, 8, 12, 16] * 2 + [1, 2, 3, 4])); t1 = time.process_time(); l, n, v = h.lesson(net, head, looks, lived, 24, 24); (l + .05 * n + .1 * v).backward(); r.append((t1 - t, time.process_time() - t1, float(l)))
    r = np.array(r); print(f"{name}: {D} readings, {J} joints, {len(looks.delay)} looks of {len(set(looks.visit.tolist()))} visits in {b - a:.0f} MB | sums {np.median(r[:, 0]):.2f} s, a whole lesson {np.median(r[:, 1]):.2f} s of one core | off {r[:, 2].mean():.3f}", flush=True)
