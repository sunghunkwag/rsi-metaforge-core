"""A practised hand in visits of the life (other wires, laws, delays, uneven time), its wires told, nothing tried, beside today's sixteen tries every eight moments in the very same visits. argv: PROGRAM NAME HAND.pkl OUT ; env VISITS=2 FROM=0 LONGV=512 QUICK=1 (lives today's way too where it is not known) NICE"""
import os, sys, pickle, zlib, time
S = "/tmp/claude-0/s/727497978870/scratchpad/"
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("970"); program, name, path, out_ = sys.argv[1:5]; sys.path.insert(0, program); sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn.functional as F
    from studies.liquid_mind import bodies as B, forks, practice as P, worlds as W
    torch.set_num_threads(1); forks.Brood.here = forks.Brood(); T, C, weigh = int(E("LONGV", 512)), 1, (1., -1.27); k = pickle.load(open(path, "rb")); D, J = len(k["know"]["mean"]) - P.CAME, len(k["loud"]); know = P.Hand(D, J, np.random.default_rng(0), k["know"]); w = {n: torch.from_numpy(np.array(v)) for n, v in k["hand"].items()}
    net = lambda x: torch.tanh(F.linear(F.silu(F.linear(F.silu(F.linear(torch.from_numpy(x), w["a.weight"], w["a.bias"])), w["b.weight"], w["b.bias"])), w["c.weight"], w["c.bias"])).numpy(); got = {}
    for v in range(int(E("FROM", 0)), int(E("FROM", 0)) + int(E("VISITS", 2))):
        seed = zlib.crc32(name.encode()) % (1 << 20) + 6711 + 7919 * v; p = B.Twin(name, seed, 32, C); G = np.zeros(T)
        try:
            out, at = W.blank(C, 256), np.arange(C); p.step(None, out, at); x = [s for _, s in p.sheets]; o = np.concatenate([np.asarray(s.order[0]) + q for s, q in zip(x, np.cumsum([0] + [s.order.shape[1] for s in x[:-1]]))]); u = np.concatenate([np.asarray(s.unit[0]) for s in x]).astype(float); perm, turned, wait = p.perm[0].copy(), p.turned[0].copy(), np.array([int(p.delay[0])])
            def raw(): r = np.zeros((1, D)); r[0, o] = p.readings()[0] / u; return r
            now = np.concatenate([raw(), np.zeros((1, P.CAME))], 1); last, did, clock, dt = now, np.zeros((1, 6, J)), np.zeros(1), 1.
            for t in range(T):
                a = P.quarters(net(know.feel(now, (now - last) / dt ** .5, clock, did, dt, wait))); p.step((a[0, perm] * turned)[None].astype(np.float32), out, at); G[t] = out["gain"][0] * weigh[0] + out["cost"][0] * weigh[1]; ticks = float(out["dt"][0]); new = np.array([bool(out["ended"][0]) or bool(out["cut"][0])]); did = np.concatenate([a[:, None], did[:, :-1]], 1)
                came = P.tasted(now[:, D:], np.array([G[t] / k["unit"]]), ticks, new); y = np.concatenate([raw(), came], 1); last = np.where(new[:, None], y, now); now, dt, clock = y, ticks, clock + ticks / know.beat; did[new, 1:] = 0
        finally: p.close()
        got[v] = G
    quick = {r["name"]: r["ways"]["quick"] for r in pickle.load(open(S + "spine/run/k8_quick.pkl", "rb"))}.get(name); pickle.dump({"name": name, "hand": got, "lived": k["tale"][-1][0]}, open(out_, "wb")); lead = []
    for v, G in got.items():
        if quick is not None and v < len(quick):
            q = np.asarray(quick[v])[:T, 0]; s = np.concatenate([np.asarray(m)[:512].reshape(8, 64, -1).sum(1).ravel() for m in quick]); lead.append((G[16:].mean() - q[16:].mean()) * 64 / (s.std() + 1e-9)); print(f"{name} visit {v}: the practised hand ({k['tale'][-1][0] / 1e6:.2f} M) {G[16:].mean():.4g} a moment, sixteen tries {q[16:].mean():.4g}, {lead[-1]:+.2f} spreads of a stretch", flush=True)
        else: print(f"{name} visit {v}: the practised hand {G[16:].mean():.4g} a moment", flush=True)
