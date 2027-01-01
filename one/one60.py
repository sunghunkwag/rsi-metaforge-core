"""One small liquid hand for all bodies, that finds out by itself how it is wired: every reading and every joint has a cell of its own, all with the same weights, that knows it only by what it has done so far in this visit. Taught by hands
that have practised one body each, at the places to which it has come itself. What was lived is kept as the visit shows it (measured by its own running means it is the same in all units), and is gone through again and again with other signs.
argv: PROGRAM OUT ROUNDS TEACHER.pkl .. ; env NICE WORLDS=64 LAWS=4 LONG=32 VISIT=512 KEEN=1e-3 SEED ASK=10 (rounds) LEFT=names that are only asked, never taught (with teacher files as well) INIT=file LESSONS=60 (a round) BATCH=256 KEPT=1500 (visits of every body)"""
import os, sys, time, pickle, zlib
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("960"); program, out, most, files = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4:]; sys.path.insert(0, program); sys.dont_write_bytecode = True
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
            super().__init__(); s.tell, s.moved = nn.Linear(H, 2 * Q), nn.Linear(2 * S + H, Q); s.pr, s.pj = nn.Linear(R, Q), nn.Linear(R, Q); s.read, s.role = Liquid(5 + 2 * Q + 4 + 8 + 8 * Q, R), nn.Linear(R, 2 * S + 16); s.joint, s.part = Liquid(5 + 4 * Q + 8 + 8 * Q, R), nn.Linear(R, 3 * K + 1); s.core = Liquid(2 * S + 16 + 2 * K + 7, H); s.a, s.b, s.c = nn.Linear(H + 2 * S + 2 * K + 7, H), nn.Linear(H, H), nn.Linear(H, K); nn.init.normal_(s.c.weight, 0, .01); nn.init.zeros_(s.c.bias)
        def begin(s, n, D, J): return [torch.zeros(n, D, R), torch.zeros(n, J, R), torch.zeros(n, H), torch.zeros(n, 2 * S), torch.zeros(n, 1), torch.zeros(n, D, 4), torch.zeros(n, D, J, 8)]
        def forward(s, x, w, stats, did, more, dt, st):
            """x, w: how the readings stand and how they have changed, as measured in this visit (worlds, readings); stats: (worlds, readings, 3); did: the last four moves, the newest first (worlds, 4, joints); more: (worlds, 7); dt: (worlds, 1)"""
            r, m, h, was, seen, odd, tie = st
            with torch.no_grad():                                                                  # what goes with what in this visit: every reading with itself and with what came, and every reading with every joint. These connections are its own, and grow by nothing but use
                seen = seen + 1; y = did.transpose(1, 2); odd = odd + (torch.stack([x ** 3 / 4, w ** 3 / 4, x * more[:, 3:4], w * more[:, 3:4]], -1) - odd) / seen[..., None]; tie = tie + (torch.cat([w[:, :, None, None] * y[:, None], x[:, :, None, None] * y[:, None]], -1) - tie) / seen[..., None, None]; much = 3 * tie; size_ = (much ** 2)
            p, q = torch.tanh(s.tell(h)).chunk(2, 1); D, J = x.shape[1], did.shape[2]
            r = s.read(torch.cat([x[..., None], w[..., None], stats, x[..., None] * p[:, None], w[..., None] * q[:, None], odd.clamp(-3, 3), size_.mean(2).sqrt(), torch.einsum("ndjl,njq->ndlq", much, torch.tanh(s.pj(m))).flatten(2) * J ** -.5], -1), r, dt[:, None]); role = s.role(r); a, b, c = role.split([S, S, 16], -1); size = D ** -.5
            slots = torch.cat([(torch.tanh(a) * x[..., None]).sum(1) * size, (torch.tanh(b) * w[..., None]).sum(1) * size], 1); every = c.mean(1)
            g = torch.tanh(s.moved(torch.cat([slots - was, h], 1))); m = s.joint(torch.cat([y, torch.ones_like(y[..., :1]), (y[..., None] * g[:, None, None]).flatten(2), size_.mean(1).sqrt(), torch.einsum("ndjl,ndq->njlq", much, torch.tanh(s.pr(r))).flatten(2) * D ** -.5], -1), m, dt[:, None]); part = s.part(m); u, v, z, bias = part.split([K, K, K, 1], -1)
            moves = torch.cat([(torch.tanh(v) * y[..., :1]).sum(1), (torch.tanh(z) * y[..., 1:2]).sum(1)], 1) * J ** -.5
            h = s.core(torch.cat([slots, every, moves, more], 1), h, dt); o = s.c(F.silu(s.b(F.silu(s.a(torch.cat([h, slots, moves, more], 1)))))); a = torch.tanh((u * o[:, None]).sum(-1) + bias[..., 0])
            s.said = (r, m); return a, [r, m, h, slots, seen, odd, tie]

    class Folk:
        """Worlds of one body side by side, each wired in its own way, and what is known at home about them."""
        def __init__(s, path, seed, worlds, laws, still=False):
            k = pickle.load(open(path, "rb")); s.name, s.w = k["name"], {n: torch.from_numpy(np.array(v)) for n, v in k["hand"].items()}; s.g = P.Ground(s.name, worlds, laws, seed); s.n, s.J, s.D = s.g.n, s.g.joints, s.g.x.shape[1]; s.h, s.unit, s.still = P.Hand(s.D, s.J, np.random.default_rng(0), k["know"]), k["unit"], still
            n = s.n; s.x = s.last = np.concatenate([s.g.x, np.zeros((n, P.CAME))], 1); s.did, s.clock, s.dt, s.age = np.zeros((n, 6, s.J)), d.random(n), 1., np.zeros(n, int); s.st = net.begin(n, s.D, s.J); s.wait, s.sign, s.by, s.lead = np.zeros(n, int), np.ones((n, s.J)), np.ones((n, s.D)), np.zeros(n, int); s.count, s.mean, s.var, s.quick, s.fresh, s.size = np.zeros(n), np.zeros((n, s.D)), np.zeros((n, s.D)), np.zeros((n, s.D)), np.zeros(n), np.full(n, 1e-9)
            s.enter(np.ones(n, bool)); s.age = np.zeros(n, int)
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
            s.shown = [v.astype(np.float32) for v in (z, w, stats, s.did[:, :4] * s.sign[:, None], more, np.full((s.n, 1), min(s.dt, 8.)))]; return [torch.from_numpy(v) for v in s.shown]
        def teacher(s):
            y = torch.from_numpy(s.h.feel(s.x, (s.x - s.last) / s.dt ** .5, s.clock, s.did, s.dt, s.wait)); w = s.w
            return torch.tanh(F.linear(F.silu(F.linear(F.silu(F.linear(y, w["a.weight"], w["a.bias"])), w["b.weight"], w["b.bias"])), w["c.weight"], w["c.bias"]))
        def step(s, own):
            """own: what is done, in the order and the way round of home."""
            a = P.quarters(own); s.did = np.concatenate([a[:, None], s.did[:, :-1]], 1); ticks, gain, cost, over, cut = s.g.step(s.did[np.arange(s.n), s.wait].astype(np.float32)); got = gain * weigh[0] + cost * weigh[1]; new = s.g.anew
            came = P.tasted(s.x[:, s.D:], got / s.unit, ticks, new); s.size = np.maximum(s.size, np.abs(came).max(1)); x = np.concatenate([s.g.x, came], 1); s.last = np.where(new[:, None], x, s.x); s.x, s.dt, s.clock, s.fresh = x, float(ticks), s.clock + ticks / s.h.beat, new.astype(float); s.did[new, 1:] = 0; s.age += 1; return got
        def close(s): s.g.close()

    class Store:
        """What was lived with one body: the last visits, as they showed themselves."""
        def __init__(s, D, J): s.much, s.at, s.full = int(E("KEPT", 1500)), 0, 0; s.v = [torch.zeros(s.much, VISIT, *k) for k in ((D,), (D,), (D, 3), (4, J), (7,), (1,), (J,))]
        def add(s, n, t, shown, label, base):
            for v, x in zip(s.v, (*shown, label)): v[base, t] = torch.as_tensor(x)
        def room(s, n): b = (s.at + np.arange(n)) % s.much; s.at = (s.at + n) % s.much; s.full = min(s.full + n, s.much); return torch.from_numpy(b)
    def named(said, sign):
        """How badly every cell says which one of home it is, and which way round."""
        n, m = said.shape[:2]; return F.cross_entropy(said[..., :-1].reshape(n * m, -1), torch.arange(m).repeat(n)) + F.softplus(-said[..., -1] * sign).mean()
    class Pupils:
        """Visits that are being gone through side by side, each from its beginning to its end, all at other places."""
        def __init__(s, store, J, D, B, f): s.f, s.s, s.B, s.D, s.J = f, store, B, D, J; s.which, s.pos = torch.zeros(B, dtype=torch.long), torch.from_numpy(d.integers(0, VISIT // T, B) * T); s.st = net.begin(B, D, J); s.sx, s.sj = torch.ones(B, D), torch.ones(B, J); s.fresh(torch.ones(B, dtype=torch.bool), True)
        def fresh(s, i, first=False):
            k = torch.nonzero(i)[:, 0]
            if not len(k): return
            s.which[k] = torch.from_numpy(d.integers(0, s.s.full, len(k))); s.sx[k], s.sj[k] = (torch.from_numpy(d.choice([-1., 1.], (len(k), m))).float() for m in (s.D, s.J)); keep = (~i).float(); s.st = [z * keep.reshape(-1, *[1] * (z.dim() - 1)) for z in s.st]
            if not first: s.pos[k] = 0
        def lesson(s):
            s.fresh(s.pos >= VISIT); s.st = [z.detach() for z in s.st]; at = s.pos[:, None] + torch.arange(T)[None]; z, w, stats, did, more, dt, b = (v[s.which[:, None], at] for v in s.s.v); z, w, did, b = z * s.sx[:, None], w * s.sx[:, None], did * s.sj[:, None, None], b * s.sj[:, None]; one, other = head[s.f]; stats = stats * torch.stack([torch.ones_like(s.sx), s.sx, torch.ones_like(s.sx)], -1)[:, None]; off = 0.
            for t in range(T): a, s.st = net(z[:, t], w[:, t], stats[:, t], did[:, t], more[:, t], dt[:, t], s.st); off = off + ((a - b[:, t]) ** 2).mean(1); s.more = (s.more if t else 0.) + (named(one(net.said[0]), s.sx) + named(other(net.said[1]), s.sj)) / T if AUX and t % 4 == 3 else s.more if t else 0.
            s.pos += T; return off / T
    net = One(); t0 = time.time(); sizes = {f: (len(k["know"]["mean"]) - P.CAME, len(k["loud"])) for f in files for k in [pickle.load(open(f, "rb"))]}; heads = nn.ModuleList([nn.ModuleList([nn.Linear(R, D + 1), nn.Linear(R, J + 1)]) for D, J in sizes.values()]); head = dict(zip(files, heads)); AUX = float(E("AUX", .1)); opt = torch.optim.Adam([*net.parameters(), *heads.parameters()], float(E("KEEN", 1e-3)), eps=1e-6); root = lambda f: zlib.crc32(f.encode()) % (1 << 20); know = {}
    if E("INIT"): net.load_state_dict({n: torch.from_numpy(v) for n, v in pickle.load(open(E("INIT"), "rb"))["net"].items()})
    def ask(path, laws=8, many=64, long=512):
        """What it brings by itself in new visits, and what its teacher brings there, told everything: a moment, by the time of the visit."""
        got, keep = [], d.bit_generator.state
        for who in ("one", "home"):
            if who == "home" and path in know: got.append(know[path]); continue
            d.bit_generator.state = np.random.default_rng(root(path)).bit_generator.state; f = Folk(path, root(path) + 77, many, laws, True); r, off, right = np.zeros((long, f.n)), np.zeros(long), np.zeros((long, 4))
            with torch.no_grad():
                for t in range(long):
                    b = f.teacher()
                    if who == "one": a, f.st = net(*f.senses(), f.st); a = a * torch.from_numpy(f.sign).float(); off[t] = float(((a - b) ** 2).mean()); right[t] = [float(x) for q, sg, l in ((net.said[0], f.by, head[path][0]), (net.said[1], f.sign, head[path][1])) for v in (l(q),) for x in ((v[..., :-1].argmax(-1) == torch.arange(v.shape[1])).float().mean(), ((v[..., -1] > 0).numpy() == (sg > 0)).mean())]
                    r[t] = f.step((a if who == "one" else b).numpy())
            f.close(); got.append(r); miss = (off, right) if who == "one" else miss
        know[path] = got[1]; d.bit_generator.state = keep; return got[0], got[1], miss
    teach = [f for f in files if not any(n and n in f for n in left)]; print(f"{len(teach)} teachers, {len(files) - len(teach)} left out; {sum(p.numel() for p in net.parameters())} numbers", flush=True); folk, store, pupils, tale, spent, off, lessons, B = {}, {}, {}, [], [0., 0., 0.], None, 0, int(E("BATCH", 256))
    for k in range(most + 1):
        if k % int(E("ASK", 10)) == 0 or k == most:
            line, t1 = [], time.time()
            for f in files:
                a, b, m = ask(f); tale.append((k, lessons, f, a.astype(np.float32), b.astype(np.float32), m)); cut = [0, 32, 64, 128, 256, 512]; line.append(f"{f.split('/')[-1][:-4]}{' (left out)' if f not in teach else ''}: " + " ".join(f"{a[i:j].mean():.3g}|{b[i:j].mean():.3g}" for i, j in zip(cut, cut[1:])) + f" off {m[0][:32].mean():.3f} {m[0][32:64].mean():.3f} {m[0][256:].mean():.3f}, known after 16 | 64 | 256 | 512: " + " | ".join("/".join(f"{x:.2f}" for x in m[1][z - 4:z].mean(0)) for z in (16, 64, 256, 512)))
            pickle.dump({"net": {n: p.detach().numpy() for n, p in net.state_dict().items()}, "tale": tale, "heads": {f: {n: p.detach().numpy() for n, p in head[f].state_dict().items()} for f in files}}, open(out, "wb")); spent[2] += time.time() - t1; print(f"{k} rounds, {lessons} lessons, {time.time() - t0:.0f} s (living {spent[0]:.0f}, learning {spent[1]:.0f}, asking {spent[2]:.0f}) off {0 if off is None else off:.4f} || " + " || ".join(line), flush=True)
        if k == most or os.path.exists(out + ".stop"): break
        t1 = time.time()
        for i, f in enumerate(teach):
            if f not in folk or k % 10 == 0:
                if f in folk: folk[f].close()
                folk[f] = Folk(f, root(f) + 1000 + k, N, LAWS); store.setdefault(f, Store(folk[f].D, folk[f].J))
            g, q = folk[f], store[f]; g.enter(np.ones(g.n, bool)); base = q.room(g.n)
            if not k: g.lead[:] = 1 + (np.arange(g.n) % 2)
            with torch.no_grad():
                for t in range(VISIT):
                    b = g.teacher(); a, g.st = net(*g.senses(), g.st); q.add(g.n, t, g.shown, b * torch.from_numpy(g.sign).float(), base); a = a.numpy() * g.sign; own = np.where(((g.lead == 1) | ((g.lead == 2) & (k == 0)))[:, None], b.numpy(), a); g.step(own + (g.lead == 2)[:, None] * .4 * d.normal(size=own.shape))
            if f not in pupils: pupils[f] = Pupils(q, g.J, g.D, B, f)
        spent[0] += time.time() - t1; t1 = time.time()
        for _ in range(int(E("LESSONS", 60))):
            opt.zero_grad(); total = 0.
            for f in teach: loss = pupils[f].lesson().mean() / len(teach); (loss + 4 * AUX * pupils[f].more / len(teach)).backward(); total += float(loss)
            nn.utils.clip_grad_norm_(net.parameters(), 1.); opt.step(); lessons += 1; off = total if off is None else off + .02 * (total - off)
        spent[1] += time.time() - t1
    print("end", flush=True)
