import sys, pickle, os
for k in ("PYTHONPATH",): os.environ.pop(k, None)
import numpy as np; sys.path.insert(0, "/tmp/claude-0/s/727497978870/scratchpad/tongue/lib")
from scipy.linalg import eigh   # noqa: E402
R = pickle.load(open(sys.argv[1], "rb")); kinds = lambda r: "pictures" if "picture" in r[1] else "readings" if "readings" in r[1] else "others"
share = lambda a, b: 2 * (a * b).sum() / max((a * a).sum() + (b * b).sum(), 1e-9)                # noqa: E731
print("what the levels say within a stretch, the same through other wires (means of worlds alike): the hand's slots | the others; and where a stretch lies on the whole")
for kind in ("pictures", "readings", "others"):
    rs = [r for r in R if kinds(r) == kind]
    if not rs: continue
    line = []
    for l in range(3):
        w = {}
        for r in rs:
            s = r[2]; a, b = r[5][l][s], r[6][l][s]; a, b = a - a.mean(0), b - b.mean(0); w.setdefault(r[0], []).append((share(a[:, :32], b[:, :32]), share(a[:, 32:], b[:, 32:])))
        m = np.array([np.mean(x, 0) for x in w.values()]).mean(0); A, B = (np.stack([r[i][l][r[2]].mean(0) for r in rs]) for i in (5, 6)); c = np.concatenate([A, B]).mean(0); line.append(f"level {l}: {m[0]:.2f} | {m[1]:.2f}, whole {share(A - c, B - c):.2f}")
    print(f"  {kind:9s} ({len({r[0] for r in rs})} worlds, {len(rs)} stretches)  " + "   ".join(line))
rng = np.random.default_rng(0)
for kind in ("pictures", "readings"):
    rs = [r for r in R if kinds(r) == kind]; worlds = sorted({r[0] for r in rs}); found = []
    for rep in range(8):
        half = set(rng.permutation(worlds)[: len(worlds) // 2]); cov = []
        for train in (True, False):
            V = np.zeros((384, 384)); C = np.zeros((384, 384))
            for r in rs:
                if (r[0] in half) != train: continue
                s = r[2]; a, b = r[3][s], r[4][s]; a, b = a - a.mean(0), b - b.mean(0); q = 1 / max((a * a).sum() + (b * b).sum(), 1e-9); V += q * (a.T @ a + b.T @ b); C += q * (a.T @ b + b.T @ a)
            cov.append((V, C))
        (V, C), (V2, C2) = cov; e, w = eigh(C, V + 3e-3 * np.trace(V) / 384 * np.eye(384)); w = w[:, ::-1]; v2 = np.einsum("ij,ik,kj->j", w, V2, w); c2 = np.einsum("ij,ik,kj->j", w, C2, w); v1 = np.einsum("ij,ik,kj->j", w, V, w)
        found.append((e[::-1], c2 / np.maximum(v2, 1e-12), v2 / np.maximum(v1, 1e-12) ))
    f = np.array(found).mean(0); print(kind, len(worlds), "worlds; directions of the sum in the order in which they are common where they were found; there, and in other worlds, and how loud they are there against where they were found")
    for lo, hi in ((0, 4), (4, 8), (8, 16), (16, 32), (32, 64), (64, 128), (128, 256)): print(f"   {lo:3d}-{hi:3d}: {f[0, lo:hi].mean():.2f}  {f[1, lo:hi].mean():+.2f}  {np.median(f[2, lo:hi]):.2f}")
