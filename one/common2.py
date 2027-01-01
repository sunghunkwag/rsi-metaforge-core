"""The same directions found on the memory (many worlds) and asked on what was laid aside. argv: PROGRAM SLOW CHECKPOINT ASIDE(common.pkl) [--mean]"""
import os, sys, pickle, time
os.nice(15); open("/proc/self/oom_score_adj", "w").write("960")
for c in ("LRU_CACHE_CAPACITY", "ONEDNN_PRIMITIVE_CACHE_CAPACITY"): os.environ.setdefault(c, "1")
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path.insert(0, S + "tongue"); sys.path.insert(0, sys.argv[1])
import numpy as np, torch   # noqa: E402
torch.set_num_threads(1); torch.set_grad_enabled(False)
import wires as W   # noqa: E402
from studies.liquid_mind import aside as A   # noqa: E402
from studies.liquid_mind.memory import T   # noqa: E402
from studies.liquid_mind.mind import Mind, SIGHT   # noqa: E402
slow = A.slow_of(sys.argv[2], "--mean" in sys.argv); mind = Mind(); A.put_on(mind, slow["slow"] if "slow" in slow else slow); mind.eval()
kept = pickle.load(open(sys.argv[3], "rb")); mem = kept["memory"]; mem = mem.visits if hasattr(mem, "visits") else mem["visits"]; began = time.time(); dice = np.random.default_rng(3)
def seen(x, where):
    key = np.flatnonzero(x[0].any(1)); ch = (x[1:] != x[:-1]).any(2); t, i = np.nonzero(ch); n = len(x[0]) ** -.5
    f = lambda p, w: mind.give(mind.look(torch.from_numpy(p), torch.from_numpy(w))) if len(p) else torch.zeros(0, SIGHT)    # noqa: E731
    base = f(x[0, key], where[key]).sum(0); d = torch.zeros(T, SIGHT).index_add(0, torch.from_numpy(t), f(x[t + 1, i], where[i]) - f(x[t, i], where[i])); return ((base + d.cumsum(0)) * n).numpy()
keys = [(v, k) for v in mem for k in mem[v]]; dice.shuffle(keys); M = {q: [np.zeros((384, 384)) for _ in range(2)] for q in ("pictures", "readings")}; per, n = {}, dict(pictures=0, readings=0)
for v, k in keys:
    if time.time() - began > float(os.environ.get("SECONDS_", 80)): break
    r = mem[v][k]; name = r["name"]
    if per.get(name, 0) >= 6: continue
    kinds = W.sheets(r); kk = {c for c, _ in kinds}; q = "pictures" if "picture" in kk else "readings" if "readings" in kk else None
    if q is None or n[q] > 1.5 * min(n.values()) + 20: continue
    x = W.laid_out(r); y = W.rewired(x, kinds, r["where"], dice); s = r["sure"].astype(bool)
    if s.sum() < 20: continue
    a, b = seen(x, r["where"])[s], seen(y, r["where"])[s]; a, b = (a - a.mean(0)).astype(np.float64), (b - b.mean(0)).astype(np.float64); z = (a * a).sum() + (b * b).sum()
    if z < 1e-7: continue
    per[name] = per.get(name, 0) + 1; n[q] += 1; M[q][0] += (a.T @ a + b.T @ b) / z; M[q][1] += (a.T @ b + b.T @ a) / z
print(n, len(per), "worlds in memory", round(time.time() - began), "s"); pickle.dump((M, n), open(S + "one/common2.pkl", "wb"))
sys.path.insert(0, S + "tongue/lib"); from scipy.linalg import eigh   # noqa: E402
R = pickle.load(open(sys.argv[4], "rb")); test = {q: [np.zeros((384, 384)) for _ in range(2)] for q in M}
for r in R:
    q = "pictures" if "picture" in r[1] else "readings" if "readings" in r[1] else None
    if q is None: continue
    s = r[2]; a, b = r[3][s].astype(np.float64), r[4][s].astype(np.float64); a, b = a - a.mean(0), b - b.mean(0); z = (a * a).sum() + (b * b).sum()
    if z > 1e-9: test[q][0] += (a.T @ a + b.T @ b) / z; test[q][1] += (a.T @ b + b.T @ a) / z
for label, tr in (("pictures", ("pictures",)), ("readings", ("readings",)), ("both", ("pictures", "readings"))):
    V, C = (sum(M[q][i] / n[q] for q in tr) for i in (0, 1))
    for ridge in (3e-3, 3e-2):
        e, w = eigh(C, V + ridge * np.trace(V) / 384 * np.eye(384)); w = w[:, ::-1]; e = e[::-1]
        for q in tr:
            V2, C2 = test[q]; v1, v2, c2 = (np.einsum("ij,ik,kj->j", w, m, w) for m in (M[q][0] / n[q], V2 / max(np.trace(V2), 1e-9), C2 / max(np.trace(V2), 1e-9)))
            print(f"{label}, asked in {q}, ridge {ridge}: " + "  ".join(f"{lo}-{hi}: {e[lo:hi].mean():.2f} -> {c2[lo:hi].sum() / v2[lo:hi].sum():+.2f} (loud {np.median(v2[lo:hi] / v1[lo:hi]):.1f})" for lo, hi in ((0, 4), (4, 8), (8, 16), (16, 32), (32, 64), (64, 128), (128, 256))))
