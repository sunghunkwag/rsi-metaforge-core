"""Is the push of the third form the slope of the volumes it speaks of, and does what is said otherwise cost nothing? argv: PROGRAM"""
import sys, types; sys.path.insert(0, sys.argv[1])
import torch
from studies.liquid_mind import learn as LM
from studies.liquid_mind.mind import LEVELS, N, MINE
torch.manual_seed(0); torch.set_num_threads(1); T = LM.T; S = len(LM.SEEN); B, who = 24, torch.arange(24)
mix = (torch.randn(LEVELS, N, N) * .3 + torch.eye(N)).unsqueeze(1); some = torch.zeros(N); some[MINE:MINE + 40] = 1            # forty directions are said the same but for a little, the others are independent
base, lie = torch.randn(LEVELS, S, B, N), torch.randn(LEVELS, 1, B, N)
def pair(mix, amp=1.): u = base + lie; v = some * (base + lie + .3 * torch.randn_like(base) + .3 * torch.randn_like(lie)) + (1 - some) * (torch.randn_like(base) + torch.randn_like(lie)); w = some + (1 - some) * amp; return (u * w) @ mix, (v * w) @ mix
sure = torch.rand(T, B) > .1; sure[:, 3] = False
def run(own_, new, usual_is_now=True):
    me = types.SimpleNamespace(device="cpu", words=None, mind=types.SimpleNamespace(common=torch.eye(N).expand(LEVELS, -1, -1).clone())); me.tongue = types.MethodType(LM.Learner.tongue, me)
    keep = torch.Tensor.lerp_; torch.Tensor.lerp_ = lambda self, other, w: self.copy_(other.detach()); out = me.tongue({"anew": (who, new), "sure": sure}, {"own": own_}); torch.Tensor.lerp_ = keep; return out, me
def lay(u): o = torch.zeros(LEVELS, T + 1, B, N); o[:, list(LM.SEEN)] = u; return o
def value(own, new):
    at = torch.tensor(LM.SEEN); s = sure[at - 1].float().unsqueeze(-1).double(); y, z = own[1:, at][..., MINE:].double(), new[1:, ..., MINE:].double(); n = s.sum(0).clamp_min(1)
    ym, zm = (y * s).sum(1) / n, (z * s).sum(1) / n; mid = (ym + zm).mean(1, keepdim=True) / 2; t = (s.sum(0) > 0).double(); a, b = ((y - ym.unsqueeze(1)) * s).flatten(1, 2), ((z - zm.unsqueeze(1)) * s).flatten(1, 2); la, lb = (ym - mid) * t, (zm - mid) * t
    C = lambda n, *v: sum(q.transpose(1, 2) @ q for q in v) / (2 * n); w = a.shape[-1]; one = torch.eye(w).double()
    t0, t1, l0, l1 = C(s.sum(), a, b), C(s.sum(), a - b), C(t.sum(), la, lb), C(t.sum(), la - lb); f = [.1 * one] * 2
    with torch.no_grad(): ev, U = torch.linalg.eigh(t0 + f[0]); ax = U * ev.rsqrt().unsqueeze(1); ev, U = torch.linalg.eigh(ax.transpose(1, 2) @ (t1 + f[0]) @ ax); ax = ax @ U
    d = lambda m: (ax.transpose(1, 2) @ m @ ax).diagonal(dim1=1, dim2=2)
    parts = (torch.logdet(t1 + f[0]) - torch.logdet(t0 + f[0])).sum() / w, (d(l1 + f[1]).log() - d(l0 + f[1]).log()).sum() / w; global last; last = [round(float(q.detach()), 3) for q in parts]
    return sum(parts)
u, v = pair(mix); own, new = lay(u).requires_grad_(), v.clone().requires_grad_()
(loss, sign), me = run(own, new); ga, gb = torch.autograd.grad(loss / LM.TONGUE, (own, new)); val = value(own, new); g1, g2 = torch.autograd.grad(val, (own, new))
cos = lambda p, q: float((p * q).sum() / p.norm() / q.norm())
print("directions in common (40 of 96 were made so, share .92):", [round(q, 1) for q in sign], " value", round(float(val.detach()), 4)); print("slope against its slope: cosine", round(cos(ga, g1), 4), round(cos(gb, g2), 4), "size", round(float(ga.norm() / g1.norm()), 4), "numbers:", bool(torch.isfinite(ga).all() and torch.isfinite(gb).all()))
torch.manual_seed(1)
for amp in (1., .7, .5, .2): torch.manual_seed(1); u, v = pair(torch.eye(N), amp); print("what is not common said", amp, "times as loud -> value", round(float(value(lay(u), v)), 4), "goes, lies:", last)
