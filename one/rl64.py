"""The one hand betters itself by its own practice: it lives whole visits, wired in a way it is not told, sways a little, and what brought more than was to be expected becomes more likely. What was to be expected is said by a judge of each body, which is told everything and is needed for nothing but practice.
argv: PROGRAM OUT INIT.pkl ROUNDS TEACHER.pkl .. ; env NICE WORLDS=64 LAWS=4 KEEN=3e-4 LOUD=.35 GAMMA=.99 EPOCHS=3 BATCH=32 MANY=32 (moments of a visit in a lesson) OLD=1 (weight of the teacher's moves, shrinking) SEED"""
import os, sys, time, pickle, zlib, json
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("955"); program, out, init, rounds, files = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5:]; sys.path[:0] = [program, "/tmp/claude-0/s/727497978870/scratchpad/one"]; sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
    from studies.liquid_mind import practice as P, forks
    import hand64 as h
    forks.Brood.here = forks.Brood(); torch.set_num_threads(int(E("THREADS", 1))); seed = int(E("SEED", 0)); torch.manual_seed(seed); d = np.random.default_rng([66, seed]); N, LAWS, T, LOUD, GAMMA, LAM, EPOCHS, B, MANY, OLD = int(E("WORLDS", 64)), int(E("LAWS", 4)), h.VISIT, float(E("LOUD", .35)), float(E("GAMMA", .99)), .95, int(E("EPOCHS", 3)), int(E("BATCH", 32)), int(E("MANY", 32)), float(E("OLD", 0)); root = lambda f: zlib.crc32(os.path.basename(f).encode()) % (1 << 20)
    net = h.One(); k0 = pickle.load(open(init, "rb")) if os.path.exists(init) else None
    if k0: net.load_state_dict({n: torch.from_numpy(np.array(v)) for n, v in k0["net"].items()})
    opt = torch.optim.Adam(net.parameters(), float(E("KEEN", 3e-4)), eps=1e-5); AGES, NEXT = h.AGES, (*h.AGES[1:], T)
    class Judge(nn.Module):
        def __init__(s, i): super().__init__(); s.a, s.b, s.c = nn.Linear(i, 128), nn.Linear(128, 128), nn.Linear(128, 1); nn.init.zeros_(s.c.weight)
        def forward(s, x): return s.c(F.silu(s.b(F.silu(s.a(x)))))[..., 0]
    class Body:
        def __init__(s, f):
            s.f, q = f, pickle.load(open(f, "rb")); s.name, s.w, s.keep = q["name"], {n: torch.from_numpy(np.array(v)) for n, v in q["hand"].items()}, q["know"]; s.unit, s.J, s.D = q["unit"], len(q["loud"]), len(q["know"]["mean"]) - P.CAME; s.h = P.Hand(s.D, s.J, np.random.default_rng(0), s.keep); s.judge = Judge(s.h.feels + 3); s.opt = torch.optim.Adam(s.judge.parameters(), 1e-3, eps=1e-5); s.var, s.rounds, s.lived = None, 0, 0
        def teacher(s, y): w = s.w; return torch.tanh(F.linear(F.silu(F.linear(F.silu(F.linear(y, w["a.weight"], w["a.bias"])), w["b.weight"], w["b.bias"])), w["c.weight"], w["c.bias"]))
        def live(s, k, asked=False):
            """64 visits side by side; asked: as in the life, without the swaying that is only for practice."""
            g = P.Ground(s.name, N, LAWS if not asked else 8, root(s.f) + 5000 + k); n, J, D = g.n, g.joints, g.x.shape[1]; one, sense = h.Acts(net, n, D, J, k), h.Sense(n, D); x = last = np.concatenate([g.x, np.zeros((n, P.CAME))], 1); did, luck, wait, clock, dt, fresh = np.zeros((n, 6, J)), np.zeros((n, 4, J)), d.choice(P.WAITS, n, p=P.WAIT), d.random(n), 1., np.zeros(n)
            v = s.v = {"z": np.zeros((n, T, D), np.float32), "w": np.zeros((n, T, D), np.float32), "u": np.zeros((n, T, D), np.float32), "did": np.zeros((n, T, 4, J), np.float32), "luck": np.zeros((n, T, 4, J), np.float32), "more": np.zeros((n, T, h.MORE), np.float32), "stats": np.zeros((n, len(AGES), D, h.STAT), np.float32), "mu": np.zeros((n, T, J), np.float32), "a": np.zeros((n, T, J), np.float32), "sd": np.zeros(T, np.float32), "feel": np.zeros((n, T, s.h.feels + 3), np.float32)}; r, tick, gone, cutt = np.zeros((n, T)), np.zeros(T), np.zeros((n, T + 1), bool), np.zeros((n, T), bool); lately = np.zeros(n)
            def felt(t): return np.concatenate([s.h.feel(x, (x - last) / dt ** .5, clock, did, dt, wait), np.full((n, 1), np.log1p(t) / 6), np.full((n, 1), min(t / 160, 1.)), lately[:, None]], 1).astype(np.float32)
            for t in range(T):
                z, w, u, more, stats = sense.see(x[:, :D], last[:, :D], dt, clock, x[:, D:], fresh); own = one.moves(z, w, u, more, stats, did[:, :4], luck); v["feel"][:, t] = felt(t)
                for q, y in (("z", z), ("w", w), ("u", u), ("did", did[:, :4]), ("luck", luck), ("more", more), ("mu", own)): v[q][:, t] = y
                if t in AGES: v["stats"][:, AGES.index(t)] = stats
                sd = max(one.sways(t), LOUD if not asked else 0.); a = own + sd * d.normal(size=own.shape); v["a"][:, t], v["sd"][t], gone[:, t] = a, sd, g.gone; do = P.quarters(a); did = np.concatenate([do[:, None], did[:, :-1]], 1); luck = np.concatenate([(do - own)[:, None], luck[:, :-1]], 1)
                ticks, gain, cost, over, cut = g.step(did[np.arange(n), wait].astype(np.float32)); got = gain * h.weigh[0] + cost * h.weigh[1]; new = g.anew; came = P.tasted(x[:, D:], got / s.unit, ticks, new); now = np.concatenate([g.x, came], 1); last = np.where(new[:, None], now, x); x, dt, clock, fresh = now, float(ticks), clock + ticks / s.h.beat, new.astype(float); did[new, 1:] = 0; luck[new, 1:] = 0; r[:, t], tick[t], cutt[:, t] = got, ticks, cut & ~over; lately += .05 * (np.clip(got / s.unit, -10, 10) - lately)
            gone[:, T] = g.gone; end = felt(T); g.close(); s.r, s.tick, s.gone, s.cutt, s.end = r, tick, gone, cutt, end; return r
        def credit(s):
            """What every moment's move brought beyond what was to be expected."""
            r, n = s.r, len(s.r); ret, mean2 = np.zeros(n), 0.
            for t in range(T): ret = ret * GAMMA ** s.tick[t] + r[:, t]; mean2 += np.mean(ret ** 2) / T
            s.var = mean2 if s.var is None else s.var + .2 * (mean2 - s.var); unit = max(s.var, 1e-12) ** .5; y = np.clip(r / unit, -10, 10)
            with torch.no_grad(): V = s.judge(torch.from_numpy(np.concatenate([s.v["feel"], s.end[:, None]], 1))).numpy().astype(float)
            g = GAMMA ** s.tick; adv, last = np.zeros((n, T)), np.zeros(n); V[:, T] = np.where(s.gone[:, T], V[:, 0], V[:, T])
            for t in range(T - 1, -1, -1):
                G = np.where(s.cutt[:, t], 0, g[t]); V[:, t] = np.where(s.gone[:, t], y[:, t] + g[t] * V[:, t + 1], V[:, t]); last = np.where(s.gone[:, t], g[t] * last, y[:, t] + G * V[:, t + 1] + (g[t] - G) * V[:, t] - V[:, t] + G * LAM * last); adv[:, t] = last
            s.adv, s.goal, s.on = adv.astype(np.float32), (adv + V[:, :T]).astype(np.float32), ~s.gone[:, :T]; x, y = torch.from_numpy(s.v["feel"][s.on]), torch.from_numpy(s.goal[s.on]); told = 1 - float(((s.judge(x) - y) ** 2).mean() / y.var())
            for _ in range(8):
                for i in torch.randperm(len(x)).split(1024): s.opt.zero_grad(); F.smooth_l1_loss(s.judge(x[i]), y[i]).backward(); nn.utils.clip_grad_norm_(s.judge.parameters(), 1.); s.opt.step()
            a = s.adv; s.adv = (a - a[s.on].mean()) / (a[s.on].std() + 1e-6); return told
        def lesson(s, j, who, old):
            a, b = AGES[j], NEXT[j]; v = s.v; n = len(who); get = lambda q, *i: torch.from_numpy(v[q][i]); t = h.Ties(n, s.D, s.J); p = (who, slice(0, a)); t.hear(*(get(q, *p) for q in ("z", "w", "did", "luck")), get("more", *p)[..., 3:5]); codes = net.codes(*t.tell(get("stats", who, j))); m = min(MANY, b - a); when = np.stack([d.permutation(b - a)[:m] for _ in who]) + a; i = (who[:, None], when); mu = net(codes, *(get(q, *i) for q in ("z", "w", "u", "did", "more"))); sd = torch.from_numpy(v["sd"][when])[..., None]; act, was, on, adv = get("a", *i), get("mu", *i), torch.from_numpy(s.on[i]).float(), torch.from_numpy(s.adv[i])
            lp, l0 = -.5 * (((act - mu) / sd) ** 2).sum(-1), -.5 * (((act - was) / sd) ** 2).sum(-1); ratio = (lp - l0).clamp(-3, 3).exp(); loss = -(torch.min(ratio * adv, ratio.clamp(.8, 1.2) * adv) * on).sum() / on.sum().clamp(min=1); kl = float(((((mu - was) / sd) ** 2).sum(-1) * on).sum() / on.sum().clamp(min=1)) / 2
            if old > 0:
                with torch.no_grad(): y = s.teacher(get("feel", *i)[..., :-3])
                loss = loss + old * ((mu - y) ** 2).mean()
            return loss, kl
    bodies = [Body(f) for f in files]; t0, tale, spent = time.time(), [], [0., 0.]; cut = [0, 32, 64, 128, 256, T]; show = lambda r: " ".join(f"{r[:, i:j].mean():.4g}" for i, j in zip(cut, cut[1:]))
    for k in range(rounds):
        if os.path.exists(out + ".stop"): break
        s = bodies[k % len(bodies)]; a = time.time(); r = s.live(k + 1000 * seed); told = s.credit(); b = time.time(); kls, old = [], OLD * max(0., 1 - k / (.6 * rounds)); net.train()
        for e in range(EPOCHS):
            for j in np.concatenate([d.permutation(len(AGES)), d.permutation(np.arange(7, len(AGES)))]):
                for who in np.array_split(d.permutation(len(r)), max(len(r) // B, 1)): l, kl = s.lesson(int(j), who, old); opt.zero_grad(); l.backward(); nn.utils.clip_grad_norm_(net.parameters(), 1.); opt.step(); kls.append(kl)
            if np.mean(kls[-20:]) > .05: break
        s.rounds += 1; s.lived += r.size; spent[0] += b - a; spent[1] += time.time() - b; tale.append((k, s.f, r.mean(0).astype(np.float32))); print(f"{k} {s.name} {s.lived / 1e6:.2f} M, {time.time() - t0:.0f} s (living {spent[0]:.0f}, lessons {spent[1]:.0f}) | a moment brings {show(r)} | judge {told:.2f} | moved {np.mean(kls):.4f}", flush=True)
        if k % 5 == 4 or k == rounds - 1: pickle.dump({"net": {n: p.detach().numpy() for n, p in net.state_dict().items()}, "lessons": (k0 or {}).get("lessons", 0), "rounds": k + 1, "tale": tale}, open(out + ".tmp", "wb")); os.replace(out + ".tmp", out)
    for s in bodies: r = s.live(999, True); print(f"asked at the end: {s.name} {show(r)}", flush=True)
    print("end", flush=True)
