"""What is left of a practised hand that knows its wires but measures every reading only by what the visit has shown so far. argv: PROGRAM HAND.pkl .. ; ways: told everything | by the visit's own mean and spread | by the visit's own size (what is far from nothing keeps its place) | nothing done"""
import os, sys, time, pickle, zlib
if __name__ == "__main__":
    os.nice(int(os.environ.get("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("970"); program, files = sys.argv[1], sys.argv[2:]; sys.path.insert(0, program); sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn.functional as F
    from studies.liquid_mind import practice as P, forks
    forks.Brood.here = forks.Brood(); torch.set_num_threads(1); weigh, T, N = (1., -1.27), 512, int(os.environ.get("WORLDS", 64))
    for path in files:
        try: k = pickle.load(open(path, "rb"))
        except Exception as e: print(path, repr(e)[:80]); continue
        w = {n: torch.from_numpy(np.array(v)) for n, v in k["hand"].items()}; root = zlib.crc32(k["name"].encode()) % (1 << 20); line, t0 = [], time.time()
        for way in ("told", "spread", "size", "still"):
            d = np.random.default_rng([root, 5]); g = P.Ground(k["name"], N, 8, root + 99); n, J, D = g.n, g.joints, g.x.shape[1]; h = P.Hand(D, J, np.random.default_rng(0), k["know"]); x = last = np.concatenate([g.x, np.zeros((n, P.CAME))], 1); did, wait, clock, dt = np.zeros((n, 6, J)), d.choice(P.WAITS, n, p=P.WAIT), d.random(n), 1.; r = np.zeros((T, n)); m, v, q = np.zeros((n, D)), np.zeros((n, D)), np.zeros((n, D)); hm, hv, hq = (np.asarray(h.mean)[:D], np.asarray(h.var)[:D], np.asarray(h.quick)[:D]); size = np.sqrt(hm ** 2 + hv)
            for t in range(T):
                c = t + 1; off = x[:, :D] - m; m += off / c; v += (off * (x[:, :D] - m) - v) / c; ch = (x - last) / dt ** .5; q += (ch[:, :D] ** 2 - q) / max(c - 1, 1); y, cy = x.copy(), ch.copy()
                if way != "told": cy[:, :D] = np.where(q > 0, ch[:, :D] / np.sqrt(np.maximum(q, 1e-12)) * np.sqrt(hq), 0)
                if way == "spread": y[:, :D] = np.where(v > 1e-10, (x[:, :D] - m) / np.sqrt(np.maximum(v, 1e-12)), 0) * np.sqrt(hv) + hm
                if way == "size": s = np.sqrt(m ** 2 + v); y[:, :D] = np.where(s > 1e-9, x[:, :D] / np.maximum(s, 1e-12) * size, x[:, :D])
                f = torch.from_numpy(h.feel(y, cy, clock, did, dt, wait)); a = P.quarters(torch.tanh(F.linear(F.silu(F.linear(F.silu(F.linear(f, w["a.weight"], w["a.bias"])), w["b.weight"], w["b.bias"])), w["c.weight"], w["c.bias"])).numpy()) if way != "still" else np.zeros((n, J))
                did = np.concatenate([a[:, None], did[:, :-1]], 1); ticks, gain, cost, over, cut = g.step(did[np.arange(n), wait].astype(np.float32)); got = gain * weigh[0] + cost * weigh[1]; new = g.anew; came = P.tasted(x[:, D:], got / k["unit"], ticks, new); z = np.concatenate([g.x, came], 1); last = np.where(new[:, None], z, x); x, dt, clock = z, float(ticks), clock + ticks / h.beat; did[new, 1:] = 0; r[t] = got
            g.close(); line.append(r)
        b = [float(r[128:].mean()) for r in line]; e = [float(r[128:].mean(0).std() / n ** .5) for r in line]; print(f"{k['name']:36s} told {b[0]:9.4g} | spread {b[1]:9.4g} | size {b[2]:9.4g} | still {b[3]:9.4g} (errors {e[0]:.2g} {e[1]:.2g} {e[2]:.2g} {e[3]:.2g}) | share kept: spread {(b[1] - b[3]) / (b[0] - b[3] + 1e-12):+.2f}, size {(b[2] - b[3]) / (b[0] - b[3] + 1e-12):+.2f} | {time.time() - t0:.0f} s", flush=True)
