"""The same on what was lived in packs (near): new visits with their own looks, by the age of the visit; the looks are those of the same visit so far, as it is in a real visit. argv: PROGRAM NET.pkl DIR(with looks, near) NAMES.."""
import os, sys, pickle
if __name__ == "__main__":
    open("/proc/self/oom_score_adj", "w").write("970"); program, path, at, *names = sys.argv[1:]; S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [program, S + "one"]; sys.dont_write_bytecode = True
    import numpy as np, torch
    import hand74 as h
    torch.set_num_threads(1); k = pickle.load(open(path, "rb")); net = h.One(); net.load_state_dict({n: torch.from_numpy(v) for n, v in k["net"].items()}); f_ = lambda a: torch.from_numpy(np.array(a))
    for name in names:
        f = name.replace("/", "_") + ".pkl"; D, J, much = map(int, open(f"{at}/near/{f}.size").read().split()); s = h.Lived(f"{at}/near/{f}", D, J, much); raw = pickle.load(open(f"{at}/looks/{f}", "rb")); rows = raw["looks"]; first = min(r["visit"] for r in rows); out = {}
        for v in range(min(s.full(), len({r["visit"] for r in rows}))):
            mine = sorted([r for r in rows if r["visit"] - first == v], key=lambda r: r["age"]); sums = None; x = f_(s.x[v]); m = f_(s.m[v]); did = f_(s.q[v]).float() / 50; label = f_(s.r[v]).float() / 125; still = torch.from_numpy(np.sqrt((np.asarray(s.x[v, :8, :D], np.float64) ** 2).mean(0)).astype(np.float32))[None, None]
            for i, r in enumerate(mine):
                one = h.look(r["x0"], r["mean"], r["off"], r["hands"] / 4, r["g"], r["alive"], r["over"], r["ticks"]); one.update({"T": np.stack([one["S"][6], one["S"][:6].sum(0)])[..., None] * one["x1"]} if D * D * J <= h.MOST_T else {}); one.update({f(k): v for k in ("gx", "yx", "hg", "hy") for f, v in ((lambda k: "P" + k, np.outer(one[k], one["x1"])), (lambda k: "Q" + k, one[k] ** 2))}); sums = one if sums is None else {n: sums[n] + one[n] for n in one}; a, b = r["age"], mine[i + 1]["age"] if i + 1 < len(mine) else h.VISIT
                with torch.no_grad(): *t, units = h.tell({n: torch.from_numpy(q)[None] for n, q in sums.items()}, D, J); codes = net.codes(*t); g = h.shown(units, x[None, a:b, :D], x[None, a:b, D:], m[None, a:b, 0], m[None, a:b, 1], m[None, a:b, 2:4], m[None, a:b, 4], torch.arange(a, b)[None].float(), still, m[None, a:b, 5:7]); does, _ = net(codes, *g[:3], did[None, a:b], g[3])
                out.setdefault(a, []).append(float(((does[0] - label[a:b]) ** 2).mean()))
        print(f"{name:26s} " + " ".join(f"{a}:{np.mean(q):.3f}" for a, q in sorted(out.items())) + f" | mean {np.mean([np.mean(q) for q in out.values()]):.3f}", flush=True)
