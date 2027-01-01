"""Is anything that is no number in what the learner knows, in the looks and in what was lived? argv: PROGRAM DIR NAMES.."""
import os, sys, pickle
if __name__ == "__main__":
    program, at, *names = sys.argv[1:]; S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [program, S + "one"]; sys.dont_write_bytecode = True
    import numpy as np, torch, hand67 as h
    for p in ("all.pkl", "all_68.pkl"):
        if os.path.exists(f"{at}/{p}"): k = torch.load(f"{at}/{p}", weights_only=False); print(p, k["lessons"], "lessons; no number in:", [n for n, v in {**k["net"], **{"mean " + n: v for n, v in k["mean"].items()}}.items() if not torch.isfinite(v).all()][:5], [f for f, x in k["heads"].items() if not all(torch.isfinite(v).all() for v in x.values())], [i for i, m in enumerate(k["opt"]["m"]) if not torch.isfinite(m).all()][:5] if "m" in k["opt"] else "")
    for f in names:
        raw = pickle.load(open(f"{S}one/g67/looks/{f}", "rb")); bad = {}
        for i, r in enumerate(raw["looks"]):
            for n, v in r.items():
                v = np.asarray(v)
                if v.dtype.kind == "f" and not np.isfinite(v).all(): bad.setdefault(n, []).append(i)
        big = {n: max(float(np.abs(np.nan_to_num(np.asarray(r[n], float))).max()) for r in raw["looks"]) for n in ("x0", "mean", "off", "g")}; l = h.Looks(f"{S}one/g67/looks/{f}"); print(f, len(raw["looks"]), "looks; no number in", {n: len(v) for n, v in bad.items()}, "sums", [n for n, v in l.all.items() if not torch.isfinite(v).all()], "largest", {n: f"{v:.3g}" for n, v in big.items()})
        for q in (at + "/store", S + "one/g67/near", S + "one/p68/near"):
            if os.path.exists(f"{q}/{f}.size"): s = h.Lived(f"{q}/{f}", *map(int, open(f"{q}/{f}.size").read().split())); n = s.full(); print("   ", q[-12:], n, "visits; no number in", [a for a, v in (("x", s.x[:n]), ("m", s.m[:n])) if not np.isfinite(v).all()], "largest", [f"{float(np.abs(np.nan_to_num(v)).max()):.3g}" for v in (s.x[:n], s.m[:n])] if n else "")
