"""hand76, which guesses. What a visit cannot show a hand cannot know: which of two like legs its teacher puts forward, which way round it turns an arm. Taught to do just what the teacher does it learned to stand in the middle of both, and the middle of two ways of walking is no way of walking. So it makes several guesses of what
this body is and how it is to be led, GUESSES of them, each a hand that is at one with itself; in every visit only that guess is taught that came nearest, and what really comes in the visit chooses between them. Besides it says how likely each of them is."""
import os
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from hand76 import *    # noqa: F401,F403
import hand74 as g, hand67 as h
from hand74 import RE, RO, LAYERS, QT, WHERE, PAYS
GUESSES = int(os.environ.get("GUESSES", 3))


class One(g.One):
    def __init__(s, guesses=None):
        super().__init__(); s.many = guesses or GUESSES; s.guess = nn.Parameter(.1 * torch.randn(s.many, LAYERS + 1, RE)); s.odds = nn.Linear(RE, 1); nn.init.zeros_(s.odds.weight); nn.init.zeros_(s.odds.bias)
    def load_state_dict(s, k, strict=True):
        own = s.state_dict(); return nn.Module.load_state_dict(s, {**{n: own[n] for n in own if n not in k}, **{n: v for n, v in k.items() if n in own}}, strict)
    def codes(s, odd, even, tie, rel, oddj, whole, turn=None, where=None, which=None):
        """which (visits,): the guess every visit is heard with"""
        B, _, D, J = tie.shape; which = torch.zeros(B, dtype=torch.long) if which is None else which; G = s.guess[which]; w, hard, hardr, back, hardb = whole[:, None], tie.abs(), rel.abs(), tie.transpose(2, 3), tie.abs().transpose(2, 3)
        o, e = s.o0(odd), s.e0(torch.cat([even, hard.mean(3).transpose(1, 2), hardr.mean(3).transpose(1, 2), w.expand(-1, D, -1)], -1)) + G[:, None, 0]; q, c = s.q0(oddj), s.j0(torch.cat([hard.mean(2).transpose(1, 2), oddj.abs(), w.expand(-1, J, -1)], -1)) + G[:, None, 0]
        by = lambda m, x, law: torch.einsum("bkiq,qk->biq", m @ x[:, None], law.weight)
        if where is not None: pays, press = where; diag = pays[:, :2].diagonal(0, 2, 3); e = e + s.pe(torch.cat([pays.abs().mean(3), diag, press.abs().mean(3)], 1).transpose(1, 2)); c = c + s.qe(press.abs().mean(2).transpose(1, 2))
        if turn is not None: hard_t = turn.abs(); e = e + s.et(4 * torch.cat([hard_t.mean((3, 4)), hard_t.mean((2, 3))], 1).transpose(1, 2)); c = c + s.jt(4 * hard_t.mean((2, 4)).transpose(1, 2)); T1, T2, size = turn.reshape(B, 2 * D * J, D), turn.permute(0, 1, 3, 4, 2).reshape(B, 2 * J * D, D), (D * J) ** -.5
        for l in range(LAYERS):
            a = (s.whole[l](torch.cat([e.mean(1), c.mean(1)], 1)) + G[:, l + 1])[:, None]; x, y, u, v = torch.tanh(s.fo[l](o)), torch.tanh(s.go[l](q)), torch.tanh(s.fe[l](e)), torch.tanh(s.ge[l](c)); more = morej = 0.
            mo, me = torch.cat([by(tie, y, s.ties[l]) * J ** -.5, by(rel, torch.tanh(s.ro[l](o)), s.rels[l]) * D ** -.5], -1), torch.cat([by(hard, v, s.hard[l]) / J, by(hardr, torch.tanh(s.re[l](e)), s.hardr[l]) / D], -1); no, ne = by(back, x, s.ties[l]) * D ** -.5, by(hardb, u, s.hard[l]) / D
            if where is not None: more = s.po[l](torch.cat([by(pays, torch.tanh(s.pr[l](o)), s.lr[l]) * D ** -.5, by(press, torch.tanh(s.pt[l](q)), s.lt[l]) * J ** -.5], -1)); morej = s.pj[l](by(press.transpose(2, 3), torch.tanh(s.pb[l](o)), s.lb[l]) * D ** -.5)
            if turn is not None:
                i, k, j = torch.tanh(s.td[l](o)), torch.tanh(s.tk[l](o)), torch.tanh(s.tj[l](q)); P, R = (T1 @ k).view(B, 2, D, J, QT), (T2 @ i).view(B, 2, J, D, QT); there = torch.cat([(torch.einsum("bcdjq,bjq->bcdq", P, j) * s.ld[l].weight.T[:, None]).sum(1), (torch.einsum("bcjkq,bjq->bckq", R, j) * s.lk[l].weight.T[:, None]).sum(1)], -1) * size; herej = (torch.einsum("bcdjq,bdq->bcjq", P, i) * s.lj[l].weight.T[:, None]).sum(1) * size
                more, morej = more + s.tt[l](there), morej + s.ttj[l](herej)
            n, m = s.turn[l], s.turnj[l]; p, pj = n.o(torch.cat([o, mo], -1)) + more, m.o(torch.cat([q, no], -1)) + morej; b, f = F.silu(n.e(torch.cat([e, me, p.abs(), a.expand(-1, D, -1)], -1))), F.silu(m.e(torch.cat([c, ne, pj.abs(), a.expand(-1, J, -1)], -1)))
            e, o, c, q = e + n.f(b), o + p * n.g(b), c + m.f(f), q + pj * m.g(f)
        return e, o, c, q, s.end(torch.cat([e.mean(1), c.mean(1)], 1))


def taught(net, t, units, x, was, m, when, still, did, label, head, dice, loose=.1):
    """What B visits teach: each guess does what it does, and in every visit the one that came nearest is taught (now and then another, so that none is forgotten). Gives back off, said, miss of the one taught, how unlikely it was held to be, and by guess how far off every visit was (B, guesses)."""
    B, K = len(x), net.many; g_ = h.shown(units, x, was, m[..., 0], m[..., 1], m[..., 2:4], m[..., 4], when.float(), still, m[..., 5:7]); hear = lambda which: net.codes(*t, which=which)
    with torch.no_grad(): each = torch.stack([((net(hear(torch.full((B,), i)), *g_[:3], did, g_[3])[0] - label) ** 2).mean((1, 2)) for i in range(K)], 1) if K > 1 else torch.zeros(B, 1)
    best = each.argmin(1); any_ = torch.from_numpy(dice.integers(0, K, B)); which = torch.where(torch.from_numpy(dice.random(B) < loose), any_, best); codes = hear(which); does, worth = net(codes, *g_[:3], did, g_[3]); off = ((does - label) ** 2).mean(); goal = (m[..., 7] / units["g"]).clamp(-5, 5); miss = F.smooth_l1_loss(worth, goal) / (goal.std() + .1); said = 0.
    for y, o, (a, c) in zip((codes[0], codes[2]), (codes[1], codes[3]), head): k = y.shape[1]; said = said + F.cross_entropy(a(y).flatten(0, 1), torch.arange(k).repeat(B)) + F.softplus(-2 * (o * c).sum(-1)).mean()
    return off, said, miss, (codes, which, best), each


def lesson(net, head, looks, lived, B, MANY, n=None, tell_all=False):
    """hand67.lesson with guesses"""
    d = h.d; full = lived.full(); who = np.sort(d.integers(0, full, B)); many = n if n is not None else np.array([1, 1, 2, 2, 3, 4, 6, 8, 12, 16])[d.integers(0, 10, B)]; many = np.broadcast_to(many, (B,)); s = looks.some(lived.w[who], many); *t, units = h.tell(s, lived.D, lived.J)
    when = d.integers(0, h.VISIT, (B, MANY)); f = lambda a: torch.from_numpy(np.array(a)); x = f(lived.x[who[:, None], when]); m = f(lived.m[who[:, None], when]); did = f(lived.q[who[:, None], when]).float() / 50; label = f(lived.r[who[:, None], when]).float() / 125
    still = f(np.sqrt((np.asarray(lived.x[who, :8, :lived.D], np.float64) ** 2).mean(1)).astype(np.float32))[:, None]; out = taught(net, t, units, x[..., :lived.D], x[..., lived.D:], m, f(when), still, did, label, head, d); return out if tell_all else out[:3]
