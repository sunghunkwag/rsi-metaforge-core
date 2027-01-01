"""Is the push of the second form the slope of the share it speaks of? Made-up sights, double precision; usual = now. argv: PROGRAM"""
import sys, types; sys.path.insert(0, sys.argv[1])
import torch
from studies.liquid_mind import learn as LM
from studies.liquid_mind.mind import LEVELS, N, MINE
RIDGE = float(sys.argv[2]) if len(sys.argv) > 2 else 0.; torch.set_default_dtype(torch.float64) if '--double' in sys.argv else None; torch.manual_seed(0); torch.set_num_threads(1); T = LM.T; S = len(LM.SEEN); B, who = 24, torch.arange(24)
mix = (torch.randn(LEVELS, N, N) * .3 + torch.eye(N)).unsqueeze(1)
base = torch.randn(LEVELS, S, B, N) + torch.randn(LEVELS, 1, B, N)
own = torch.zeros(LEVELS, T + 1, B, N); own[:, list(LM.SEEN)] = base @ mix; new = (base + .7 * torch.randn_like(base) + .5 * torch.randn(LEVELS, 1, B, N)) @ mix
sure = torch.rand(T, B) > .1; sure[:, 3] = False                                                # one stretch without a sure moment
me = types.SimpleNamespace(device="cpu", words=None, mind=types.SimpleNamespace(common=torch.eye(N).expand(LEVELS, -1, -1).clone())); me.tongue = types.MethodType(LM.Learner.tongue, me)
def share(own, new):                                                                            # the shares themselves, straight from what they mean
    at = torch.tensor(LM.SEEN); s = sure[at - 1].float().unsqueeze(-1).double(); y, z = own[1:, at][..., MINE:].double(), new[1:, ..., MINE:].double(); n = s.sum(0).clamp_min(1)
    ym, zm = (y * s).sum(1) / n, (z * s).sum(1) / n; mid = (ym + zm).mean(1, keepdim=True) / 2; a, b = ((y - ym.unsqueeze(1)) * s).flatten(1, 2), ((z - zm.unsqueeze(1)) * s).flatten(1, 2); t = (s.sum(0) > 0).double()
    C = lambda *v: sum(q.transpose(1, 2) @ q for q in v)
    tot, off = C(a, b), C(a - b); w = tot.shape[-1]; r = RIDGE * torch.linalg.eigvalsh(tot.detach()).mean(-1); first = torch.stack([torch.trace(torch.linalg.solve(tot[l] + r[l] * torch.eye(w), off[l])) / w for l in range(LEVELS - 1)]).sum()
    return first, tot, off, (ym - mid) * t, (zm - mid) * t
own.requires_grad_(); new.requires_grad_()
LM_lerp = torch.Tensor.lerp_; torch.Tensor.lerp_ = lambda self, other, w: self.copy_(other.detach())   # usual = now
loss, sign = me.tongue({"anew": (who, new), "sure": sure}, {"own": own}); torch.Tensor.lerp_ = LM_lerp
ga, gb = torch.autograd.grad(loss / LM.TONGUE, (own, new)); print("signs", [round(v, 3) for v in sign], "loss", round(float(loss.detach()), 4))
first, tot, off, la, lb = share(own, new)
with torch.no_grad(): ev, U = torch.linalg.eigh(tot); ax = U * (ev + .03 * ev.mean(-1, keepdim=True)).rsqrt().unsqueeze(1)
da, db = la @ ax, lb @ ax; lie = ((da - db).square().sum(1) / (da.square() + db.square()).sum(1)).mean(-1).sum(); print("where things lie, by definition:", float(lie.detach()) / 2)
g1, g2 = torch.autograd.grad(first + lie, (own, new))
cos = lambda u, v: float((u * v).sum() / u.norm() / v.norm())
print("share not the same (what goes on), by definition:", float(first.detach()) / 2, " slope of the lesson against its slope: cosine", round(cos(ga, g1), 4), round(cos(gb, g2), 4), "size", round(float(ga.norm() / g1.norm()), 4), "")
with torch.no_grad():
    for name, f in (("say half as much along every direction", .5), ("the same", 1.)): s = me.words; print(name, "-> share", float(share(own * f, new * f)[0]) / 2)
bad = own.detach().clone(); bad[..., :] = bad; print("no number anywhere:", bool(torch.isfinite(ga).all() and torch.isfinite(gb).all()))
