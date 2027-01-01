"""One hand for all bodies, that finds out by itself how it is wired. Its only memory in a visit are connections that grow by use, by one fixed rule for all: what goes with what, every reading with every joint, with every other reading and
with what came. From them the same small net reads, for every reading and every joint alike, what it is in this body, and a hand of a few layers moves by it. So nothing has to be taught through time, and every moment that was lived is a lesson
by itself."""
import os, pickle
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from studies.liquid_mind import practice as P
E = os.environ.get
VISIT, weigh, d = int(E("VISIT", 512)), (1., -1.27), np.random.default_rng([int(E("SEED", 0)), 57, os.getpid()])
R, S, K, Q, W, CH, LAYERS = int(E("R", 64)), int(E("S", 64)), int(E("K", 48)), 8, int(E("WIDE", 384)), 8, int(E("LAYERS", 3)); SELF, TIE, REL, MORE = 11, 16, 4, 7
net = head = None


def use(n, h=None):
    global net, head
    net, head = n, h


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
        k = pickle.load(open(path, "rb")); s.name, s.w = k["name"], {n: torch.from_numpy(np.array(v)) for n, v in k["hand"].items()}; s.g = P.Ground(s.name, worlds, laws, seed); s.n, s.J, s.D = s.g.n, s.g.joints, s.g.x.shape[1]; s.h, s.unit, s.still = P.Hand(s.D, s.J, np.random.default_rng(0), k["know"]), k["unit"], still; s.h.beat = 20.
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
    def __init__(s, D, J): s.much, s.at, s.full = int(E("KEPT", 256)), 0, 0; s.v = [torch.zeros(s.much, VISIT, *k, dtype=torch.float16) for k in ((D,), (D,), (D, 3), (4, J), (4, J), (MORE,), (J,))]
    def room(s, n): b = (s.at + np.arange(n)) % s.much; s.at = (s.at + n) % s.much; s.full = min(s.full + n, s.much); return torch.from_numpy(b)
    def add(s, base, t, shown, label):
        for v, x in zip(s.v, (*shown, label)): v[base, t] = x.to(v.dtype)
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
        at = s.pos.clamp(min=0)[:, None] + torch.arange(CH)[None]; z, w, stats, did, luck, more, b = (v[s.which[:, None], at].float() for v in s.s.v); z, w, did, luck, b = z * s.sx[:, None], w * s.sx[:, None], did * s.sj[:, None, None], luck * s.sj[:, None, None], b * s.sj[:, None]; stats = stats[:, 0] * torch.stack([torch.ones_like(s.sx), torch.ones_like(s.sx), s.sx], -1); run = (s.pos >= 0).float()
        codes = net.codes(*s.ties.tell(), stats); a = net(codes, z, w, did, more); one, other = head[s.f]; loss = (((a - b) ** 2).mean((1, 2)) * run).sum() / run.sum().clamp(min=1); aux = named(one(net.said[0]), s.sx) + named(other(net.said[1]), s.sj); s.ties.hear(z, w, did, luck, more[..., 3:5])
        if (run == 0).any(): s.ties.clear(torch.nonzero(run == 0)[:, 0])
        s.pos += CH; return loss, aux


class Worn:
    """The one hand in a visit of the life: it is told what the visit shows, in whatever order, and nothing else. n: bodies that are wired alike or not; each finds out for itself."""
    def __init__(s, n, D, J, seed=0, beat=20., sway=.7, until=160, always=0.):
        s.n, s.D, s.J, s.d, s.beat, s.sway, s.until, s.always = n, D, J, np.random.default_rng([seed, 63]), beat, sway, until, always; s.age, s.ties, s.count, s.mean, s.var, s.quick, s.size = 0, Ties(n, D, J), 0, np.zeros((n, D)), np.zeros((n, D)), np.zeros((n, D)), np.full(n, 1e-9)
        s.did, s.luck, s.clock, s.dt, s.fresh, s.came, s.x, s.last = np.zeros((n, 4, J)), np.zeros((n, 4, J)), s.d.random(n), 1., np.zeros(n), np.zeros((n, P.CAME)), None, None
    def see(s, x, got=None, dt=1., new=None):
        """x: all readings (n, D); got: what the last moment brought; dt: how long it took; new: whose life is another one now"""
        x = np.asarray(x, float)
        if got is not None:
            new = np.asarray(new, bool); s.came = P.tasted(s.came, got, dt, new); s.size = np.maximum(s.size, np.abs(s.came).max(1)); s.clock = s.clock + dt / s.beat; s.fresh = new.astype(float); s.did[new, 1:] = 0; s.luck[new, 1:] = 0; s.last = np.where(new[:, None], x, s.x)
        else: s.last = x
        s.x, s.dt = x, float(dt)
    def moves(s):
        """What it does now, (n, J) in quarter steps."""
        x, was = s.x, s.last; s.count += 1; c = s.count; off = x - s.mean; s.mean += off / c; s.var += (off * (x - s.mean) - s.var) / c; ch = (x - was) / s.dt ** .5; s.quick += (ch ** 2 - s.quick) / max(c - 1, 1); a, b = np.sqrt(np.maximum(s.var, 0)), np.sqrt(s.quick); live = a > 1e-6 * (np.abs(s.mean) + 1e-9); a, b = np.maximum(a, 1e-12), np.maximum(b, 1e-12)
        z, w = np.where(live, np.clip((x - s.mean) / a, -5, 5), 0), np.where(live, np.clip(ch / b, -5, 5), 0); stats = np.stack([np.where(live, np.log(b / a).clip(-6, 3) / 2, -4), live * 1., np.where(live, np.tanh(s.mean / a), 0)], -1); turn = 2 * np.pi * s.clock
        more = np.stack([np.sin(turn), np.cos(turn), np.full(s.n, np.log2(max(s.dt, 1.)) - .7), np.clip(s.came[:, 0] / s.size, -5, 5), np.clip(s.came[:, 1] / s.size, -5, 5), s.fresh, np.full(s.n, np.log1p(c) / 6)], 1); z, w, stats, did, luck, more = (torch.from_numpy(v.astype(np.float32)) for v in (z, w, stats, s.did, s.luck, more))
        with torch.no_grad():
            if s.age % CH == 0: s.codes = net.codes(*s.ties.tell(), stats)
            s.ties.hear(z[:, None], w[:, None], did[:, None], luck[:, None], more[:, None, 3:5]); own = net(s.codes, z[:, None], w[:, None], did[:, None], more[:, None])[:, 0].numpy().astype(float)
        loud = max(s.sway * min(1., max(0., (s.until - s.age) / 112)), s.always); s.age += 1; a = P.quarters(own + loud * s.d.normal(size=own.shape)) if loud > 0 else P.quarters(own); s.did = np.concatenate([a[:, None], s.did[:, :-1]], 1); s.luck = np.concatenate([(a - own)[:, None], s.luck[:, :-1]], 1); return a
