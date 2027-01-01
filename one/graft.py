"""A slow file with another eye in it: weights, their mean and the running numbers. argv: SLOW EYE OUT"""
import os, sys, pickle; open("/proc/self/oom_score_adj", "w").write("960"); sys.path.insert(0, "/tmp/claude-0/s/727497978870/scratchpad/ways/hands")
import numpy as np, torch
s, eye = (pickle.load(open(p, "rb")) for p in sys.argv[1:3]); slow = s["slow"]; hit = set()
for part in ("weight", "mean", "buffer"):
    for n in eye:
        if n in slow[part]:
            old = slow[part][n]; new = torch.from_numpy(eye[n]) if torch.is_tensor(old) else np.asarray(eye[n]); assert tuple(new.shape) == tuple(old.shape), n; slow[part][n] = new; hit.add(n)
print("taken over", len(hit), "of", len(eye), "left:", [n for n in eye if n not in hit]); pickle.dump({k: v for k, v in s.items()}, open(sys.argv[3], "wb"))
