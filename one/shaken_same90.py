"""Do the shaken looks of the learner hold the mended sums? argv: NAME"""
import sys, os, numpy as np, torch
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [S + "one"]; torch.set_num_threads(1)
import hand90 as H, shaken90 as Z, hand67 as h
f = S + "one/held/looks/" + sys.argv[1] + ".pkl"; a, b = Z.Shaken(f), h.Looks(f)
print(sys.argv[1], "farthest apart, by what is summed:", " ".join(f"{k}:{float((a.all[k] - b.all[k]).abs().max() / (b.all[k].abs().max() + 1e-30)):.1e}" for k in h.KEYS)); a.shake(16, np.random.default_rng(1)); print("shaken:", all(torch.isfinite(v).all() for v in a.all.values()))
