"""One hand for all bodies, that finds out by itself how it is wired. Its only memory in a visit are connections that grow by use, by one fixed rule for all: what goes with what, every reading with every joint, with every other reading and
with what came. From them the same small net reads, for every reading and every joint alike, what it is in this body, and a hand of a few layers moves by it. So nothing has to be taught through time, and every moment that was lived is a lesson
by itself. Order and sign make no difference, by the way it is built: what belongs to a reading or a joint is kept in two parts, one that does not care which way round it is shown, and one that turns round with it."""
import os
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from studies.liquid_mind import practice as P
E = os.environ.get
VISIT, AGES, weigh, d = 512, (0, 8, 16, 24, 32, 48, 64, 96, 128, 192, 256, 384), (1., -1.27), np.random.default_rng([int(E("SEED", 0)), 64, os.getpid()])
RE, RO, Q, WM, LAYERS = int(E("RE", 48)), int(E("RO", 24)), int(E("Q", 16)), int(E("WM", 96)), int(E("LAYERS", 3)); S, K, W = int(E("S", 64)), int(E("K", 48)), int(E("WIDE", 384)); MORE, STAT, WHOLE = 7, 4, 3


class Ties:
    """What goes with what in a visit: sums over all that was lived in it so far."""
    def __init__(s, n, D, J): s.n, s.own, s.tie, s.rel, s.size, s.loud, s.last = torch.zeros(n, 1), torch.zeros(n, D, 11), torch.zeros(n, 4, D, J * 4), torch.zeros(n, 4, D, D), torch.zeros(n, 3), torch.zeros(n, J * 4), torch.zeros(n, 1, D)
    def hear(s, z, w, did, luck, came):
        """z, w (visits, moments, readings), did, luck (visits, moments, 4, joints), came (visits, moments, 2): one after the other"""
        T = z.shape[1]
        if not T: return
        s.n += T; s.size += torch.cat([came.sum(1), (came[..., :1] ** 2).sum(1)], 1); y, e = did.flatten(2), luck.flatten(2); was = torch.cat([s.last, w[:, :-1]], 1); s.last = w[:, -1:].clone(); a, b = z.transpose(1, 2), w.transpose(1, 2)
        s.own += torch.stack([z, w, z ** 3 / 4, w ** 3 / 4, z ** 4 / 9, w ** 4 / 9, w * was, w.abs(), z * came[..., :1], w * came[..., :1], z * came[..., 1:]], -1).sum(1); s.loud += (e ** 2).sum(1)
        for i, v in enumerate((b @ y, a @ y, b @ e, a @ e)): s.tie[:, i] += v
        for i, v in enumerate((a @ z, a @ w, b @ w, b @ was)): s.rel[:, i] += v
    def tell(s, stats):
        """What is known of every reading, of every joint and of both together: (visits, 16, readings, joints) and (visits, 6, readings, readings). stats (visits, readings, STAT): how lively it is, whether it moves at all, where it stands for its size"""
        n = s.n.clamp(min=1.)[..., None]; D, J = s.tie.shape[2], s.tie.shape[3] // 4; o = s.own / n; c = s.size[:, None] / n; z, w = o[..., 0], o[..., 1]; old = torch.log1p(s.n.clamp(max=VISIT)) / 6
        odd = torch.stack([z, o[..., 2], o[..., 3], (o[..., 8] - z * c[..., 0]) * 2, (o[..., 9] - w * c[..., 0]) * 2, (o[..., 10] - z * c[..., 1]) * 2, stats[..., 3]], -1).clamp(-4, 4); even = torch.cat([o[..., 4:8].clamp(-4, 4), stats[..., :3], odd.abs()], -1)
        tie = torch.cat([s.tie[:, :2] / n[..., None] * 2, s.tie[:, 2:] / (s.loud[:, None, None] + 3)], 1).reshape(-1, 4, D, 4, J).permute(0, 3, 1, 2, 4).flatten(1, 2).clamp(-4, 4); rel = s.rel / n[..., None]; rel = torch.cat([rel, rel[:, 1::2].transpose(2, 3)], 1)
        return odd, even, tie, rel, torch.cat([old, c[:, 0, :1], (c[:, 0, 2:] - c[:, 0, :1] ** 2).clamp(min=0) ** .5], 1), torch.log1p(s.loud.reshape(-1, 4, J)[:, 0]) / 6


class Two(nn.Module):
    def __init__(s, i, w, o): super().__init__(); s.a, s.b = nn.Linear(i, w), nn.Linear(w, o)
    def forward(s, x): return s.b(F.silu(s.a(x)))


class Turn(nn.Module):
    """One step of finding out, for all readings or for all joints: even parts and parts that turn round with the sign."""
    def __init__(s, m): super().__init__(); s.o, s.e, s.f, s.g = nn.Linear(RO + m, RO, False), nn.Linear(RE + m + RO + RE, WM), nn.Linear(WM, RE), nn.Linear(WM, RO)
    def forward(s, e, o, me, mo, whole): p = s.o(torch.cat([o, mo], -1)); h = F.silu(s.e(torch.cat([e, me, p.abs(), whole], -1))); return e + s.f(h), o + p * s.g(h)


class One(nn.Module):
    def __init__(s):
        super().__init__(); T, L = 16, 6; no = lambda i, o: nn.Linear(i, o, False); many = lambda f: nn.ModuleList([f() for _ in range(LAYERS)])
        s.o0, s.e0, s.j0 = no(7, RO), Two(14 + T + L + WHOLE, WM, RE), Two(T + 1 + WHOLE, WM, RE); s.whole = many(lambda: nn.Linear(2 * RE, RE)); s.turn, s.turnj = many(lambda: Turn(2 * Q)), many(lambda: Turn(Q))
        s.ties, s.hard, s.rels, s.hardr = (many(lambda i=i: no(i, Q)) for i in (T, T, L, L)); s.fo, s.go, s.fe, s.ge, s.ro, s.re = (many(lambda i=i: no(i, Q)) for i in (RO, RO, RE, RE, RO, RE)); s.end = nn.Linear(2 * RE, RE)
        s.role, s.part = no(RO, 3 * S), no(RO, 4 * K + 1); s.a, s.b, s.c = nn.Linear(3 * S + 3 * K + MORE + RE, W), nn.Linear(W, W), nn.Linear(W, K); s.ga, s.gb = nn.Linear(RE, W), nn.Linear(RE, W)
        nn.init.normal_(s.c.weight, 0, .02); nn.init.zeros_(s.c.bias); [(nn.init.zeros_(x.weight), nn.init.zeros_(x.bias)) for x in (s.ga, s.gb)]
    def codes(s, odd, even, tie, rel, whole, loud):
        """What every reading and every joint is: even and turning parts of both, and the whole."""
        D, J = tie.shape[2:]; w, hard, hardr, back, hardb = whole[:, None], tie.abs(), rel.abs(), tie.transpose(2, 3), tie.abs().transpose(2, 3); o, e = s.o0(odd), s.e0(torch.cat([even, hard.mean(3).transpose(1, 2), hardr.mean(3).transpose(1, 2), w.expand(-1, D, -1)], -1)); q, g = o.new_zeros(len(o), J, RO), s.j0(torch.cat([hard.mean(2).transpose(1, 2), loud[..., None], w.expand(-1, J, -1)], -1)); by = lambda m, x, law: torch.einsum("bkiq,qk->biq", m @ x[:, None], law.weight)
        for l in range(LAYERS):
            a = s.whole[l](torch.cat([e.mean(1), g.mean(1)], 1))[:, None]; x, y, u, v = torch.tanh(s.fo[l](o)), torch.tanh(s.go[l](q)), torch.tanh(s.fe[l](e)), torch.tanh(s.ge[l](g))
            mo, me = torch.cat([by(tie, y, s.ties[l]) * J ** -.5, by(rel, torch.tanh(s.ro[l](o)), s.rels[l]) * D ** -.5], -1), torch.cat([by(hard, v, s.hard[l]) / J, by(hardr, torch.tanh(s.re[l](e)), s.hardr[l]) / D], -1); no, ne = by(back, x, s.ties[l]) * D ** -.5, by(hardb, u, s.hard[l]) / D
            (e, o), (g, q) = s.turn[l](e, o, me, mo, a.expand(-1, D, -1)), s.turnj[l](g, q, ne, no, a.expand(-1, J, -1))
        return e, o, g, q, s.end(torch.cat([e.mean(1), g.mean(1)], 1))
    def forward(s, codes, z, w, u, did, more):
        """z, w, u (visits, moments, readings), did (visits, moments, 4, joints), more (visits, moments, MORE): what it does, (visits, moments, joints)"""
        _, o, _, q, a = codes; D, J = o.shape[1], q.shape[1]; A, B, C = (torch.tanh(s.role(o)) * D ** -.5).chunk(3, -1); v, v0, v1, v2, bias = s.part(q).split([K, K, K, K, 1], -1); v0, v1, v2 = (torch.tanh(k) * J ** -.5 for k in (v0, v1, v2)); m = lambda x, g: F.silu(x) * (1 + g(a)[:, None])
        x = m(s.a(torch.cat([z @ A, w @ B, u @ C, did[:, :, 0] @ v0, did[:, :, 1] @ v1, did[:, :, 2] @ v2, more, a[:, None].expand(-1, z.shape[1], -1)], -1)), s.ga); return torch.tanh(s.c(m(s.b(x), s.gb)) @ v.transpose(1, 2) + bias.transpose(1, 2))


class Sense:
    """What a visit shows, measured by what it has shown so far; its units make no difference."""
    def __init__(s, n, D): s.count, s.mean, s.var, s.quick, s.size = 0, np.zeros((n, D)), np.zeros((n, D)), np.zeros((n, D)), np.full(n, 1e-9)
    def see(s, x, was, dt, clock, came, fresh):
        """x, was: all readings now and a moment ago; came (n, 2): what came. Returns z, w, u, more, stats"""
        s.count += 1; c = s.count; off = x - s.mean; s.mean += off / c; s.var += (off * (x - s.mean) - s.var) / c; ch = (x - was) / dt ** .5; s.quick += (ch ** 2 - s.quick) / max(c - 1, 1); s.size = np.maximum(s.size, np.abs(came).max(1))
        a, b, big = np.sqrt(np.maximum(s.var, 0)), np.sqrt(s.quick), np.sqrt(np.maximum(s.var, 0) + s.mean ** 2); live, there = a > 1e-6 * (np.abs(s.mean) + 1e-9), big > 1e-9; a, b, big = np.maximum(a, 1e-12), np.maximum(b, 1e-12), np.maximum(big, 1e-12)
        z, w, u = np.where(live, np.clip((x - s.mean) / a, -5, 5), 0), np.where(live, np.clip(ch / b, -5, 5), 0), np.where(there, np.clip(x / big, -3, 3), 0); stats = np.stack([np.where(live, np.log(b / a).clip(-6, 3) / 2, -4), live * 1., there * 1., np.where(there, s.mean / big, 0)], -1); turn = 2 * np.pi * clock; n = len(x)
        return z, w, u, np.stack([np.sin(turn), np.cos(turn), np.full(n, np.log2(max(dt, 1.)) - .7), np.clip(came[:, 0] / s.size, -5, 5), np.clip(came[:, 1] / s.size, -5, 5), fresh, np.full(n, np.log1p(min(c, VISIT)) / 6)], 1), stats


class Acts:
    """The one hand in visits side by side. Nobody tells it how it is wired."""
    def __init__(s, net, n, D, J, seed=None, sway=.7, until=160, always=0.): s.net, s.n, s.J, s.d, s.sway, s.until, s.always, s.age = net, n, J, np.random.default_rng(seed), sway, until, always, 0; s.ties = Ties(n, D, J)
    def moves(s, z, w, u, more, stats, did, luck):
        """What it would do now, (n, joints)."""
        z, w, u, more, did, luck = (torch.from_numpy(np.asarray(v, np.float32))[:, None] for v in (z, w, u, more, did, luck))
        with torch.no_grad():
            if s.age in AGES or (s.age >= VISIT and s.age % 256 == 0): s.codes = s.net.codes(*s.ties.tell(torch.from_numpy(np.asarray(stats, np.float32))))
            s.ties.hear(z, w, did, luck, more[..., 3:5]); s.age += 1; return s.net(s.codes, z, w, u, did, more)[:, 0].numpy().astype(float)
    def sways(s, age): return max(s.sway * min(1., max(0., (s.until - age) / 112)), s.always)                         # in the beginning of a visit it sways by chance, to find out what it is, and less and less from then on


class Kept:
    """The last visits of a body, as they showed themselves, on the disk."""
    SCALE = (25, 25, 40, 4, 60, 125)
    def __init__(s, path, D, J, much, new=False):
        s.D, s.J, s.much, s.path = D, J, much, path; s.cut = np.cumsum([0, D, D, D, 4 * J, 4 * J, J]); how = "r+" if os.path.exists(path + ".q") else "w+"; s.q, s.m, s.s = np.memmap(path + ".q", np.int8, how, shape=(much, VISIT, int(s.cut[-1]))), np.memmap(path + ".m", np.float16, how, shape=(much, VISIT, MORE)), np.memmap(path + ".s", np.float16, how, shape=(much, len(AGES), D, STAT))
    def full(s):
        try: return min(int(open(s.path + ".n").read() or 0), s.much)
        except FileNotFoundError: return 0
    def put(s, parts, more, stats):
        """parts: z, w, u, did, luck, label, each (visits, VISIT, ..)"""
        try: at = int(open(s.path + ".n").read())
        except FileNotFoundError: at = 0
        n = len(more); i = (at + np.arange(n)) % s.much; s.q[i] = np.concatenate([np.clip(np.rint(p.reshape(n, VISIT, -1) * k), -127, 127).astype(np.int8) for p, k in zip(parts, s.SCALE)], -1); s.m[i], s.s[i] = more, stats
        with open(s.path + ".n.tmp", "w") as o: o.write(str(at + n))
        os.replace(s.path + ".n.tmp", s.path + ".n")
    def get(s, who, when):
        """z, w, u, did, luck, label, more at (who, when)"""
        q = torch.from_numpy(s.q[who, when].astype(np.float32)); p = [q[..., a:b] / k for a, b, k in zip(s.cut, s.cut[1:], s.SCALE)]; lag = (*q.shape[:-1], 4, s.J); return p[0], p[1], p[2], p[3].reshape(lag), p[4].reshape(lag), p[5], torch.from_numpy(s.m[who, when].astype(np.float32))


def lesson(net, head, kept, B, MANY, j):
    """What the hand does wrong in B visits of one body, at MANY moments each, from what it can know at AGES[j]; and how badly it says which reading and which joint of home is which."""
    full, a, b = kept.full(), AGES[j], (*AGES[1:], VISIT)[j]; who = d.integers(0, full, B); z, w, _, did, luck, _, more = kept.get(who[:, None], np.arange(a)[None]) if a else [torch.zeros(B, 0, *k) for k in ((kept.D,), (kept.D,), (1,), (4, kept.J), (4, kept.J), (1,), (MORE,))]
    t = Ties(B, kept.D, kept.J); t.hear(z, w, did, luck, more[..., 3:5]); codes = net.codes(*t.tell(torch.from_numpy(kept.s[who, j].astype(np.float32)))); m = min(MANY, b - a); when = np.stack([d.permutation(b - a)[:m] for _ in range(B)]) + a if m < b - a else np.broadcast_to(np.arange(a, b), (B, m)); z, w, u, did, luck, label, more = kept.get(who[:, None], when)
    off = ((net(codes, z, w, u, did, more) - label) ** 2).mean(); said = 0.
    for x, o, (h, g) in zip((codes[0], codes[2]), (codes[1], codes[3]), head): n = x.shape[1]; said = said + F.cross_entropy(h(x).flatten(0, 1), torch.arange(n).repeat(B)) + F.softplus(-2 * (o * g).sum(-1)).mean()
    return off, said


class Head(nn.Module):
    """Which reading or joint of home every cell is, and which way round: only to teach it what to look for."""
    def __init__(s, n): super().__init__(); s.h, s.g = nn.Linear(RE, n), nn.Parameter(torch.randn(n, RO) * .1)
    def __iter__(s): return iter((s.h, s.g))
