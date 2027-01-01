"""The running numbers by which the eye evens out what it shows, counted anew with the weights as they stand, over the same stretches of the memory for everybody: so no jump and no lag of them is left. argv: PROGRAM COPY CHECKPOINT OUT [--mean] [--many N]"""
import os, sys, pickle, time, copy
os.nice(8); open("/proc/self/oom_score_adj", "w").write("960"); sys.path.insert(0, sys.argv[1]); os.environ.update(LRU_CACHE_CAPACITY="1", ONEDNN_PRIMITIVE_CACHE_CAPACITY="1")
import numpy as np, torch, torch.nn.functional as F   # noqa: E402
torch.set_num_threads(1); torch.set_grad_enabled(False)
from studies.liquid_mind import aside as A, learn as L, cells   # noqa: E402
from studies.liquid_mind.mind import Mind   # noqa: E402
one = A.slow_of(sys.argv[2], "--mean" in sys.argv); slow = one["slow"]; mind = Mind(); A.put_on(mind, slow); mind.eval(); learner = L.Learner(mind, 0); began = time.time(); many = int(sys.argv[sys.argv.index("--many") + 1]) if "--many" in sys.argv else 640
kept = pickle.load(open(sys.argv[3], "rb")); mem = kept["memory"]; mem = mem.visits if hasattr(mem, "visits") else mem["visits"]; rs = [r for v in sorted(mem) for k, r in sorted(mem[v].items())]; dice = np.random.default_rng(17); rs = [rs[i] for i in dice.permutation(len(rs))[:many]]; del kept, mem
def inside(e, x):
    h = torch.cat([x.view(len(x), e.slots, e.per), e.glance(x).unsqueeze(1).expand(-1, e.slots, -1)], -1).transpose(0, 1); return torch.bmm(h, e.a).transpose(0, 1).reshape(len(x), -1).float()
def out(e, h): h = F.gelu(e.norm(h)).view(len(h), e.slots, -1).transpose(0, 1); return torch.bmm(h, e.b).transpose(0, 1).reshape(h.shape[1], -1) + e.shift
X = []
for g in range(0, len(rs), 16):
    b = learner._put(rs[g:g + 16], [], 0); x, dx, x_far, stir = learner.sights(b); s = b["sure"].flatten(); X.append(torch.cat([(x + stir)[1:].flatten(0, 1)[s][::2], x[1:].flatten(0, 1)[s][::2]]).half())
X = torch.cat(X).float(); new = {}; up = X
for i, e in enumerate(mind.encoders):
    s = [0, 0., 0.]
    for x in up.split(4096): h = inside(e, x).double(); s = [s[0] + len(h), s[1] + h.sum(0), s[2] + h.square().sum(0)]
    m = s[1] / s[0]; v = s[2] / s[0] - m * m; was = e.norm.running_var.clone(); e.norm.running_mean.copy_(m.float()); e.norm.running_var.copy_(v.float()); r = (v.float() / was.clamp_min(1e-9)); print(f"level {i}: counted anew against what ran along: middle {float(r.median()):.2f}, a tenth below {float(r.quantile(.1)):.2f}, a tenth above {float(r.quantile(.9)):.2f}")
    up = torch.cat([out(e, inside(e, x)) for x in up.split(4096)]); up = up[len(up) // 2:] if i == 0 else up
    for n in ("running_mean", "running_var"):
        k = f"encoders.{i}.norm.{n}"; old = slow["buffer"][k]; slow["buffer"][k] = getattr(e.norm, n).numpy().astype(old.dtype) if isinstance(old, np.ndarray) else getattr(e.norm, n).clone().to(old.dtype)
# and the size of what there is to be foreseen, by which surprise is measured and with it the pace of the law: by one measure for everybody (about the middle of the stretch), with the eye that is read and the numbers just counted
got = np.zeros((2, 3))
for g in range(0, min(len(rs), 320), 16):
    b = learner._put(rs[g:g + 16], [], 0); x, dx, x_far, stir = learner.sights(b); y = learner.latents(b, x, x_far, stir)[1][:, 1:]; sure = b["sure"].float()
    off = (y - (y * sure.unsqueeze(-1)).sum(1, keepdim=True) / sure.sum(0).clamp_min(1).view(1, 1, -1, 1)).square().mean(-1) * sure; got += np.stack([off.sum((1, 2)).numpy(), np.full(3, float(sure.sum()))])
old = slow["buffer"]["spread"]; new = got[0] / got[1]; print("spread", np.round(np.asarray(old, float), 3).tolist(), "->", np.round(new, 3).tolist())
slow["buffer"]["spread"] = new.astype(old.dtype) if isinstance(old, np.ndarray) else torch.tensor(new, dtype=old.dtype)
pickle.dump(one, open(sys.argv[4], "wb"), 5); print(len(X) // 2, "moments", round(time.time() - began), "s")
