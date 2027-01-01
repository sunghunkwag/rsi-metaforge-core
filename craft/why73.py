"""What leads the one hand astray: what it has heard of the body, or where it stands? States of one visit with the sums of another of the same wires. argv: PROGRAM NET RECORDS.pkl"""
import sys, pickle
sys.path.insert(0, sys.argv[1]); import numpy as np; from studies.liquid_mind import craft as K
net = K.Craft(pickle.load(open(sys.argv[2], "rb"))["net"]); every = pickle.load(open(sys.argv[3], "rb")); cache = {}
def off(r, sums, key):
    if sums is None: return np.nan
    if key not in cache: known, units = K.tell(sums); cache[key] = (net.wired(known), units)
    g = K.Guide(net, 4, r["x"].shape[1], r["did"].shape[2], (1., -1.27), np.random.default_rng(0)); g.wires, g.units = cache[key]
    for k in ("x", "was", "did", "came", "fresh", "clock", "best", "leans", "told", "still", "seen", "dt"): setattr(g, k, r[k])
    return float(((g.does()[0] - r["label"]) ** 2).mean())
for name, v in sorted({k[:2] for k in every}):
    a, b = (every[name, v, w][0] for w in ("seldom", "teacherseldom")); print(name, "visit", v, "looks", [every[name, v, w][1][3][1] for w in ("seldom", "teacherseldom")]); last = {"a": [r["sums"] for r in a if r["sums"] is not None][-1], "b": [r["sums"] for r in b if r["sums"] is not None][-1]}
    for what, rows, mine, other in (("where the one hand led", a, "a", "b"), ("where the teacher led", b, "b", "a")):
        out = []
        for q in range(8):
            part = [(i, r) for i, r in enumerate(rows) if i // 64 == q and i % 8 == 3]; same = {"a": a, "b": b}[other]
            out.append([np.nanmean([off(r, r["sums"], (mine, name, v, float(r["sums"]["one"][0]) if r["sums"] is not None else -1)) for _, r in part]), np.nanmean([off(r, last[other], (other, name, v, "end")) for _, r in part]), np.nanmean([off(r, same[i]["sums"] if i < len(same) else None, (other, name, v, float(same[i]["sums"]["one"][0]) if i < len(same) and same[i]["sums"] is not None else -1)) for i, r in part]), np.nanmean([off(r, last[mine], (mine, name, v, "end")) for _, r in part])])
        for n, x in zip(("its own looks so far", "all looks of the other visit", "the other's looks so far", "all its own looks"), np.array(out).T): print(f"   {what:24s} with {n:30s}", np.round(x, 2))
