"""hand73, which hears besides where it pays to move what: at every look it is known which readings went up where more came, and which joints were pressed where more came. Beside where every reading stood at that look this tells which way things want to go: the place of an arm wants to go down where it is large and
up where the place of the thing is large, and so a thing that stands still, whose sign and unit no push can show, is known by what it is good for. With what is new at naught it is hand73."""
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
import hand73 as g, hand67 as h
from hand73 import *    # noqa: F401,F403
from hand73 import QT, MOST_T, FEW, RE, RO, LAYERS
from hand67 import Q, TIES, RELS
told_turns, WHERE, PAYS = g.tell, 4, 2


def places(every, i, who, w, B):
    """Sums over the looks i of the visits who (in order), each counting w: how what came went with every reading and with every joint, times where every reading stood; and the squares of the first."""
    x = every["x1"].index_select(0, i); up = {k: every[k].index_select(0, i) for k in ("gx", "yx", "hg", "hy")}; ends = torch.bincount(who, minlength=B).cumsum(0).tolist(); parts = list(zip([0] + ends, ends)); u = w[:, None]
    return {**{"P" + k: torch.stack([(v[p:q] * u[p:q]).T @ x[p:q] for p, q in parts]) for k, v in up.items()}, **{"Q" + k: torch.stack([(v[p:q] ** 2 * u[p:q]).sum(0) for p, q in parts]) for k, v in up.items()}}


def tell(s, D, J):
    *t, units = told_turns({k: v for k, v in s.items() if k[0] not in "PQ"}, D, J)
    if "Pgx" not in s: return (*t, None, units)
    n = s["one"][:, :1].clamp(min=1); x1, x2 = s["x1"] / n, s["x2"] / n; size = x2.clamp(min=0).sqrt() + 1e-12; wide = (x2 - x1 ** 2).clamp(min=0).sqrt(); wide = torch.maximum(wide, 1e-3 * size); less = (n / (n + FEW))[..., None]
    def one(k): mean = s[k] / n; return (2 * ((s["P" + k] / n[..., None] - mean[..., None] * x1[:, None]) / ((s["Q" + k] / n).clamp(min=0).sqrt() + 1e-3)[..., None] / wide[:, None]).clamp(-1, 1) * less)
    gk, yk, hk, hy = (one(k) for k in ("gx", "yx", "hg", "hy")); gk, yk = gk * units["live"][..., None], yk * units["live"][..., None]; return (*t, (torch.stack([gk, yk, gk.transpose(1, 2), yk.transpose(1, 2)], 1), torch.stack([hk, hy], 1).transpose(2, 3)), units)


class One(g.One):
    def __init__(s):
        super().__init__(); no = lambda i, o: nn.Linear(i, o, False); many = lambda f: nn.ModuleList([f() for _ in range(LAYERS)])
        s.pr, s.pt, s.pb = (many(lambda: no(RO, Q)) for _ in range(3)); s.lr, s.lt, s.lb = (many(lambda k=k: no(k, Q)) for k in (WHERE, PAYS, PAYS)); s.po, s.pj, s.pe, s.qe = many(lambda: no(2 * Q, RO)), many(lambda: no(Q, RO)), no(WHERE + 2 + PAYS, RE), no(PAYS, RE)
        for m in (*s.po, *s.pj, s.pe, s.qe): nn.init.zeros_(m.weight)
    def codes(s, odd, even, tie, rel, oddj, whole, turn=None, where=None):
        if where is None: return super().codes(odd, even, tie, rel, oddj, whole, turn)
        B, _, D, J = tie.shape; pays, press = where; w, hard, hardr, back, hardb = whole[:, None], tie.abs(), rel.abs(), tie.transpose(2, 3), tie.abs().transpose(2, 3); diag = pays[:, :2].diagonal(0, 2, 3)
        o, e = s.o0(odd), s.e0(torch.cat([even, hard.mean(3).transpose(1, 2), hardr.mean(3).transpose(1, 2), w.expand(-1, D, -1)], -1)) + s.pe(torch.cat([pays.abs().mean(3), diag, press.abs().mean(3)], 1).transpose(1, 2)); q, c = s.q0(oddj), s.j0(torch.cat([hard.mean(2).transpose(1, 2), oddj.abs(), w.expand(-1, J, -1)], -1)) + s.qe(press.abs().mean(2).transpose(1, 2))
        by = lambda m, x, law: torch.einsum("bkiq,qk->biq", m @ x[:, None], law.weight)
        if turn is not None: hard_t = turn.abs(); e = e + s.et(4 * torch.cat([hard_t.mean((3, 4)), hard_t.mean((2, 3))], 1).transpose(1, 2)); c = c + s.jt(4 * hard_t.mean((2, 4)).transpose(1, 2)); T1, T2, size = turn.reshape(B, 2 * D * J, D), turn.permute(0, 1, 3, 4, 2).reshape(B, 2 * J * D, D), (D * J) ** -.5
        for l in range(LAYERS):
            a = s.whole[l](torch.cat([e.mean(1), c.mean(1)], 1))[:, None]; x, y, u, v = torch.tanh(s.fo[l](o)), torch.tanh(s.go[l](q)), torch.tanh(s.fe[l](e)), torch.tanh(s.ge[l](c))
            mo, me = torch.cat([by(tie, y, s.ties[l]) * J ** -.5, by(rel, torch.tanh(s.ro[l](o)), s.rels[l]) * D ** -.5], -1), torch.cat([by(hard, v, s.hard[l]) / J, by(hardr, torch.tanh(s.re[l](e)), s.hardr[l]) / D], -1); no, ne = by(back, x, s.ties[l]) * D ** -.5, by(hardb, u, s.hard[l]) / D
            more = s.po[l](torch.cat([by(pays, torch.tanh(s.pr[l](o)), s.lr[l]) * D ** -.5, by(press, torch.tanh(s.pt[l](q)), s.lt[l]) * J ** -.5], -1)); morej = s.pj[l](by(press.transpose(2, 3), torch.tanh(s.pb[l](o)), s.lb[l]) * D ** -.5)
            if turn is not None:
                i, k, j = torch.tanh(s.td[l](o)), torch.tanh(s.tk[l](o)), torch.tanh(s.tj[l](q)); P, R = (T1 @ k).view(B, 2, D, J, QT), (T2 @ i).view(B, 2, J, D, QT); there = torch.cat([(torch.einsum("bcdjq,bjq->bcdq", P, j) * s.ld[l].weight.T[:, None]).sum(1), (torch.einsum("bcjkq,bjq->bckq", R, j) * s.lk[l].weight.T[:, None]).sum(1)], -1) * size; herej = (torch.einsum("bcdjq,bdq->bcjq", P, i) * s.lj[l].weight.T[:, None]).sum(1) * size
                more, morej = more + s.tt[l](there), morej + s.ttj[l](herej)
            n, m = s.turn[l], s.turnj[l]; p, pj = n.o(torch.cat([o, mo], -1)) + more, m.o(torch.cat([q, no], -1)) + morej; b, f = F.silu(n.e(torch.cat([e, me, p.abs(), a.expand(-1, D, -1)], -1))), F.silu(m.e(torch.cat([c, ne, pj.abs(), a.expand(-1, J, -1)], -1)))
            e, o, c, q = e + n.f(b), o + p * n.g(b), c + m.f(f), q + pj * m.g(f)
        return e, o, c, q, s.end(torch.cat([e.mean(1), c.mean(1)], 1))


class Looks(g.Looks):
    def some(s, wait, many):
        i, who = [], []
        for b, (w, n) in enumerate(zip(wait, many)):
            own = s.first[int(w)][int(h.d.integers(len(s.first[int(w)])))][:n]; own = own if h.d.random() < .7 or n == 1 else s.same[int(w)][h.d.integers(0, len(s.same[int(w)]), n)]
            if len(own) < n: own = np.concatenate([own, s.same[int(w)][h.d.integers(0, len(s.same[int(w)]), n - len(own))]])
            i.append(own); who.append(np.full(len(own), b))
        i, who = torch.from_numpy(np.concatenate(i)), torch.from_numpy(np.concatenate(who)); w = torch.ones(len(i)); return {**{k: torch.zeros(len(wait), *v.shape[1:]).index_add_(0, who, v.index_select(0, i)) for k, v in s.all.items()}, "T": turns(s.all, i, who, w, len(wait)), **places(s.all, i, who, w, len(wait))}


h.tell, h.One, h.Looks = tell, One, Looks      # what hand67 itself calls: lesson and Acts
