"""One hand for all bodies, that finds out by itself how it is wired. Its only memory in a visit are connections that grow by use, by one fixed rule for all: what goes with what, every reading with every joint, with every other reading and
with what came. From them the same small net reads, for every reading and every joint alike, what it is in this body, and a hand of a few layers moves by it. So nothing has to be taught through time, and every moment that was lived is a lesson
by itself. Taught by hands that have practised one body each, at the places to which it has come itself.
argv: PROGRAM OUT ROUNDS TEACHER.pkl .. ; env NICE WORLDS=64 LAWS=4 VISIT=512 KEEN=1e-3 SEED ASK=10 (rounds) LEFT=names that are only asked, never taught (with teacher files as well) INIT=file LESSONS=200 (a round, for every body that is lived in it) BATCH=256 KEPT=1500 (visits of every body) AUX=.1 EACH=bodies lived a round (0: all) R=64 WIDE=128"""
import os, sys, time, pickle, zlib
if __name__ == "__main__":
    E = os.environ.get; os.nice(int(E("NICE", 0))); open("/proc/self/oom_score_adj", "w").write("960"); program, out, most, files = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4:]; sys.path.insert(0, program); sys.dont_write_bytecode = True
    import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
    from studies.liquid_mind import practice as P, forks
    forks.Brood.here = forks.Brood(); torch.set_num_threads(int(E("THREADS", 1))); seed = int(E("SEED", 0)); torch.manual_seed(seed); d = np.random.default_rng([seed, 57]); N, LAWS, VISIT, left = int(E("WORLDS", 64)), int(E("LAWS", 4)), int(E("VISIT", 512)), [x for x in E("LEFT", "").split(",") if x]; weigh = (1., -1.27)
    R, S, K, Q, W, CH, LAYERS = int(E("R", 64)), 48, 32, 8, int(E("WIDE", 128)), 8, int(E("LAYERS", 3)); SELF, TIE, REL, MORE = 11, 16, 4, 7

    class Two(nn.Module):
        def __init__(s, i, w, o): super().__init__(); s.a, s.b = nn.Linear(i, w), nn.Linear(w, o)
        def forward(s, x): return s.b(F.silu(s.a(x)))

    class Ties:
        """What goes with what in a visit: sums over all that was lived in it so far."""
        def __init__(s, n, D, J): s.n = torch.zeros(n, 1); s.own, s.tie, s.rel, s.size, s.loud = torch.zeros(n, D, SELF - 1), torch.zeros(n, D, J * 4, 4), torch.zeros(n, D, D, REL), torch.zeros(n, 3), torch.zeros(n, J * 4); s.last = torch.zeros(n, 1, D)
        def clear(s, i):
            for v in (s.n, s.own, s.tie, s.rel, s.size, s.last, s.loud): v[i] = 0
        def hear(s, z, w, did, luck, came):
            """z, w (visits, moments, readings), did, luck (visits, moments, 4, joints), came (visits, moments, 2): one after the other"""
            T = z.shape[1]; s.n += T; s.size += torch.cat([came.sum(1), (came[..., :1] ** 2).sum(1)], 1); c = (came - (s.size[:, None, :2] / s.n[:, None])); y = did.flatten(2); was = torch.cat([s.last, w[:, :-1]], 1); s.last = w[:, -1:].clone()
            s.own += torch.stack([z ** 3 / 4, w ** 3 / 4, z * c[..., :1], w * c[..., :1], z * c[..., 1:], z, z ** 4 / 9, w ** 4 / 9, w * was, w.abs()], -1).sum(1); a, b = z.transpose(1, 2), w.transpose(1, 2); s.tie[..., 0] += b @ y; s.tie[..., 1] += a @ y; e = luck.flatten(2); s.tie[..., 2] += b @ e; s.tie[..., 3] += a @ e; s.loud += (e ** 2).sum(1); s.rel[..., 0] += a @ z; s.rel[..., 1] += a @ w; s.rel[..., 2] += b @ w; s.rel[..., 3] += b @ was
        def tell(s):
            n = s.n.clamp(min=1.)[..., None]; D, J = s.tie.shape[1], s.tie.shape[2] // 4; old = torch.log1p(s.n) / 6
            return torch.cat([(s.own / n).clamp(-4, 4), old[:, None].expand(-1, D, 1)], -1), torch.cat([s.tie[..., :2] / n[..., None] * 2, s.tie[..., 2:] / (s.loud[:, None, :, None] + 3)], -1).reshape(-1, D, 4, J, 4).permute(0, 1, 3, 2, 4).flatten(3),  s.rel / n[..., None], torch.cat([old, s.size[:, :1] / n[:, 0], ((s.size[:, 2:] / n[:, 0] - (s.size[:, :1] / n[:, 0]) ** 2).clamp(min=0)) ** .5], 1), torch.log1p(s.loud.reshape(-1, 4, J)[:, 0]) / 6

    class One(nn.Module):
        def __init__(s):
            super().__init__(); s.f0, s.g0 = Two(SELF + 3 + TIE + REL + 3, R, R), Two(TIE + 4, R, R); s.pf, s.pg, s.po = (nn.ModuleList([nn.Linear(R, Q) for _ in range(LAYERS)]) for _ in range(3)); s.f, s.g = (nn.ModuleList([Two(R + i, R, R) for _ in range(LAYERS)]) for i in (TIE * Q + 2 * REL * Q + R, TIE * Q + R)); s.all = nn.ModuleList([nn.Linear(2 * R, R) for _ in range(LAYERS)])
            s.role, s.part = nn.Linear(R, 2 * S), nn.Linear(R, 4 * K + 1); s.a, s.b, s.c = nn.Linear(2 * S + 3 * K + MORE + R, W), nn.Linear(W, W), nn.Linear(W, K); nn.init.normal_(s.c.weight, 0, .02); nn.init.zeros_(s.c.bias)
        def codes(s, own, tie, rel, whole, loud, stats):
            """What every reading and every joint is. own (visits, readings, SELF), tie (visits, readings, joints, TIE), rel (visits, readings, readings, REL), whole (visits, 3), stats (visits, readings, 3)"""
            D, J = tie.shape[1:3]; w = whole[:, None]; f, g = s.f0(torch.cat([own, stats, (tie ** 2).mean(2).sqrt() * 2, (rel ** 2).mean(2).sqrt(), w.expand(-1, D, -1)], -1)), s.g0(torch.cat([(tie ** 2).mean(1).sqrt() * 2, w.expand(-1, J, -1), loud[..., None]], -1)); back = rel.transpose(1, 2); a, b, q, p = tie.permute(0, 3, 1, 2), tie.permute(0, 3, 2, 1), rel.permute(0, 3, 1, 2), back.permute(0, 3, 1, 2)
            for l in range(LAYERS):
                e = s.all[l](torch.cat([f.mean(1), g.mean(1)], 1))[:, None]; x, y, o = torch.tanh(s.pf[l](f))[:, None], torch.tanh(s.pg[l](g))[:, None], torch.tanh(s.po[l](f))[:, None]; m = lambda A, v, k: (A @ v).permute(0, 2, 1, 3).flatten(2) * k ** -.5
                f, g = f + s.f[l](torch.cat([f, m(a, y, J), m(q, o, D), m(p, o, D), e.expand(-1, D, -1)], -1)), g + s.g[l](torch.cat([g, m(b, x, D), e.expand(-1, J, -1)], -1))
            role, (u, v0, v1, v2, bias) = torch.tanh(s.role(f)), s.part(g).split([K, K, K, K, 1], -1); s.said = (f, g); return role * D ** -.5, torch.cat([torch.tanh(v0), torch.tanh(v1), torch.tanh(v2)], -1) * J ** -.5, u, bias, torch.cat([f.mean(1), g.mean(1)], 1) @ s.all[0].weight.T
        def forward(s, codes, z, w, did, more):
            """z, w (visits, moments, readings), did (visits, moments, 4, joints), more (visits, moments, MORE): what it does, (visits, moments, joints)"""
            role, v, u, bias, e = codes; a, b = role.chunk(2, -1); v = v.chunk(3, -1); x = torch.cat([z @ a, w @ b, *(did[:, :, i] @ v[i] for i in range(3)), more, e[:, None].expand(-1, z.shape[1], -1)], -1); return torch.tanh(s.c(F.silu(s.b(F.silu(s.a(x))))) @ u.transpose(1, 2) + bias.transpose(1, 2))

    class Folk:
        """Worlds of one body side by side, each wired in its own way, and what is known at home about them."""
        def __init__(s, path, seed, worlds, laws, still=False):
            k = pickle.load(open(path, "rb")); s.name, s.w = k["name"], {n: torch.from_numpy(np.array(v)) for n, v in k["hand"].items()}; s.g = P.Ground(s.name, worlds, laws, seed); s.n, s.J, s.D = s.g.n, s.g.joints, s.g.x.shape[1]; s.h, s.unit, s.still = P.Hand(s.D, s.J, np.random.default_rng(0), k["know"]), k["unit"], still
            n = s.n; s.x = s.last = np.concatenate([s.g.x, np.zeros((n, P.CAME))], 1); s.did, s.luck, s.clock, s.dt = np.zeros((n, 6, s.J)), np.zeros((n, 4, s.J)), d.random(n), 1.; s.fresh = np.zeros(n); s.enter()
        def enter(s):
            """A new visit for all of them: other wires, and nothing is known."""
            n = s.n; s.age, s.ties, s.wait, s.sign, s.by = 0, Ties(n, s.D, s.J), d.choice(P.WAITS, n, p=P.WAIT), d.choice([-1., 1.], (n, s.J)), d.choice([-1., 1.], (n, s.D)); s.lead = np.zeros(n, int) if s.still else d.choice(3, n, p=(.75, .1, .15)); s.luck[:] = 0; s.count, s.mean, s.var, s.quick, s.size = 0, np.zeros((n, s.D)), np.zeros((n, s.D)), np.zeros((n, s.D)), np.full(n, 1e-9)
        def senses(s):
            """What the visit shows now, measured by what it has shown so far; its units make no difference, and which way round it is shown, s.by and s.sign, is put on later."""
            x, was = s.x[:, :s.D], s.last[:, :s.D]; s.count += 1; c = s.count; off = x - s.mean; s.mean += off / c; s.var += (off * (x - s.mean) - s.var) / c; ch = (x - was) / s.dt ** .5; s.quick += (ch ** 2 - s.quick) / max(c - 1, 1); a, b = np.sqrt(np.maximum(s.var, 0)), np.sqrt(s.quick); live = a > 1e-6 * (np.abs(s.mean) + 1e-9); a, b = np.maximum(a, 1e-12), np.maximum(b, 1e-12)
            z, w = np.where(live, np.clip((x - s.mean) / a, -5, 5), 0), np.where(live, np.clip(ch / b, -5, 5), 0); stats = np.stack([np.where(live, np.log(b / a).clip(-6, 3) / 2, -4), live * 1., np.where(live, np.tanh(s.mean / a), 0)], -1); turn = 2 * np.pi * s.clock
            more = np.stack([np.sin(turn), np.cos(turn), np.full(s.n, np.log2(max(s.dt, 1.)) - .7), np.clip(s.x[:, s.D] / s.size, -5, 5), np.clip(s.x[:, s.D + 1] / s.size, -5, 5), s.fresh, np.full(s.n, np.log1p(c) / 6)], 1)
            return [torch.from_numpy(v.astype(np.float32)) for v in (z, w, stats, s.did[:, :4], s.luck, more)]
        def moves(s, shown):
            """What the one hand does here, (worlds, joints), the way round of the visit."""
            z, w, stats, did, luck, more = shown; by, sign = torch.from_numpy(s.by).float(), torch.from_numpy(s.sign).float(); z, w, did = z * by, w * by, did * sign[:, None]
            if s.age % CH == 0: s.codes = net.codes(*s.ties.tell(), stats * torch.stack([torch.ones_like(by), torch.ones_like(by), by], -1))
            s.ties.hear(z[:, None], w[:, None], did[:, None], (luck * sign[:, None])[:, None], more[:, None, 3:5]); s.age += 1; return net(s.codes, z[:, None], w[:, None], did[:, None], more[:, None])[:, 0]
        def teacher(s):
            y = torch.from_numpy(s.h.feel(s.x, (s.x - s.last) / s.dt ** .5, s.clock, s.did, s.dt, s.wait)); w = s.w; return torch.tanh(F.linear(F.silu(F.linear(F.silu(F.linear(y, w["a.weight"], w["a.bias"])), w["b.weight"], w["b.bias"])), w["c.weight"], w["c.bias"]))
        def sways(s, own, always=0.):
            """In the beginning of a visit it sways by chance, to find out what it is, and less and less from then on. own: what it would do; what it does."""
            loud = max(.7 * min(1., max(0., (160 - s.age) / 112)), always); return own + loud * d.normal(size=own.shape)
        def step(s, own, done):
            """own: what it would do, done: what is done, in the order and the way round of home."""
            a = P.quarters(done); s.luck = np.concatenate([(a - own)[:, None], s.luck[:, :-1]], 1); s.did = np.concatenate([a[:, None], s.did[:, :-1]], 1); ticks, gain, cost, over, cut = s.g.step(s.did[np.arange(s.n), s.wait].astype(np.float32)); got = gain * weigh[0] + cost * weigh[1]; new = s.g.anew
            came = P.tasted(s.x[:, s.D:], got / s.unit, ticks, new); s.size = np.maximum(s.size, np.abs(came).max(1)); x = np.concatenate([s.g.x, came], 1); s.last = np.where(new[:, None], x, s.x); s.x, s.dt, s.clock, s.fresh = x, float(ticks), s.clock + ticks / s.h.beat, new.astype(float); s.did[new, 1:] = 0; s.luck[new, 1:] = 0; return got
        def close(s): s.g.close()

    class Store:
        """What was lived with one body: the last visits, as they showed themselves."""
        def __init__(s, D, J): s.much, s.at, s.full = int(E("KEPT", 1500)), 0, 0; s.v = [torch.zeros(s.much, VISIT, *k) for k in ((D,), (D,), (D, 3), (4, J), (4, J), (MORE,), (J,))]
        def room(s, n): b = (s.at + np.arange(n)) % s.much; s.at = (s.at + n) % s.much; s.full = min(s.full + n, s.much); return torch.from_numpy(b)
        def add(s, base, t, shown, label):
            for v, x in zip(s.v, (*shown, label)): v[base, t] = x
    def named(said, sign):
        """How badly every cell says which one of home it is, and which way round."""
        n, m = said.shape[:2]; return F.cross_entropy(said[..., :-1].reshape(n * m, -1), torch.arange(m).repeat(n)) + F.softplus(-said[..., -1] * sign).mean()
    class Pupils:
        """Visits that are being gone through side by side, each from its beginning to its end, all at other places."""
        def __init__(s, f, store, D, J, B): s.f, s.s, s.B, s.D, s.J = f, store, B, D, J; s.which, s.pos, s.ties, s.sx, s.sj = torch.zeros(B, dtype=torch.long), torch.zeros(B, dtype=torch.long), Ties(B, D, J), torch.ones(B, D), torch.ones(B, J); s.begin(torch.arange(B)); s.pos -= torch.from_numpy(d.integers(0, VISIT // CH, B) * CH)
        def begin(s, k): s.which[k] = torch.from_numpy(d.integers(0, s.s.full, len(k))); s.sx[k], s.sj[k] = (torch.from_numpy(d.choice([-1., 1.], (len(k), m))).float() for m in (s.D, s.J)); s.pos[k] = 0; s.ties.clear(k)
        def lesson(s):
            k = torch.nonzero(s.pos >= VISIT)[:, 0]
            if len(k): s.begin(k)
            at = s.pos.clamp(min=0)[:, None] + torch.arange(CH)[None]; z, w, stats, did, luck, more, b = (v[s.which[:, None], at] for v in s.s.v); z, w, did, luck, b = z * s.sx[:, None], w * s.sx[:, None], did * s.sj[:, None, None], luck * s.sj[:, None, None], b * s.sj[:, None]; stats = stats[:, 0] * torch.stack([torch.ones_like(s.sx), torch.ones_like(s.sx), s.sx], -1); run = (s.pos >= 0).float()
            codes = net.codes(*s.ties.tell(), stats); a = net(codes, z, w, did, more); one, other = head[s.f]; loss = (((a - b) ** 2).mean((1, 2)) * run).sum() / run.sum().clamp(min=1); aux = named(one(net.said[0]), s.sx) + named(other(net.said[1]), s.sj); s.ties.hear(z, w, did, luck, more[..., 3:5])
            if (run == 0).any(): s.ties.clear(torch.nonzero(run == 0)[:, 0])
            s.pos += CH; return loss, aux
    net = One(); t0 = time.time(); sizes = {f: (len(k["know"]["mean"]) - P.CAME, len(k["loud"])) for f in files for k in [pickle.load(open(f, "rb"))]}; heads = nn.ModuleList([nn.ModuleList([nn.Linear(R, D + 1), nn.Linear(R, J + 1)]) for D, J in sizes.values()]); head = dict(zip(files, heads)); AUX = float(E("AUX", .1)); keen = float(E("KEEN", 1e-3)); opt = torch.optim.Adam([*net.parameters(), *heads.parameters()], keen, eps=1e-6); root = lambda f: zlib.crc32(os.path.basename(f).encode()) % (1 << 20); know = {}
    if E("INIT"): net.load_state_dict({n: torch.from_numpy(v) for n, v in pickle.load(open(E("INIT"), "rb"))["net"].items()})
    def ask(path, laws=8, many=64, long=512):
        """What it brings by itself in new visits, and what its teacher brings there, told everything: a moment, by the time of the visit."""
        got, keep = [], d.bit_generator.state
        for who in ("one", "home"):
            if who == "home" and path in know: got.append(know[path]); continue
            d.bit_generator.state = np.random.default_rng(root(path)).bit_generator.state; f = Folk(path, root(path) + 77, many, laws, True); r, off, right = np.zeros((long, f.n)), np.zeros(long), np.zeros((long, 4))
            with torch.no_grad():
                for t in range(long):
                    b = f.teacher(); shown = f.senses()
                    if who == "one":
                        a = f.moves(shown) * torch.from_numpy(f.sign).float(); off[t] = float(((a - b) ** 2).mean())
                        if t % CH == 0: right[t:t + CH] = [float(x) for q, sg, l in ((net.said[0], f.by, head[path][0]), (net.said[1], f.sign, head[path][1])) for v in (l(q),) for x in ((v[..., :-1].argmax(-1) == torch.arange(v.shape[1])).float().mean(), ((v[..., -1] > 0).numpy() == (sg > 0)).mean())]
                    own = (a if who == "one" else b).numpy(); r[t] = f.step(own, f.sways(own) if who == "one" else own)
            f.close(); got.append(r); miss = (off, right) if who == "one" else miss
        know[path] = got[1]; d.bit_generator.state = keep; return got[0], got[1], miss
    teach = [f for f in files if not any(n in f for n in left)]; print(f"{len(teach)} teachers, {len(files) - len(teach)} left out; {sum(p.numel() for p in net.parameters())} numbers", flush=True); store, pupils, tale, spent, off, lessons, B, EACH = {}, {}, [], [0., 0., 0.], {}, 0, int(E("BATCH", 256)), int(E("EACH", 0)) or len(teach)
    for k in range(most + 1):
        if k % int(E("ASK", 10)) == 0 or k == most:
            line, t1 = [], time.time()
            for f in files:
                a, b, m = ask(f); tale.append((k, lessons, f, a.astype(np.float32), b.astype(np.float32), m)); cut = [0, 32, 64, 128, 256, 512]; line.append(f"{f.split('/')[-1][:-4]}{' (left out)' if f not in teach else ''}: " + " ".join(f"{a[i:j].mean():.3g}|{b[i:j].mean():.3g}" for i, j in zip(cut, cut[1:])) + f" off {m[0][:32].mean():.3f} {m[0][32:64].mean():.3f} {m[0][256:].mean():.3f}, known at 16 | 64 | 256 | 504: " + " | ".join("/".join(f"{x:.2f}" for x in m[1][z]) for z in (16, 64, 256, 504)))
            pickle.dump({"net": {n: p.detach().numpy() for n, p in net.state_dict().items()}, "tale": tale, "heads": {f: {n: p.detach().numpy() for n, p in head[f].state_dict().items()} for f in files}}, open(out, "wb")); spent[2] += time.time() - t1; print(f"{k} rounds, {lessons} lessons, {time.time() - t0:.0f} s (living {spent[0]:.0f}, learning {spent[1]:.0f}, asking {spent[2]:.0f}) off {np.mean([v[0] for v in off.values()]) if off else 0:.4f} named {np.mean([v[1] for v in off.values()]) if off else 0:.3f} || " + " || ".join(line), flush=True)
        if k == most or os.path.exists(out + ".stop"): break
        t1 = time.time(); now = teach if k == 0 or EACH >= len(teach) else [teach[i] for i in d.permutation(len(teach))[:EACH]]
        for f in now:
            g = Folk(f, root(f) + 1000 + k, N, LAWS); q = store.setdefault(f, Store(g.D, g.J)); base = q.room(g.n)
            if not k: g.lead[:] = 1 + (np.arange(g.n) % 2)
            with torch.no_grad():
                for t in range(VISIT):
                    b = g.teacher(); shown = g.senses(); a = g.moves(shown).numpy() * g.sign; q.add(base, t, shown, b); own = np.where((g.lead > 0)[:, None], b.numpy(), a); done = np.where((g.lead == 1)[:, None], own, np.where((g.lead == 2)[:, None], own + .4 * d.normal(size=own.shape), g.sways(own, .1))); g.step(own, done)
            if f not in pupils: pupils[f] = Pupils(f, q, g.D, g.J, B)
            g.close()
        spent[0] += time.time() - t1; t1 = time.time()
        for i in range(int(E("LESSONS", 200))):
            opt.zero_grad(); some = teach if len(teach) <= 4 else [teach[j] for j in d.permutation(len(teach))[:4]]
            for f in some: loss, aux = pupils[f].lesson(); ((loss + AUX * aux) / len(some)).backward(); o = off.setdefault(f, [float(loss), float(aux)]); o[0] += .02 * (float(loss) - o[0]); o[1] += .02 * (float(aux) - o[1])
            nn.utils.clip_grad_norm_(net.parameters(), 1.); opt.step(); lessons += 1
        spent[1] += time.time() - t1
    print("end", flush=True)
