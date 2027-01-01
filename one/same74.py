"""Checks of hand74: with what is new at naught it is hand73; order and sign of readings and joints make no difference; what is new gets a gradient. argv: PROGRAM NET LOOKS.pkl"""
import sys, pickle
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [sys.argv[1], S + "one"]; sys.dont_write_bytecode = True
import numpy as np, torch
import hand67 as h
import hand73; Old, tell67 = hand73.One, hand73.tell
import hand74 as H, shaken74 as shaken73
torch.set_num_threads(1); torch.manual_seed(0); k = pickle.load(open(sys.argv[2], "rb")); w = {n: torch.from_numpy(v) for n, v in k["net"].items()}; old = Old(); old.load_state_dict(w); new = H.One(); new.load_state_dict(w)
looks = shaken73.Shaken(sys.argv[3]); D, J = looks.D, looks.J; h.d = np.random.default_rng(3); s = looks.some(np.zeros(3), np.array([2, 8, 16])); print("D, J", D, J, "T", None if s["T"] is None else tuple(s["T"].shape))
g = torch.Generator().manual_seed(1); z, u, v = (torch.randn(3, 5, D, generator=g) for _ in range(3)); did, more = torch.randn(3, 5, 5, J, generator=g).clamp(-1, 1), torch.randn(3, 5, H.h.MORE, generator=g)
with torch.no_grad():
    *t, units = tell67({q: x for q, x in s.items() if q[0] not in "PQ"}, D, J); a, b = old(Old.codes(old, *t), z, v, u, did, more); *t2, _ = H.tell(s, D, J); c, e = new(new.codes(*t2), z, v, u, did, more); print("the old hand and the new one with naught in what is new: apart by", float((a - c).abs().max()), float((b - e).abs().max()))
    for m in (*new.po, *new.pj, new.pe, new.qe): m.weight.normal_(0, .1)
    a, b = new(new.codes(*t2), z, v, u, did, more); print("what is new makes a difference of", float((a - c).abs().mean()))
    pd, sd, pj, sj = torch.randperm(D), torch.sign(torch.randn(D)) * torch.exp(torch.randn(D)), torch.randperm(J), torch.sign(torch.randn(J)); r = {q: x.clone() for q, x in s.items()}
    r["S"] = s["S"][:, :, pd][:, :, :, pj] * sd[:, None] * sj; r["N"], r["M"] = s["N"][:, :, pd] * sd ** 2, s["M"][:, :, pj]; r["R"] = s["R"][:, :, pd][:, :, :, pd] * sd[:, None] * sd; r["Ra"], r["Rb"] = s["Ra"][:, :, pd] * sd ** 2, s["Rb"][:, :, pd] * sd ** 2
    for q, n in (("x1", 1), ("x2", 2), ("o2", 2), ("o3", 3), ("o4", 4), ("q2", 2)): r[q] = s[q][:, pd] * sd ** n
    for q in ("gx", "yx", "dr"): r[q] = s[q][:, pd] * torch.sign(sd)
    for q in ("hg", "hy"): r[q] = s[q][:, pj] * sj
    if s["T"] is not None: r["T"] = s["T"][:, :, pd][:, :, :, pj][:, :, :, :, pd] * sd[:, None, None] * sj[:, None] * sd
    for q in ("gx", "yx"): r["P" + q] = s["P" + q][:, pd][:, :, pd] * torch.sign(sd)[:, None] * sd; r["Q" + q] = s["Q" + q][:, pd]
    for q in ("hg", "hy"): r["P" + q] = s["P" + q][:, pj][:, :, pd] * sj[:, None] * sd; r["Q" + q] = s["Q" + q][:, pj]
    *t3, _ = H.tell(r, D, J); c, e = new(new.codes(*t3), z[..., pd] * torch.sign(sd), v[..., pd] * torch.sign(sd), u[..., pd] * torch.sign(sd), did[..., pj] * sj, more); print("other order, sign and unit: apart by", float((a[..., pj] * sj - c).abs().max()), float((b - e).abs().max()))
new = H.One(); new.load_state_dict(w); a, b = new(new.codes(*t2), z, v, u, did, more); (a ** 2).sum().backward(); print("gradients of what is new:", " ".join(f"{n} {float(p.grad.norm()):.2g}" for n, p in new.named_parameters() if n.split(".")[0] in ("pr", "pt", "pb", "lr", "lt", "lb", "po", "pj", "pe", "qe"))); print(sum(p.numel() for p in new.parameters()), "numbers, before", sum(p.numel() for p in old.parameters()))
