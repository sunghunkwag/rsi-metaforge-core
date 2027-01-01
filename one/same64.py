import sys, torch
sys.path[:0] = ["/tmp/claude-0/s/727497978870/scratchpad/ways/next55", "/tmp/claude-0/s/727497978870/scratchpad/one"]; sys.dont_write_bytecode = True
import hand64 as n, hand64_old as o
torch.manual_seed(1); a, b = n.One(), o.One(); b.load_state_dict(a.state_dict()); r = lambda *k: torch.randn(*k); D, J, B, T = 9, 3, 5, 50
for q in (a, b): torch.manual_seed(2); torch.nn.init.normal_(q.ga.weight, 0, .1)
z, w, u, did, luck, more, stats = r(B, T, D), r(B, T, D), r(B, T, D), r(B, T, 4, J), r(B, T, 4, J), r(B, T, 7), r(B, D, 4); out = []
for m, q in ((n, a), (o, b)): t = m.Ties(B, D, J); t.hear(z[:, :20], w[:, :20], did[:, :20], luck[:, :20], more[:, :20, 3:5]); t.hear(z[:, 20:], w[:, 20:], did[:, 20:], luck[:, 20:], more[:, 20:, 3:5]); c = q.codes(*t.tell(stats)); out.append((c, q(c, z, w, u, did, more)))
print("same as before:", float((out[0][1] - out[1][1]).abs().max()), [float((x - y).abs().max()) for x, y in zip(out[0][0], out[1][0])])
# order and sign of readings and joints make no difference
p, k, s, v = torch.randperm(D), torch.randperm(J), torch.sign(r(D)), torch.sign(r(J)); t = n.Ties(B, D, J); t.hear((z * s)[..., p], (w * s)[..., p], (did * v)[..., k], (luck * v)[..., k], more[..., 3:5]); st = stats.clone(); st[..., 3] *= s; y = a(a.codes(*t.tell(st[:, p])), (z * s)[..., p], (w * s)[..., p], (u * s)[..., p], (did * v)[..., k], more); print("order and sign:", float((y - (out[0][1] * v)[..., k]).abs().max()), "of", float(y.abs().max()))
