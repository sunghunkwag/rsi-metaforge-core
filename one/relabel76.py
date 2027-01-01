"""The word of the teacher in what was put down, anew: at every place that of the best way of seeing the body (ways76.py). argv: PROGRAM TEACHER.pkl.. ; env CHECK=1 (writes nothing: how far off the teacher reckoned anew is from what stands there) STORES=dirs:with:colons"""
import os, sys, time
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [sys.argv[1], S + "one"]; sys.dont_write_bytecode = True
import numpy as np, torch, hand67 as h, even76 as v, ways76 as w
torch.set_num_threads(1); check = os.environ.get("CHECK") == "1"; stores = os.environ.get("STORES", ":".join(S + "one/" + q for q in ("k3/store", "g67/near", "p68/near", "p72/near", "r76/near"))).split(":")
for path in sys.argv[2:]:
    f = os.path.basename(path); ways = w.ways(f)
    if len(ways) == 1 and not check: continue
    te, t0 = v.Teacher(path), time.time()
    for q in stores:
        if not os.path.exists(f"{q}/{f}.size") or not os.path.exists(f"{q}/{f}.n"): continue
        D, J, much = map(int, open(f"{q}/{f}.size").read().split()); st = h.Lived(f"{q}/{f}", D, J, much); full = st.full(); pick = np.linspace(0, full - 1, min(full, 24)).astype(int); wide = float(np.array(st.m[pick])[:, :, 7].std()) if full else 1.; far, off, how = [], [], np.zeros(len(ways))
        for a in range(0, full, 16):
            i = np.arange(a, min(a + 16, full)); X, M, Q, W = np.array(st.x[i]).reshape(-1, 2 * D).astype(float), np.array(st.m[i]).reshape(-1, 8).astype(float), np.array(st.q[i]).reshape(-1, 5, J)[:, :3] / 50., np.repeat(np.array(st.w[i]), h.VISIT).astype(int); ok = M[:, 0] > 0; each = []
            for c in ways: y, z = np.zeros((len(X), J)), np.zeros(len(X)); y[ok], z[ok] = te.words(X[ok, :D], X[ok, D:], M[ok, 2:4] / te.unit, Q[ok], M[ok, 0], M[ok, 1], W[ok], c); each.append((y, z))
            old = np.array(st.r[i]).reshape(-1, J) / 125.; far.append(((each[0][0] - old) ** 2)[ok].mean()); off.append(np.abs(each[0][1] - M[:, 7])[ok].mean() / (np.abs(M[ok, 7]).mean() + 1e-12)); last = np.array(st.q[i]).reshape(-1, 5, J)[:, 0] / 50.; y, z, k = w.best(each, last, wide); how += np.bincount(k[ok], minlength=len(ways))
            if not check: st.r[i] = np.rint(125 * y).reshape(len(i), h.VISIT, J); m = np.array(st.m[i]); m[..., 7] = z.reshape(len(i), h.VISIT); st.m[i] = m
        print(f"{f[:-4]} {q[len(S) + 4:]}: {full} rows, what stood there is {np.mean(far):.4f} from the teacher's own word, its worth {np.mean(off):.3f}; taken {np.round(how / how.sum(), 2)} | {time.time() - t0:.0f} s", flush=True)
