"""Is the push of the fifth form the slope of the share it speaks of; does neither a loud stretch nor a loud direction win; is a broken update forgotten; and is nothing told through other wires that was not told? argv: PROGRAM PART"""
import os, sys, types, pickle; os.nice(9); open("/proc/self/oom_score_adj", "w").write("960"); sys.path.insert(0, sys.argv[1])
import numpy as np, torch
from studies.liquid_mind import learn as LM, wires as W
from studies.liquid_mind.mind import LEVELS, N, MINE
torch.manual_seed(0); torch.set_num_threads(1); T = LM.T; S = len(LM.SEEN); B, who = 24, torch.arange(24)
mix = (torch.randn(LEVELS, N, N) * .3 + torch.eye(N)).unsqueeze(1); some = torch.zeros(N); some[MINE:MINE + 40] = 1
base, lie = torch.randn(LEVELS, S, B, N), torch.randn(LEVELS, 1, B, N); sure = torch.rand(T, B) > .1; sure[:, 3] = False
def pair(mix, amp=1., per=None):
    v = some * (base + .3 * torch.randn_like(base)) + (1 - some) * torch.randn_like(base); w = (some + (1 - some) * amp) * (1. if per is None else per.view(1, 1, -1, 1)); return ((base + lie) * w) @ mix, ((v + lie) * w) @ mix
def lay(u): o = torch.zeros(LEVELS, T + 1, B, N); o[:, list(LM.SEEN)] = u; return o
def run(own, new, words=None, exact=False):
    me = types.SimpleNamespace(device="cpu", words=words, mind=types.SimpleNamespace(common=torch.eye(N).expand(LEVELS, -1, -1).clone())); me.tongue = types.MethodType(LM.Learner.tongue, me); keep = torch.Tensor.lerp_; torch.Tensor.lerp_ = (lambda self, other, w: self.copy_(other.detach())) if exact else keep; out = me.tongue({"anew": (who, new), "sure": sure}, {"own": own}); torch.Tensor.lerp_ = keep; return out, me
def value(own, new):
    at = torch.tensor(LM.SEEN); s = sure[at - 1].float().unsqueeze(-1).double(); n = s.sum(0, keepdim=True).clamp_min(1); g = [(v - (v * s).sum(1, keepdim=True) / n) * s for v in (own[1:, at][..., MINE:].double(), new[1:, ..., MINE:].double())]
    loud = (sum(v.square().sum((1, 3), keepdim=True) for v in g) / (2 * g[0].shape[-1] * n) + .01).rsqrt(); a, b = ((v * loud).flatten(1, 2) for v in g); C = lambda *v: sum(q.transpose(1, 2) @ q for q in v) / (2 * s.sum()); t0, t1 = C(a, b), C(a - b)
    floor = (.03 * t0.diagonal(dim1=1, dim2=2).mean(1)).detach().view(-1, 1, 1) * torch.eye(t0.shape[-1]).double(); return ((t0 - t1).unsqueeze(1) @ torch.linalg.inv(t0 + floor).unsqueeze(1)).squeeze(1).diagonal(dim1=1, dim2=2).mean(1)
u, v = pair(mix); own, new = lay(u).requires_grad_(), v.clone().requires_grad_(); (loss, sign), me = run(own, new, None, True); ga, gb = torch.autograd.grad(loss / LM.TONGUE, (own, new)); val = value(own, new); g1, g2 = torch.autograd.grad(-val.sum(), (own, new)); cos = lambda p, q: float((p * q).sum() / p.norm() / q.norm())
print("share the same: sign", [round(q, 3) for q in sign], "by definition", [round(float(q), 3) for q in val], "| slope against its slope: cosine", round(cos(ga, g1), 5), round(cos(gb, g2), 5), "size", round(float(ga.norm() / g1.norm()), 4))
for amp in (1., .5, .1): torch.manual_seed(1); u, v = pair(torch.eye(N), amp); print("what is not common said", amp, "times as loud -> share", [round(q, 3) for q in run(lay(u), v, None, True)[0][1]])
torch.manual_seed(1); u, v = pair(torch.eye(N), 1., torch.rand(B) * 3 + .2); print("stretches of any loudness -> share", [round(q, 3) for q in run(lay(u), v, None, True)[0][1]])
u, v = pair(mix); (_, first), me = run(lay(u), v); bad = v.clone(); bad[1, 0, 0, 40] = float("nan"); (l, _), me2 = run(lay(u), bad, me.words); print("after a broken update the averages are numbers:", bool(me2.words.isfinite().all()), "| a first update that is broken:", [float(q) if not isinstance(q, list) else q for q in run(lay(u), bad)[0]])
part = pickle.load(open(sys.argv[2], "rb")); names, told_, dice = {}, [], np.random.default_rng(3)
for (v_, k), r in sorted(part["stretches"].items()):
    name = part["packs"][part["pack"][v_]]["name"]
    if names.setdefault(name, 0) >= 1: continue
    names[name] += 1; x0, t0 = W.laid_out(r, LM.SEEN); x1, t1 = W.anew(r, LM.SEEN, dice); kinds = [c for c, _ in W.sheets(r)]; told_.append((name[:28], "+".join(sorted(set(kinds))), round(float(t0[-1].mean()), 2), round(float(t1[-1].mean()), 2))); assert x1.shape == x0.shape and t1.shape == t0.shape and x1.dtype == np.uint8
print("told of all places, as seen and through other wires:", told_)
