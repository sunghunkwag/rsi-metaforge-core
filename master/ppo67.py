"""A hand that practises one body at the engine's own speed, on what it does itself: how far does it come, and how soon? Uneven time, moves that wait, other laws again and again, as in the life; the wires are its own.
argv: PROGRAM NAME OUT MOMENTS(millions) ; env NICE WORLDS=64 LAWS=4 LONG=128 WIDE=128 RENEW=400000 (moments until other laws) SEED EPOCHS=4 BATCH=1024 KEEN=3e-4"""
import os, sys, time, pickle, zlib
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("950"); program, name, out, most = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]) * 1e6; sys.path.insert(0, program); sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
    from studies.liquid_mind import practice as P, forks
    torch.set_num_threads(1); seed = int(E("SEED", 0)); torch.manual_seed(seed); d = np.random.default_rng(seed); N, LAWS, T, W, RENEW = int(E("WORLDS", 64)), int(E("LAWS", 4)), int(E("LONG", 128)), int(E("WIDE", 128)), float(E("RENEW", 4e5)); weigh = (1., -1.27); GAMMA, LAM = .99, .95; root = zlib.crc32(name.encode()) % (1 << 20)
    class Two(nn.Module):
        def __init__(s, i, o, small):
            super().__init__(); s.a, s.b, s.c = nn.Linear(i, W), nn.Linear(W, W), nn.Linear(W, o)
            for l, g in ((s.a, 2 ** .5), (s.b, 2 ** .5), (s.c, small)): nn.init.orthogonal_(l.weight, g); nn.init.zeros_(l.bias)
        def forward(s, x): return s.c(F.silu(s.b(F.silu(s.a(x)))))
    class Life:
        """Worlds side by side, with what a hand feels in them."""
        def __init__(s, seed, worlds, laws, know):
            s.g = P.Ground(name, worlds, laws, seed); s.n, s.J, s.D = s.g.n, s.g.joints, s.g.x.shape[1]; s.x = s.last = np.concatenate([s.g.x, np.zeros((s.n, P.CAME))], 1); s.did = np.zeros((s.n, 6, s.J)); s.wait = d.choice(P.WAITS, s.n, p=P.WAIT); s.clock, s.dt, s.h = d.random(s.n), 1., know; s.unit = 1.
        def felt(s): return s.h.feel(s.x, (s.x - s.last) / s.dt ** .5, s.clock, s.did, s.dt, s.wait)
        def step(s, a):
            s.did = np.concatenate([a[:, None], s.did[:, :-1]], 1); ticks, gain, cost, over, cut = s.g.step(s.did[np.arange(s.n), s.wait].astype(np.float32)); got = gain * weigh[0] + cost * weigh[1]; new = s.g.anew
            came = P.tasted(s.x[:, s.D:], got / s.unit, ticks, new); x = np.concatenate([s.g.x, came], 1); s.last = np.where(new[:, None], x, s.x); s.x, s.dt, s.clock = x, float(ticks), s.clock + ticks / s.h.beat; s.did[new, 1:] = 0
            return ticks, got, over, cut, s.g.gone.copy()
        def close(s): s.g.close()
    forks.Brood.here = forks.Brood(); t0 = time.time(); g = P.Ground(name, 8, 1, 1); D, J = g.x.shape[1], g.joints; g.close(); know = P.Hand(D, J, d); know.beat = 20.; hand, judge = Two(know.feels, J, .01), Two(know.feels, 1, 1.); loud = nn.Parameter(torch.full((J,), -.5)); keen = float(E("KEEN", 3e-4)); opt = torch.optim.Adam([*hand.parameters(), loud, *judge.parameters()], keen, eps=1e-5)
    def ask(many=int(E('MANY', 64)), laws=8, long=512, seed=77, still=False):
        """What the hand brings a moment in worlds with laws it has not practised in, from their first moment on."""
        l = Life(root + seed, many, laws, know); l.unit = unit; r = np.zeros((long, l.n))
        with torch.no_grad():
            for t in range(long): _, r[t], *_ = l.step(P.quarters(np.tanh(hand(torch.from_numpy(l.felt())).numpy())) if not still else np.zeros((l.n, l.J)))
        l.close(); return r
    var, ret, unit, lived, life, tale, spent, k = 1., None, 1., 0, None, [], [0., 0.], 0; next_ = 0.; first = 0.; still = float(ask(still=True).mean())
    kept = time.time()
    while not os.path.exists(out + ".stop"):
        if time.time() - t0 > float(E('SPELL', 1200)): most = min(most, lived)
        if lived >= next_ or lived >= most:
            r = ask(); tale.append((lived, time.time() - t0, r.astype(np.float32))); pickle.dump({"name": name, "tale": tale, "hand": {n: p.detach().numpy() for n, p in hand.state_dict().items()}, "judge": {n: p.detach().numpy() for n, p in judge.state_dict().items()}, "still": still, "know": know.keep(), "unit": unit, "loud": loud.detach().numpy()}, open(out, "wb")); next_ = min([1e6 * float(q) for q in ('.12,.25,.5' if E('ASK') == '0.5' else E('ASK', '0,.06,.12,.25,.5,1,2,3,4,6,8,10,1000')).split(',') if 1e6 * float(q) > lived] or [1e18])
            print(f"{name} {lived / 1e6:6.2f} M, {time.time() - t0:5.0f} s (engine {spent[0]:.0f}, lessons {spent[1]:.0f}) | a moment brings {r.mean():.4g}, second half {r[256:].mean():.4g} (standing still {still:.4g}) | loud {float(loud.exp().mean()):.2f}", flush=True)
        elif time.time() - kept > 120 and tale: kept = time.time(); pickle.dump({"name": name, "tale": tale, "hand": {n: p.detach().numpy() for n, p in hand.state_dict().items()}, "judge": {n: p.detach().numpy() for n, p in judge.state_dict().items()}, "still": still, "know": know.keep(), "unit": unit, "loud": loud.detach().numpy(), "lived": lived}, open(out + ".now", "wb")); os.replace(out + ".now", out)
        if lived >= most: break
        if life is None or lived >= renew:
            if life is not None: life.close()
            life = Life(root + 1000 + k, N, LAWS, know); k += 1; renew = lived + RENEW; ret = np.zeros(life.n)
        n = life.n; X, A, L, R, G, V, ON, end = np.zeros((T, n, know.feels), np.float32), np.zeros((T, n, J), np.float32), np.zeros((T, n)), np.zeros((T, n)), np.zeros((T, n)), np.zeros((T + 1, n)), np.zeros((T, n), bool), np.zeros((T, n)); GONE = np.zeros((T + 1, n), bool); a0 = time.time(); xs, cs = [], []
        with torch.no_grad():
            for t in range(T):
                x = life.felt(); X[t] = x; q = torch.from_numpy(x); mu = torch.tanh(hand(q)); s = loud.exp(); a = mu + s * torch.randn_like(mu); L[t] = (-.5 * ((a - mu) / s) ** 2 - loud).sum(1).numpy(); A[t] = a.numpy(); V[t] = judge(q)[:, 0].numpy(); ON[t] = ~life.g.gone; GONE[t] = life.g.gone; was = life.x[:, :].copy(); dt0 = life.dt
                ticks, got, over, cut, gone = life.step(P.quarters(A[t])); xs.append(life.x.copy()); cs.append(np.where(life.g.anew[:, None], 0, (life.x - was) / ticks ** .5)); ret = ret * GAMMA ** ticks + got; var += .002 * (np.mean(ret ** 2) - var) if lived else 0; R[t] = got; G[t] = GAMMA ** ticks * ~(cut & ~over); end[t] = (cut & ~over) * GAMMA ** ticks
            V[T] = judge(torch.from_numpy(life.felt()))[:, 0].numpy(); GONE[T] = life.g.gone; begun = np.concatenate([V[1:T + 1][GONE[:T]], [first]]); first = float(begun.mean()) if len(begun) > 1 else first; V[T][GONE[T]] = GAMMA * first
        if not lived: var = max(np.mean(ret ** 2), 1e-12)
        unit = max(var, 1e-12) ** .5; life.unit = unit; know.know(np.concatenate(xs), np.concatenate(cs)); r = np.clip(R / unit, -10, 10); adv, last = np.zeros((T, n)), np.zeros(n)
        for t in range(T - 1, -1, -1):
            V[t] = np.where(GONE[t], r[t] + G[t] * V[t + 1], V[t]); last = np.where(GONE[t], G[t] * last, r[t] + G[t] * V[t + 1] + end[t] * V[t] - V[t] + G[t] * LAM * last); adv[t] = last
        lived += T * n; a1 = time.time(); on = torch.from_numpy(np.flatnonzero(ON.ravel())); X, A, L, adv, goal = (torch.from_numpy(z.reshape(T * n, -1).astype(np.float32))[on] for z in (X, A, L, adv, adv + V[:T])); L, adv, goal = L[:, 0], adv[:, 0], goal[:, 0]; stop = False; B = int(E("BATCH", 256))
        for e in range(int(E("EPOCHS", 10))):
            for i in torch.randperm(len(X)).split(B):
                if len(i) < B // 2: continue
                mu = torch.tanh(hand(X[i])); lp = (-.5 * ((A[i] - mu) / loud.exp()) ** 2 - loud).sum(1); ratio = (lp - L[i]).exp(); z = adv[i]; z = (z - z.mean()) / (z.std() + 1e-6); loss = -torch.min(ratio * z, ratio.clamp(.8, 1.2) * z).mean() + .5 * F.smooth_l1_loss(judge(X[i])[:, 0], goal[i]) - .002 * loud.sum()
                opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_([*hand.parameters(), loud, *judge.parameters()], 1.); opt.step(); loud.data.clamp_(-2.3, 0.); kl = float((L[i] - lp.detach()).mean())
            if kl > .03: break
        for q in opt.param_groups: q["lr"] = float(np.clip(q["lr"] * (.8 if kl > .02 else 1.1 if kl < .008 else 1.), 5e-5, 1.5e-3))
        spent[0] += a1 - a0; spent[1] += time.time() - a1
    print("end", flush=True)
