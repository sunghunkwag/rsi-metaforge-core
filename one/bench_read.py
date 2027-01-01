"""The ways to learn side by side at the same CPU time, over the bodies that all have."""
import pickle, glob, numpy as np
S = "/tmp/claude-0/s/727497978870/scratchpad/one/"; d = {}
for f in glob.glob(S + "bench_*.pkl"): k = pickle.load(open(f, "rb")); d[k["name"]] = k["tale"]
same = set.intersection(*[set(t[0][2]) for t in d.values()]); print(len(same), "bodies")
for n, t in sorted(d.items(), key=lambda x: min(np.mean([r[f][0] for f in same]) for _, _, r in x[1])): print(f"{n:8s} " + " | ".join(f"{s:.0f} s {l}: {np.mean([r[f][0] for f in same]):.4f} {np.mean([r[f][1] for f in same]):.4f} {np.mean([r[f][2] for f in same]):.2f}" for s, l, r in t))
