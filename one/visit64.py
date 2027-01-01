"""The one hand in visits of the life, told nothing and trying nothing out, beside today's sixteen tries every eight moments in the very same visits. argv: PROGRAM NET.pkl OUT NAMES.. ; env VISITS=2 FROM=0 LONGV=512 NICE"""
import os, sys, pickle, zlib, time
S = "/tmp/claude-0/s/727497978870/scratchpad/"
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("970"); program, path, out_, names = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]; sys.path[:0] = [program, S + "one"]; sys.dont_write_bytecode = True
    import numpy as np, torch
    from studies.liquid_mind import bodies as B, forks, worlds as W, practice as P
    import hand64 as h
    torch.set_num_threads(1); forks.Brood.here = forks.Brood(); T, weigh = int(E("LONGV", 512)), (1., -1.27); k = pickle.load(open(path, "rb")); net = h.One(); net.load_state_dict({n: torch.from_numpy(np.array(v)) for n, v in k["net"].items()}); all_ = pickle.load(open(out_, "rb")) if os.path.exists(out_) else {}; quick_ = {r["name"]: r["ways"]["quick"] for r in pickle.load(open(S + "spine/run/k8_quick.pkl", "rb"))}
    for name in names:
        quick, line, t0 = quick_.get(name), [], time.time()
        for v in range(int(E("FROM", 0)), int(E("FROM", 0)) + int(E("VISITS", 2))):
            seed = zlib.crc32(name.encode()) % (1 << 20) + 6711 + 7919 * v; p = B.Twin(name, seed, 32, 1); G = np.zeros(T)
            try:
                out, at = W.blank(1, 256), np.arange(1); p.step(None, out, at); x = last = p.readings(); D, J = x.shape[1], p.joints; one, sense, dice = h.Acts(net, 1, D, J, seed), h.Sense(1, D), np.random.default_rng([seed, 9]); did, luck, clock, dt, came, fresh = np.zeros((1, 4, J)), np.zeros((1, 4, J)), dice.random(1), 1., np.zeros((1, P.CAME)), np.zeros(1)
                for t in range(T):
                    z, w, u, more, stats = sense.see(x, last, dt, clock, came, fresh); own = one.moves(z, w, u, more, stats, did, luck); do = P.quarters(own + one.sways(t) * dice.normal(size=own.shape)); did = np.concatenate([do[:, None], did[:, :-1]], 1); luck = np.concatenate([(do - own)[:, None], luck[:, :-1]], 1)
                    p.step(do.astype(np.float32), out, at); G[t] = out["gain"][0] * weigh[0] + out["cost"][0] * weigh[1]; new = np.array([bool(out["ended"][0]) or bool(out["cut"][0])]); now = p.readings(); dt = float(out["dt"][0]); came = P.tasted(came, G[t:t + 1], dt, new); last = np.where(new[:, None], now, x); x, clock, fresh = now, clock + dt / 20., new.astype(float); did[new, 1:] = 0; luck[new, 1:] = 0
            finally: p.close()
            all_[name, v, k["lessons"]] = G
            if quick is not None and v < len(quick): q = np.asarray(quick[v])[:T, 0]; s = np.concatenate([np.asarray(m)[:512].reshape(8, 64, -1).sum(1).ravel() for m in quick]).std() + 1e-9; line.append(f"{G.mean():.4g} | {q.mean():.4g} ({(G.mean() - q.mean()) * 64 / s:+.2f}, second half {(G[256:].mean() - q[256:].mean()) * 64 / s:+.2f})")
            else: line.append(f"{G.mean():.4g}, second half {G[256:].mean():.4g}")
        pickle.dump(all_, open(out_, "wb")); print(f"{name:30s} after {k['lessons']} lessons, one hand | sixteen tries: " + " ; ".join(line) + f" | {time.time() - t0:.0f} s", flush=True)
