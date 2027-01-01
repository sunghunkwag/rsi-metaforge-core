"""One small liquid hand for all bodies, that finds out by itself how it is wired: every reading and every joint has a cell of its own, all with the same weights, that knows it only by what it has done so far in this visit. Taught by hands
that have practised one body each, at the places to which it has come itself. argv: PROGRAM OUT MOMENTS(millions, of every body) TEACHER.pkl .. ; env NICE WORLDS=64 LAWS=4 LONG=32 VISIT=512 KEEN=1e-3 SEED ASK=.25 (millions) LEFT=names that are only asked, never taught (with teacher files as well) INIT=file"""
import os, sys, time, pickle, zlib
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("960"); program, out, most, files = sys.argv[1], sys.argv[2], float(sys.argv[3]) * 1e6, sys.argv[4:]; sys.path.insert(0, program); sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
    from studies.liquid_mind import practice as P, forks
    forks.Brood.here = forks.Brood(); torch.set_num_threads(int(E("THREADS", 1))); seed = int(E("SEED", 0)); torch.manual_seed(seed); d = np.random.default_rng([seed, 57]); N, LAWS, T, VISIT, left = int(E("WORLDS", 64)), int(E("LAWS", 4)), int(E("LONG", 32)), int(E("VISIT", 512)), E("LEFT", "").split(","); weigh = (1., -1.27)
    R, S, K, H, Q = 32, 48, 24, 128, 8

    class Liquid(nn.Module):
        """A cell that goes towards an aim, as fast as what it is told and what it is let it."""
        def __init__(s, i, n):
            super().__init__(); s.a = nn.Linear(i + n, 2 * n)
        def forward(s, x, h, dt):
            aim, rate = s.a(torch.cat([x, h], -1)).chunk(2, -1); return h + (1 - torch.exp(-dt * F.softplus(rate - 1))) * (torch.tanh(aim) - h)

    class One(nn.Module):
        def __init__(s):
            super().__init__(); s.tell, s.moved = nn.Linear(H, 2 * Q), nn.Linear(2 * S + H, Q); s.read, s.role = Liquid(5 + 2 * Q, R), nn.Linear(R, 2 * S + 16); s.joint, s.part = Liquid(5 + 4 * Q, R), nn.Linear(R, 3 * K + 1); s.core = Liquid(2 * S + 16 + 2 * K + 7, H); s.a, s.b, s.c = nn.Linear(H + 2 * S + 2 * K + 7, H), nn.Linear(H, H), nn.Linear(H, K); nn.init.normal_(s.c.weight, 0, .01); nn.init.zeros_(s.c.bias)
        def begin(s, n, D, J): return [torch.zeros(n, D, R), torch.zeros(n, J, R), torch.zeros(n, H), torch.zeros(n, 2 * S)]
        def forward(s, x, w, stats, did, more, dt, st):
            """x, w: how the readings stand and how they have changed, as measured in this visit (worlds, readings); stats: (worlds, readings, 3); did: the last four moves, the newest first (worlds, 4, joints); more: (worlds, 7); dt: (worlds, 1)"""
            r, m, h, was = st; p, q = torch.tanh(s.tell(h)).chunk(2, 1); D, J = x.shape[1], did.shape[2]
            r = s.read(torch.cat([x[..., None], w[..., None], stats, x[..., None] * p[:, None], w[..., None] * q[:, None]], -1), r, dt[:, None]); role = s.role(r); a, b, c = role.split([S, S, 16], -1); size = D ** -.5
            slots = torch.cat([(torch.tanh(a) * x[..., None]).sum(1) * size, (torch.tanh(b) * w[..., None]).sum(1) * size], 1); every = c.mean(1)
            g = torch.tanh(s.moved(torch.cat([slots - was, h], 1))); y = did.transpose(1, 2); m = s.joint(torch.cat([y, torch.ones_like(y[..., :1]), (y[..., None] * g[:, None, None]).flatten(2)], -1), m, dt[:, None]); part = s.part(m); u, v, z, bias = part.split([K, K, K, 1], -1)
            moves = torch.cat([(torch.tanh(v) * y[..., :1]).sum(1), (torch.tanh(z) * y[..., 1:2]).sum(1)], 1) * J ** -.5
            h = s.core(torch.cat([slots, every, moves, more], 1), h, dt); o = s.c(F.silu(s.b(F.silu(s.a(torch.cat([h, slots, moves, more], 1)))))); a = torch.tanh((u * o[:, None]).sum(-1) + bias[..., 0])
            return a, [r, m, h, slots]

    class Folk:
        """Worlds of one body side by side, each wired in its own way, and what is known at home about them."""
        def __init__(s, path, seed, worlds, laws, still=False):
            k = pickle.load(open(path, "rb")); s.name, s.w = k["name"], {n: torch.from_numpy(np.array(v)) for n, v in k["hand"].items()}; s.g = P.Ground(s.name, worlds, laws, seed); s.n, s.J, s.D = s.g.n, s.g.joints, s.g.x.shape[1]; s.h, s.unit, s.still = P.Hand(s.D, s.J, np.random.default_rng(0), k["know"]), k["unit"], still
            n = s.n; s.x = s.last = np.concatenate([s.g.x, np.zeros((n, P.CAME))], 1); s.did, s.clock, s.dt, s.age = np.zeros((n, 6, s.J)), d.random(n), 1., np.zeros(n, int); s.st = net.begin(n, s.D, s.J); s.wait, s.sign, s.by, s.lead = np.zeros(n, int), np.ones((n, s.J)), np.ones((n, s.D)), np.zeros(n, int); s.count, s.mean, s.var, s.quick, s.fresh, s.size = np.zeros(n), np.zeros((n, s.D)), np.zeros((n, s.D)), np.zeros((n, s.D)), np.zeros(n), np.full(n, 1e-9)
            s.enter(np.ones(n, bool)); s.age = np.zeros(n, int) if still else d.integers(0, VISIT, n) // T * T
        def enter(s, i):
            """A new visit for some of them: other wires, and nothing is known."""
            k = np.flatnonzero(i); s.age[k] = 0
            if not len(k): return
            s.wait[k] = d.choice(P.WAITS, len(k), p=P.WAIT); s.sign[k] = d.choice([-1., 1.], (len(k), s.J)); s.by[k] = np.exp(d.uniform(-2.3, 2.3, (len(k), s.D))) * d.choice([-1., 1.], (len(k), s.D)); s.lead[k] = 0 if s.still else d.choice(3, len(k), p=(.7, .15, .15)); s.count[k] = 0; s.mean[k] = s.var[k] = s.quick[k] = 0; s.size[k] = 1e-9
            keep = torch.from_numpy(~i).float(); s.st = [z * keep.reshape(-1, *[1] * (z.dim() - 1)) for z in s.st]
        def senses(s):
            x, was = s.x[:, :s.D] * s.by, s.last[:, :s.D] * s.by; s.count += 1; c = s.count[:, None]; off = x - s.mean; s.mean += off / c; s.var += (off * (x - s.mean) - s.var) / c; ch = (x - was) / s.dt ** .5; s.quick += (ch ** 2 - s.quick) / np.maximum(c - 1, 1); a, b = np.sqrt(np.maximum(s.var, 0)), np.sqrt(s.quick); live = a > 1e-6 * (np.abs(s.mean) + 1e-12)
            z = np.where(live, np.clip((x - s.mean) / np.maximum(a, 1e-12), -5, 5), 0); w = np.where(live, np.clip(ch / np.maximum(b, 1e-12), -5, 5), 0); stats = np.stack([np.where(live, np.log(np.maximum(b, 1e-12) / np.maximum(a, 1e-12)).clip(-6, 3) / 2, -4), np.where(live, np.tanh(s.mean / np.maximum(a, 1e-12)), 0), np.broadcast_to(np.log1p(c) / 6, x.shape)], -1)
            turn = 2 * np.pi * s.clock; more = np.stack([np.sin(turn), np.cos(turn), np.full(s.n, np.log2(max(s.dt, 1.)) - .7), np.clip(s.x[:, s.D] / s.size, -5, 5), np.clip(s.x[:, s.D + 1] / s.size, -5, 5), s.fresh, np.log1p(s.count) / 6], 1)
            return [torch.from_numpy(v.astype(np.float32)) for v in (z, w, stats, s.did[:, :4] * s.sign[:, None], more, np.full((s.n, 1), min(s.dt, 8.)))]
        def teacher(s):
            y = torch.from_numpy(s.h.feel(s.x, (s.x - s.last) / s.dt ** .5, s.clock, s.did, s.dt, s.wait)); w = s.w
            return torch.tanh(F.linear(F.silu(F.linear(F.silu(F.linear(y, w["a.weight"], w["a.bias"])), w["b.weight"], w["b.bias"])), w["c.weight"], w["c.bias"]))
        def step(s, own):
            """own: what is done, in the order and the way round of home."""
            a = P.quarters(own); s.did = np.concatenate([a[:, None], s.did[:, :-1]], 1); ticks, gain, cost, over, cut = s.g.step(s.did[np.arange(s.n), s.wait].astype(np.float32)); got = gain * weigh[0] + cost * weigh[1]; new = s.g.anew
            came = P.tasted(s.x[:, s.D:], got / s.unit, ticks, new); s.size = np.maximum(s.size, np.abs(came).max(1)); x = np.concatenate([s.g.x, came], 1); s.last = np.where(new[:, None], x, s.x); s.x, s.dt, s.clock, s.fresh = x, float(ticks), s.clock + ticks / s.h.beat, new.astype(float); s.did[new, 1:] = 0; s.age += 1; return got
        def close(s): s.g.close()

    net = One(); t0 = time.time(); opt = torch.optim.Adam(net.parameters(), float(E("KEEN", 1e-3)), eps=1e-6); root = lambda f: zlib.crc32(f.encode()) % (1 << 20)
    if E("INIT"): net.load_state_dict(torch.load(E("INIT"))["net"])
    def ask(path, laws=8, many=64, long=512):
        """What it brings by itself in new visits, and what its teacher brings there, told everything: a moment, by the time of the visit."""
        got = []
        for who in ("one", "home"):
            np_state = d.bit_generator.state; d.bit_generator.state = np.random.default_rng(root(path)).bit_generator.state; f = Folk(path, root(path) + 77, many, laws, True); r, off = np.zeros((long, f.n)), np.zeros(long)
            with torch.no_grad():
                for t in range(long):
                    b = f.teacher()
                    if who == "one": a, f.st = net(*f.senses(), f.st); a = a * torch.from_numpy(f.sign).float(); off[t] = float(((a - b) ** 2).mean())
                    r[t] = f.step((a if who == "one" else b).numpy())
            f.close(); got.append(r); d.bit_generator.state = np_state; miss = off if who == "one" else miss
        return got[0], got[1], miss
    teach = [f for f in files if not any(n and n in f for n in left)]; print(f"{len(teach)} teachers, {len(files) - len(teach)} left out; {sum(p.numel() for p in net.parameters())} numbers", flush=True)
    folk, lived, k, next_, off, tale, spent = [Folk(f, root(f) + 1000, N, LAWS) for f in teach], 0, 0, 0., None, [], [0., 0.]
    while True:
        if lived >= next_:
            next_ += float(E("ASK", .25)) * 1e6; line = []
            for f in files:
                a, b, m = ask(f); tale.append((lived, f, a.astype(np.float32), b.astype(np.float32), m)); cut = [0, 32, 64, 128, 256, 512]; line.append(f"{f.split('/')[-1][:-4]}{' (left out)' if f not in teach else ''}: " + " ".join(f"{a[i:j].mean():.3g}|{b[i:j].mean():.3g}" for i, j in zip(cut, cut[1:])) + f" off {m[:32].mean():.3f} {m[256:].mean():.3f}")
            pickle.dump({"net": {n: p.detach().numpy() for n, p in net.state_dict().items()}, "tale": tale}, open(out, "wb")); print(f"{lived / 1e6:.2f} M, {time.time() - t0:.0f} s (engines {spent[0]:.0f}) lessons off {0 if off is None else off:.4f} || " + " || ".join(line), flush=True)
        if lived >= most or os.path.exists(out + ".stop"): break
        opt.zero_grad(); total = 0.
        for i, f in enumerate(folk):
            if k and k % 200 == 0 and len(folk) * N: f.close(); folk[i] = f = Folk(teach[i], root(teach[i]) + 1000 + k, N, LAWS)
            f.enter(f.age >= VISIT); f.st = [z.detach() for z in f.st]; loss = 0.; sign = torch.from_numpy(f.sign).float()
            for t in range(T):
                b = f.teacher(); a, f.st = net(*f.senses(), f.st); a = a * sign; loss = loss + ((a - b) ** 2).mean(); own = np.where((f.lead == 1)[:, None], b.numpy(), a.detach().numpy()); own = own + (f.lead == 2)[:, None] * .4 * d.normal(size=own.shape); e0 = time.time(); f.step(own); spent[0] += time.time() - e0
            (loss / T / len(folk)).backward(); total += float(loss) / T / len(folk)
        nn.utils.clip_grad_norm_(net.parameters(), 1.); opt.step(); off = total if off is None else off + .02 * (total - off); lived += T * N; k += 1
    print("end", flush=True)
