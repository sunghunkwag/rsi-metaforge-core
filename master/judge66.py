"""What a place is worth to a practised hand: a judge of the same make, learned from what the hand brings in worlds side by side. argv: PROGRAM HAND.pkl OUT ; env ROUNDS=10 NICE"""
import os, sys, time, pickle, zlib
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("955"); program, path, out = sys.argv[1:4]; sys.path.insert(0, program); sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
    from studies.liquid_mind import practice as P, forks
    torch.set_num_threads(1); forks.Brood.here = forks.Brood(); torch.manual_seed(0); d = np.random.default_rng(5); k = pickle.load(open(path, "rb")); name = k["name"]; w = {n: torch.from_numpy(np.array(v)) for n, v in k["hand"].items()}; weigh, GAMMA, LAM, T, root = (1., -1.27), .99, .95, 256, zlib.crc32(name.encode()) % (1 << 20); t0 = time.time(); judge = opt = None
    net = lambda x: torch.tanh(F.linear(F.silu(F.linear(F.silu(F.linear(x, w["a.weight"], w["a.bias"])), w["b.weight"], w["b.bias"])), w["c.weight"], w["c.bias"])); told = []
    for r_ in range(int(E("ROUNDS", 10))):
        g = P.Ground(name, 64, 4, root + 5000 + r_); n, J, D = g.n, g.joints, g.x.shape[1]; know = P.Hand(D, J, np.random.default_rng(0), k["know"]); unit = k["unit"]
        if judge is None: judge = nn.Sequential(nn.Linear(know.feels, 128), nn.SiLU(), nn.Linear(128, 128), nn.SiLU(), nn.Linear(128, 1)); opt = torch.optim.Adam(judge.parameters(), 1e-3)
        x = last = np.concatenate([g.x, np.zeros((n, P.CAME))], 1); did, wait, clock, dt, sway = np.zeros((n, 6, J)), d.choice(P.WAITS, n, p=P.WAIT), d.random(n), 1., d.normal(size=(n, J)); loud = d.choice([0., .1, .3, .6], n)[:, None]; X, R, G, GONE, V = np.zeros((T + 1, n, know.feels), np.float32), np.zeros((T, n)), np.zeros(T), np.zeros((T + 1, n), bool), np.zeros((T + 1, n))
        for t in range(T + 1):
            f = know.feel(x, (x - last) / dt ** .5, clock, did, dt, wait); X[t], GONE[t] = f, g.gone
            if t == T: break
            with torch.no_grad(): a = net(torch.from_numpy(f)).numpy()
            sway = P.sway(sway, dt, d); do = P.quarters(a + loud * sway); did = np.concatenate([do[:, None], did[:, :-1]], 1); ticks, gain, cost, over, cut = g.step(did[np.arange(n), wait].astype(np.float32)); got = gain * weigh[0] + cost * weigh[1]; new = g.anew; came = P.tasted(x[:, D:], got / unit, ticks, new); now = np.concatenate([g.x, came], 1); last = np.where(new[:, None], now, x); x, dt, clock = now, float(ticks), clock + ticks / know.beat; did[new, 1:] = 0; R[t], G[t] = got / unit, GAMMA ** ticks
        g.close(); on = torch.from_numpy(np.flatnonzero(~GONE[:T].ravel())); Xs = torch.from_numpy(X[:T].reshape(T * n, -1))[on]
        for e in range(4):
            with torch.no_grad(): V = judge(torch.from_numpy(X.reshape(-1, X.shape[-1])))[:, 0].numpy().reshape(T + 1, n).astype(float)
            V[T] = np.where(GONE[T], V[:T].mean(), V[T]); last_ = np.zeros(n); goal = np.zeros((T, n))
            for t in range(T - 1, -1, -1): V[t] = np.where(GONE[t], R[t] + G[t] * V[t + 1], V[t]); last_ = np.where(GONE[t], G[t] * last_, R[t] + G[t] * V[t + 1] - V[t] + G[t] * (1. if e < 2 and not r_ else LAM) * last_); goal[t] = V[t] + last_
            y = torch.from_numpy(goal.reshape(-1).astype(np.float32))[on]; miss = float(((y - torch.from_numpy(V[:T].reshape(-1).astype(np.float32))[on]) ** 2).mean() / y.var().clamp(min=1e-12))
            if e == 0: told.append(1 - miss)
            for _ in range(2):
                for i in torch.randperm(len(y)).split(512): loss = F.smooth_l1_loss(judge(Xs[i])[:, 0], y[i]); opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(judge.parameters(), 1.); opt.step()
    k["judge"] = {n: p.detach().numpy() for n, p in judge.state_dict().items()}; pickle.dump(k, open(out, "wb")); print(f"{name}: how much of what comes it foretells in worlds it has not seen, round by round {' '.join(f'{x:.2f}' for x in told)} | {time.time() - t0:.0f} s", flush=True)
