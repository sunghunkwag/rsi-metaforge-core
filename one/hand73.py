"""hand67, which hears besides what a joint does WHERE: in a car what the pedal does to the place goes with where it looks, in an arm what the shoulder does goes with how it stands. Sums over looks of what every joint does to every reading say nothing of that (they come to nothing where a car looks everywhere); so the sums of the same
times where every reading stood at that look are kept too: a joint, a reading, and the reading by which it turns. Everything else is hand67, and with what is new at naught it is the very same hand."""
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
import hand67 as h
from hand67 import *    # noqa: F401,F403
from hand67 import RE, RO, LAYERS, E
told_before = h.tell
QT, FEW, MOST_T = int(E("QT", 8)), 3., int(E("MOST_T", 20000))


def turns(every, i, who, w, B):
    """Sums over the looks i of the visits who (in order), each counting w: what every joint did to every reading, soon and at all, times where every reading stood. (B, 2, D, J, D) or nothing where that is too much."""
    a, x = every["S"].index_select(0, i), every["x1"].index_select(0, i); n, _, D, J = a.shape
    if D * D * J > MOST_T: return None
    a = (torch.stack([a[:, 6], a[:, :6].sum(1)], 1) * w.view(-1, 1, 1, 1)).reshape(n, -1); ends = torch.bincount(who, minlength=B).cumsum(0).tolist(); return torch.stack([a[p:q].T @ x[p:q] for p, q in zip([0] + ends, ends)]).view(B, 2, D, J, D)


def tell(s, D, J):
    *t, units = told_before(s, D, J)
    if s.get("T") is None: return (*t, None, units)
    n = s["one"][:, :1].clamp(min=1); two = lambda k: torch.stack([s[k][:, 6], s[k][:, :6].sum(1)], 1); live = units["live"]; x = s["T"] - two("S")[..., None] * (s["x1"] / n)[:, None, None, None]
    x = x / (two("N")[..., None] * two("M")[:, :, None] + 1e-30).sqrt()[..., None] / units["spread"][:, None, None, None]; return (*t, 2 * x.clamp(-1, 1) * (n / (n + FEW))[:, :, None, None, None] * (live[:, :, None, None] * live[:, None, None])[:, None], units)


class One(h.One):
    def __init__(s):
        super().__init__(); no = lambda i, o: nn.Linear(i, o, False); many = lambda f: nn.ModuleList([f() for _ in range(LAYERS)])
        s.td, s.tk, s.tj = (many(lambda: no(RO, QT)) for _ in range(3)); s.ld, s.lk, s.lj = (many(lambda: no(2, QT)) for _ in range(3)); s.tt, s.ttj, s.et, s.jt = many(lambda: no(2 * QT, RO)), many(lambda: no(QT, RO)), no(4, RE), no(2, RE)
        for m in (*s.tt, *s.ttj, s.et, s.jt): nn.init.zeros_(m.weight)
    def load_state_dict(s, k, strict=True): return super().load_state_dict({**s.state_dict(), **k}, strict)
    def codes(s, odd, even, tie, rel, oddj, whole, turn=None):
        if turn is None: return super().codes(odd, even, tie, rel, oddj, whole)
        B, _, D, J, _ = turn.shape; hard_t = turn.abs(); w, hard, hardr, back, hardb = whole[:, None], tie.abs(), rel.abs(), tie.transpose(2, 3), tie.abs().transpose(2, 3)
        o, e = s.o0(odd), s.e0(torch.cat([even, hard.mean(3).transpose(1, 2), hardr.mean(3).transpose(1, 2), w.expand(-1, D, -1)], -1)) + s.et(4 * torch.cat([hard_t.mean((3, 4)), hard_t.mean((2, 3))], 1).transpose(1, 2)); q, g = s.q0(oddj), s.j0(torch.cat([hard.mean(2).transpose(1, 2), oddj.abs(), w.expand(-1, J, -1)], -1)) + s.jt(4 * hard_t.mean((2, 4)).transpose(1, 2))
        by = lambda m, x, law: torch.einsum("bkiq,qk->biq", m @ x[:, None], law.weight); T1, T2, size = turn.reshape(B, 2 * D * J, D), turn.permute(0, 1, 3, 4, 2).reshape(B, 2 * J * D, D), (D * J) ** -.5
        for l in range(LAYERS):
            a = s.whole[l](torch.cat([e.mean(1), g.mean(1)], 1))[:, None]; x, y, u, v = torch.tanh(s.fo[l](o)), torch.tanh(s.go[l](q)), torch.tanh(s.fe[l](e)), torch.tanh(s.ge[l](g))
            mo, me = torch.cat([by(tie, y, s.ties[l]) * J ** -.5, by(rel, torch.tanh(s.ro[l](o)), s.rels[l]) * D ** -.5], -1), torch.cat([by(hard, v, s.hard[l]) / J, by(hardr, torch.tanh(s.re[l](e)), s.hardr[l]) / D], -1); no, ne = by(back, x, s.ties[l]) * D ** -.5, by(hardb, u, s.hard[l]) / D
            i, k, j = torch.tanh(s.td[l](o)), torch.tanh(s.tk[l](o)), torch.tanh(s.tj[l](q)); P, R = (T1 @ k).view(B, 2, D, J, QT), (T2 @ i).view(B, 2, J, D, QT); there = torch.cat([(torch.einsum("bcdjq,bjq->bcdq", P, j) * s.ld[l].weight.T[:, None]).sum(1), (torch.einsum("bcjkq,bjq->bckq", R, j) * s.lk[l].weight.T[:, None]).sum(1)], -1) * size; herej = (torch.einsum("bcdjq,bdq->bcjq", P, i) * s.lj[l].weight.T[:, None]).sum(1) * size
            n, m = s.turn[l], s.turnj[l]; p, pj = n.o(torch.cat([o, mo], -1)) + s.tt[l](there), m.o(torch.cat([q, no], -1)) + s.ttj[l](herej); b, c = F.silu(n.e(torch.cat([e, me, p.abs(), a.expand(-1, D, -1)], -1))), F.silu(m.e(torch.cat([g, ne, pj.abs(), a.expand(-1, J, -1)], -1)))
            e, o, g, q = e + n.f(b), o + p * n.g(b), g + m.f(c), q + pj * m.g(c)
        return e, o, g, q, s.end(torch.cat([e.mean(1), g.mean(1)], 1))


class Looks(h.Looks):
    def some(s, wait, many):
        """As in hand67, with the sums of what is done where."""
        i, who = [], []
        for b, (w, n) in enumerate(zip(wait, many)):
            own = s.first[int(w)][int(h.d.integers(len(s.first[int(w)])))][:n]; own = own if h.d.random() < .7 or n == 1 else s.same[int(w)][h.d.integers(0, len(s.same[int(w)]), n)]
            if len(own) < n: own = np.concatenate([own, s.same[int(w)][h.d.integers(0, len(s.same[int(w)]), n - len(own))]])
            i.append(own); who.append(np.full(len(own), b))
        i, who = torch.from_numpy(np.concatenate(i)), torch.from_numpy(np.concatenate(who)); return {**{k: torch.zeros(len(wait), *v.shape[1:]).index_add_(0, who, v.index_select(0, i)) for k, v in s.all.items()}, "T": turns(s.all, i, who, torch.ones(len(i)), len(wait))}


h.tell, h.One, h.Looks = tell, One, Looks      # what hand67 itself calls: lesson and Acts
lesson, Acts, Head, Lived, AGES, VISIT, KEYS = h.lesson, h.Acts, h.Head, h.Lived, h.AGES, h.VISIT, h.KEYS
