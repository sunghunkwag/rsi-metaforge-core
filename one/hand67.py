"""One hand for all bodies, that finds out how it is wired from the hands that are tried out. Sixteen hands that were tried from one and the same place differ in nothing but the hand: what sets their sights apart is what the joints do. Sums over that,
of every reading with every joint, with every other reading and with what came, are its only memory in a visit; they grow with every look by one fixed rule. From them the same small net reads, for every reading and every joint alike, what it is in
this body, and a hand of a few layers moves by it. Order, sign and unit make no difference, by the way it is built.
It hears too what the last look has shown: which hand was the best, and which way every joint has to go for more to come; and it says what the place is worth to it where it stands."""
import os, pickle
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from studies.liquid_mind import practice as P
E = os.environ.get
VISIT, AGES, d = 512, (0, 8, 16, 32, 64, 128, 256, 384), np.random.default_rng([int(E("SEED", 0)), 66, os.getpid()])
RE, RO, Q, WM, LAYERS = int(E("RE", 48)), int(E("RO", 24)), int(E("Q", 16)), int(E("WM", 96)), int(E("LAYERS", 3)); S, K, W = int(E("S", 64)), int(E("K", 48)), int(E("WIDE", 384)); MORE, TIES, RELS, ODD, EVEN, ODDJ, WHOLE = 9, 7, 6, 6, 18, 2, 12
KEYS = ("S", "N", "M", "R", "Ra", "Rb", "x1", "x2", "o2", "o3", "o4", "q2", "gx", "yx", "dr", "hg", "hy", "one")


def look(x0, mean, off, hands, g, alive, over, ticks) -> dict:
    """The sums of one look. x0 (D), mean (16, D), off (16, 16, D), hands (16, J) from -1 to 1, g, alive, over (16, 16), ticks (16)."""
    off, mean, x0 = np.asarray(off, np.float64), np.asarray(mean, np.float64), np.asarray(x0, np.float64); n, T, D = off.shape; J = hands.shape[1]; H = hands - hands.mean(0); ticks = np.asarray(ticks, float); big = np.sqrt((mean ** 2).mean(0) + (off ** 2).mean((0, 1))) + 1e-12
    apart = (np.abs(off).max(0) > 1e-5 * big).any(1); t0 = int(apart.argmax()) if apart.any() else T - 1; el = np.cumsum(np.where(np.arange(T) >= t0, ticks, 0)); b = np.clip(np.floor(np.log2(np.maximum(el, 1))), 0, 5).astype(int); b[np.arange(T) < t0] = -1
    s = {k: None for k in KEYS}; XH = np.einsum("itd,ij->tdj", off, H); X2, H2 = (off ** 2).sum(0), (H ** 2).sum(0); V = np.diff(off, axis=1, prepend=0) / ticks[:, None]; VH = np.einsum("itd,ij->tdj", V[:, :], H); V2 = (V ** 2).sum(0)
    s["S"], s["N"], s["M"] = np.zeros((TIES, D, J)), np.zeros((TIES, D)), np.zeros((TIES, J))
    for c in range(6):
        i = b == c; s["S"][c], s["N"][c], s["M"][c] = XH[i].sum(0), X2[i].sum(0), H2 * i.sum()
    i = (b >= 0) & (b <= 2); s["S"][6], s["N"][6], s["M"][6] = VH[i].sum(0), V2[i].sum(0), H2 * i.sum()
    early, late, f = off[:, (b >= 0) & (b < 3)].reshape(-1, D), off[:, b >= 3].reshape(-1, D), lambda p, q: (p.T @ q, (p ** 2).sum(0), (q ** 2).sum(0)); m = mean - x0; x, y = off[:, t0:-1].reshape(-1, D), V[:, t0 + 1:].reshape(-1, D); u, v = m[:-1], np.diff(m, axis=0) / ticks[1:, None]
    r = [f(early, early), f(late, late), f(x, y), f(m, m), f(u, v)]; s["R"], s["Ra"], s["Rb"] = (np.stack([k[i] for k in r]) for i in range(3))
    G = g / ticks; G = (G - G.mean(0)) * alive; Y = (g * alive).sum(1); Y = Y - Y.mean(); gn, yn = np.sqrt((G ** 2).sum()) + 1e-12, np.sqrt((Y ** 2).sum()) + 1e-12; z = lambda a, n_: a / (np.sqrt(n_) + 1e-12)
    s["gx"], s["yx"] = z(np.einsum("itd,it->d", off, G) / gn, (off ** 2).sum((0, 1))), z(off[:, -1].T @ Y / yn, (off[:, -1] ** 2).sum(0)); s["hg"], s["hy"] = z(np.einsum("ij,it->j", H, G) / gn / T ** .5, H2), z(H.T @ Y / yn, H2); s["dr"] = m.mean(0) / (np.sqrt((m ** 2).mean(0)) + 1e-12 * big)
    s["x1"], s["x2"], s["o2"], s["o3"], s["o4"], s["q2"] = mean.mean(0), (mean ** 2).mean(0) + (off ** 2).mean((0, 1)), (off ** 2).mean((0, 1)), (off ** 3).mean((0, 1)), (off ** 4).mean((0, 1)), (V ** 2 * ticks[:, None]).mean((0, 1)) + ((np.diff(mean, axis=0) ** 2) / ticks[1:, None]).mean(0)
    s["one"] = np.array([1., *(np.arange(5) == min(t0, 4)), over.any(1).mean(), np.log2(ticks.mean()) / 2, float(gn > 1e-9), (G ** 2).mean() + (g / ticks).mean() ** 2]); return {k: np.asarray(v, np.float32) for k, v in s.items()}


def tell(s, D, J):
    """What is known of every reading, of every joint and of both together, from sums over looks; (visits, ..)"""
    n = s["one"][:, :1].clamp(min=1); r = lambda a, b: a / (b.clamp(min=0).sqrt() + 1e-12); k = s["one"] / n; x1, x2, o2 = (s[i] / n for i in ("x1", "x2", "o2")); size, own = x2.sqrt() + 1e-12, o2.sqrt(); spread = (x2 - x1 ** 2).clamp(min=0).sqrt(); live, there = (own > 1e-5 * size).float(), (size > 1e-9).float(); quick = (s["q2"] / n).sqrt(); lg = lambda a: torch.log(a.clamp(min=1e-6)) / 3
    tie = (s["S"] / (s["N"][..., None] * s["M"][:, :, None] + 1e-30).sqrt()).clamp(-1, 1) * live[:, None, :, None] * 2; rel = (s["R"] / (s["Ra"][..., None] * s["Rb"][:, :, None] + 1e-30).sqrt()).clamp(-1, 1) * (live[:, None, :, None] * live[:, None, None]) * 2; rel = torch.cat([rel, rel[:, 2:3].transpose(2, 3)], 1)
    odd = torch.stack([x1 / size, s["o3"] / n / (own ** 3 + 1e-30) / 2 * live, 2 * s["gx"] / n * live, 2 * s["yx"] / n * live, s["dr"] / n * live, torch.sign(x1) * (1 - live)], -1).clamp(-3, 3) * there[..., None]; part = s["N"][:, :6] / (s["N"][:, :6].sum(1, keepdim=True) + 1e-30) * live[:, None]
    even = torch.cat([torch.stack([lg(own / size), lg((spread / size).clamp(min=1e-3)), lg((quick * 4 / (spread + 1e-3 * size)).clamp(min=1e-3)), (s["o4"] / n / (o2 ** 2 + 1e-30)).clamp(max=12) / 6 - .5, live, there], -1), (torch.log(part.clamp(min=1e-5)) / 4).transpose(1, 2), odd.abs()], -1) * torch.cat([there[..., None]] * EVEN, -1)
    whole = torch.cat([torch.log(n) / 2, k[:, 1:9], torch.full_like(n, np.log(D) / 4), torch.full_like(n, np.log(J) / 3), (live.sum(1, keepdim=True) / D)], 1); return odd, even, tie, rel, torch.stack([2 * s["hg"] / n, 2 * s["hy"] / n], -1), whole, {"size": size, "mean": x1, "spread": torch.where(live > 0, spread + 1e-3 * size, size), "quick": torch.maximum(quick, 1e-3 * size), "live": live, "g": k[:, 9:10].sqrt() + 1e-9}


class Two(nn.Module):
    def __init__(s, i, w, o): super().__init__(); s.a, s.b = nn.Linear(i, w), nn.Linear(w, o)
    def forward(s, x): return s.b(F.silu(s.a(x)))


class Turn(nn.Module):
    """One step of finding out, for all readings or for all joints: even parts and parts that turn round with the sign."""
    def __init__(s, m): super().__init__(); s.o, s.e, s.f, s.g = nn.Linear(RO + m, RO, False), nn.Linear(RE + m + RO + RE, WM), nn.Linear(WM, RE), nn.Linear(WM, RO)
    def forward(s, e, o, me, mo, whole): p = s.o(torch.cat([o, mo], -1)); h = F.silu(s.e(torch.cat([e, me, p.abs(), whole], -1))); return e + s.f(h), o + p * s.g(h)


class One(nn.Module):
    def __init__(s):
        super().__init__(); no = lambda i, o: nn.Linear(i, o, False); many = lambda f: nn.ModuleList([f() for _ in range(LAYERS)])
        s.o0, s.q0, s.e0, s.j0 = no(ODD, RO), no(ODDJ, RO), Two(EVEN + TIES + RELS + WHOLE, WM, RE), Two(TIES + ODDJ + WHOLE, WM, RE); s.whole = many(lambda: nn.Linear(2 * RE, RE)); s.turn, s.turnj = many(lambda: Turn(2 * Q)), many(lambda: Turn(Q))
        s.ties, s.hard, s.rels, s.hardr = (many(lambda i=i: no(i, Q)) for i in (TIES, TIES, RELS, RELS)); s.fo, s.go, s.fe, s.ge, s.ro, s.re = (many(lambda i=i: no(i, Q)) for i in (RO, RO, RE, RE, RO, RE)); s.end = nn.Linear(2 * RE, RE)
        s.role, s.part = no(RO, 3 * S), no(RO, 6 * K + 1); s.worth = nn.Linear(W, 1); nn.init.zeros_(s.worth.weight); nn.init.zeros_(s.worth.bias); s.a, s.b, s.c = nn.Linear(3 * S + 5 * K + MORE + RE, W), nn.Linear(W, W), nn.Linear(W, K); s.ga, s.gb = nn.Linear(RE, W), nn.Linear(RE, W)
        nn.init.normal_(s.c.weight, 0, .02); nn.init.zeros_(s.c.bias); [(nn.init.zeros_(x.weight), nn.init.zeros_(x.bias)) for x in (s.ga, s.gb)]
    def codes(s, odd, even, tie, rel, oddj, whole):
        """What every reading and every joint is: even and turning parts of both, and the whole."""
        D, J = tie.shape[2:]; w, hard, hardr, back, hardb = whole[:, None], tie.abs(), rel.abs(), tie.transpose(2, 3), tie.abs().transpose(2, 3); o, e = s.o0(odd), s.e0(torch.cat([even, hard.mean(3).transpose(1, 2), hardr.mean(3).transpose(1, 2), w.expand(-1, D, -1)], -1)); q, g = s.q0(oddj), s.j0(torch.cat([hard.mean(2).transpose(1, 2), oddj.abs(), w.expand(-1, J, -1)], -1)); by = lambda m, x, law: torch.einsum("bkiq,qk->biq", m @ x[:, None], law.weight)
        for l in range(LAYERS):
            a = s.whole[l](torch.cat([e.mean(1), g.mean(1)], 1))[:, None]; x, y, u, v = torch.tanh(s.fo[l](o)), torch.tanh(s.go[l](q)), torch.tanh(s.fe[l](e)), torch.tanh(s.ge[l](g))
            mo, me = torch.cat([by(tie, y, s.ties[l]) * J ** -.5, by(rel, torch.tanh(s.ro[l](o)), s.rels[l]) * D ** -.5], -1), torch.cat([by(hard, v, s.hard[l]) / J, by(hardr, torch.tanh(s.re[l](e)), s.hardr[l]) / D], -1); no, ne = by(back, x, s.ties[l]) * D ** -.5, by(hardb, u, s.hard[l]) / D
            (e, o), (g, q) = s.turn[l](e, o, me, mo, a.expand(-1, D, -1)), s.turnj[l](g, q, ne, no, a.expand(-1, J, -1))
        return e, o, g, q, s.end(torch.cat([e.mean(1), g.mean(1)], 1))
    def forward(s, codes, z, w, u, did, more):
        """z, w, u (visits, moments, readings), did (visits, moments, 5, joints): its last three moves, the best of the hands that were tried last, and which way every joint should go; more (visits, moments, MORE): what it does, (visits, moments, joints), and what the place is worth to it, (visits, moments)"""
        _, o, _, q, a = codes; D, J = o.shape[1], q.shape[1]; A, B, C = (torch.tanh(s.role(o)) * D ** -.5).chunk(3, -1); v, *by, bias = s.part(q).split([K] * 6 + [1], -1); by = [torch.tanh(k) * J ** -.5 for k in by]; m = lambda x, g: F.silu(x) * (1 + g(a)[:, None])
        x = m(s.a(torch.cat([z @ A, w @ B, u @ C, *(did[:, :, i] @ k for i, k in enumerate(by)), more, a[:, None].expand(-1, z.shape[1], -1)], -1)), s.ga); x = m(s.b(x), s.gb); return torch.tanh(s.c(x) @ v.transpose(1, 2) + bias.transpose(1, 2)), s.worth(x)[..., 0]


def last_look(hands, y):
    """What the hand hears of a look: the best of the hands (tries, joints), which way every joint should go for more to come (joints,), and two numbers: how far the best lies above the others, and whether the look has told anything."""
    y = np.asarray(y, float); ok = np.isfinite(y); J = hands.shape[1]
    if ok.sum() < 4 or np.ptp(y[ok]) < 1e-9: return np.zeros(J), np.zeros(J), np.zeros(2)
    Y, H = y[ok] - y[ok].mean(), hands[ok] - hands[ok].mean(0); return hands[int(np.where(ok, y, -np.inf).argmax())], 2 * (H.T @ Y) / (np.sqrt((H ** 2).sum(0) * (Y ** 2).sum()) + 1e-12), np.array([Y.max() / (Y.std() + 1e-12) / 2, 1.])


def shown(units, x, was, dt, clock, came, fresh, age, still, told):
    """What the hand is given at some moments of some visits. units: see tell; x, was (visits, moments, readings), raw; dt, clock, fresh, age (visits, moments); came (visits, moments, 2); still (visits, moments or 1, readings): how large what never moves has been so far in this very visit."""
    v = lambda k: units[k][:, None]; live = v("live"); size = torch.where(live > 0, v("size"), still + 1e-12); u = (x / size).clamp(-3, 3); z = torch.where(live > 0, ((x - v("mean")) / v("spread")).clamp(-5, 5), 0. * x); w = ((x - was) / dt[..., None] ** .5 / v("quick")).clamp(-5, 5) * live; c = (came / v("g")).clamp(-5, 5); t = 2 * np.pi * clock
    return z, w, u, torch.stack([torch.sin(t), torch.cos(t), torch.log2(dt.clamp(min=1)) - .7, c[..., 0], c[..., 1], fresh, torch.log1p(age.clamp(max=VISIT)) / 6, told[..., 0], told[..., 1]], -1)


class Looks:
    """All looks of a body, in the order of home, as sums."""
    def __init__(s, path):
        r = pickle.load(open(path, "rb")); s.D, s.J = r["D"], r["J"]; rows = [look(k["x0"], k["mean"], k["off"], k["hands"] / 4, k["g"], k["alive"], k["over"], k["ticks"]) for k in r["looks"]]; s.all = {k: torch.from_numpy(np.stack([x[k] for x in rows])) for k in KEYS}; s.delay, s.visit, s.age = (np.array([k[n] for k in r["looks"]]) for n in ("delay", "visit", "age"))
        s.first = {w: [np.flatnonzero((s.visit == v)) for v in np.unique(s.visit[s.delay == w])] for w in range(4)}; s.same = {w: np.flatnonzero(s.delay == w) for w in range(4)}; every = [np.flatnonzero(s.visit == v) for v in np.unique(s.visit)]; s.first = {w: s.first[w] or every for w in range(4)}; s.same = {w: s.same[w] if len(s.same[w]) else np.arange(len(s.delay)) for w in range(4)}
    def some(s, wait, many):
        """Sums over so many looks for every one of some visits: the first ones of one visit, and others of bodies with the same delay."""
        i, who = [], []
        for b, (w, n) in enumerate(zip(wait, many)):
            own = s.first[int(w)][int(d.integers(len(s.first[int(w)])))][:n]; own = own if d.random() < .7 or n == 1 else s.same[int(w)][d.integers(0, len(s.same[int(w)]), n)]
            if len(own) < n: own = np.concatenate([own, s.same[int(w)][d.integers(0, len(s.same[int(w)]), n - len(own))]])
            i.append(own); who.append(np.full(len(own), b))
        i, who = torch.from_numpy(np.concatenate(i)), torch.from_numpy(np.concatenate(who)); return {k: torch.zeros(len(wait), *v.shape[1:]).index_add_(0, who, v.index_select(0, i)) for k, v in s.all.items()}


class Lived:
    """The last visits of a body with its teacher's word for every moment, in the order and the units of home, on the disk."""
    def __init__(s, path, D, J, much):
        s.D, s.J, s.much, s.path = D, J, much, path; how = "r+" if os.path.exists(path + ".x") else "w+"; s.x, s.m, s.q, s.w, s.r = np.memmap(path + ".x", np.float32, how, shape=(much, VISIT, 2 * D)), np.memmap(path + ".m", np.float32, how, shape=(much, VISIT, 8)), np.memmap(path + ".q", np.int8, how, shape=(much, VISIT, 5, J)), np.memmap(path + ".w", np.int8, how, shape=(much,)), np.memmap(path + ".l", np.int8, how, shape=(much, VISIT, J))
    def full(s):
        try: return min(int(open(s.path + ".n").read() or 0), s.much)
        except FileNotFoundError: return 0
    def put(s, x, was, m, did, wait, label):
        """x, was (visits, VISIT, D); m: dt, clock, came, came lately, fresh, the two numbers of the last look, and what the place is worth by the teacher, in what comes a tick; did (visits, VISIT, 5, joints)"""
        try: at = int(open(s.path + ".n").read())
        except FileNotFoundError: at = 0
        n = len(x); i = (at + np.arange(n)) % s.much; s.x[i] = np.concatenate([x, was], -1); s.m[i], s.q[i], s.w[i], s.r[i] = m, np.clip(np.rint(50 * did), -125, 125), wait, np.rint(125 * label)
        with open(s.path + ".n.tmp", "w") as o: o.write(str(at + n))
        os.replace(s.path + ".n.tmp", s.path + ".n")


def lesson(net, head, looks, lived, B, MANY, n=None):
    """What the hand does wrong in B visits of one body, at MANY moments each, when so many looks have been made; and how badly it says which reading and which joint of home is which."""
    full = lived.full(); who = np.sort(d.integers(0, full, B)); many = n if n is not None else np.array([1, 1, 2, 2, 3, 4, 6, 8, 12, 16])[d.integers(0, 10, B)]; many = np.broadcast_to(many, (B,)); s = looks.some(lived.w[who], many); *t, units = tell(s, lived.D, lived.J); codes = net.codes(*t)
    when = d.integers(0, VISIT, (B, MANY)); f = lambda a: torch.from_numpy(np.array(a)); x = f(lived.x[who[:, None], when]); m = f(lived.m[who[:, None], when]); did = f(lived.q[who[:, None], when]).float() / 50; label = f(lived.r[who[:, None], when]).float() / 125; x, was = x[..., :lived.D], x[..., lived.D:]
    still = f(np.sqrt((np.asarray(lived.x[who, :8, :lived.D], np.float64) ** 2).mean(1)).astype(np.float32))[:, None]; i = shown(units, x, was, m[..., 0], m[..., 1], m[..., 2:4], m[..., 4], f(when).float(), still, m[..., 5:7]); does, worth = net(codes, *i[:3], did, i[3]); off = ((does - label) ** 2).mean(); goal = (m[..., 7] / units['g']).clamp(-5, 5); miss = F.smooth_l1_loss(worth, goal) / (goal.std() + .1); said = 0.
    for x, o, (h, g) in zip((codes[0], codes[2]), (codes[1], codes[3]), head): k = x.shape[1]; said = said + F.cross_entropy(h(x).flatten(0, 1), torch.arange(k).repeat(B)) + F.softplus(-2 * (o * g).sum(-1)).mean()
    return off, said, miss


class Head(nn.Module):
    """Which reading or joint of home every cell is, and which way round: only to teach it what to look for."""
    def __init__(s, n): super().__init__(); s.h, s.g = nn.Linear(RE, n), nn.Parameter(torch.randn(n, RO) * .1)
    def __iter__(s): return iter((s.h, s.g))


class Acts:
    """The one hand in visits side by side: what it is told after every look are the sums over all looks so far, in whatever order, sign and unit the visit shows its readings."""
    def __init__(s, net, n, D, J): s.net, s.n, s.D, s.J, s.sums, s.age, s.sq = net, n, D, J, None, 0, torch.zeros(n, D)
    def hear(s, sums):
        """sums (visits, ..) of one more look, or of all when nothing was heard before"""
        s.sums = sums if s.sums is None else {k: s.sums[k] + v for k, v in sums.items()}
        with torch.no_grad(): *t, s.units = tell(s.sums, s.D, s.J); s.codes = s.net.codes(*t)
    def moves(s, x, was, dt, clock, came, fresh, did, told, keeps=True):
        """All (visits, ..); dt: one number; did (visits, 5, joints), told (visits, 2): see last_look. What it does, and what the place is worth, in what has come a tick in the looks so far"""
        f = lambda a: torch.from_numpy(np.asarray(a, np.float32))[:, None]
        with torch.no_grad():
            x, n = f(x), s.n
            if s.age < 8 and keeps: s.sq += x[:, 0] ** 2
            s.age += keeps; i = shown(s.units, x, f(was), torch.full((n, 1), float(dt)), f(clock), f(came), f(fresh), torch.full((n, 1), float(s.age - 1)), (s.sq / min(s.age, 8)).sqrt()[:, None], f(told)); a, v = s.net(s.codes, *i[:3], f(did), i[3]); return a[:, 0].numpy().astype(float), v[:, 0].numpy().astype(float)
