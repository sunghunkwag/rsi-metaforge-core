"""What the sums of where it pays to move what tell: over the visits laid aside of a body, which of them come out alike every time. argv: PROGRAM LOOKS.pkl.."""
import sys
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [sys.argv[1], S + "one"]; sys.dont_write_bytecode = True
import numpy as np, torch, hand74 as H
for f in sys.argv[2:]:
    L = H.Looks(f); D, J = L.D, L.J; print(f.split("/")[-1], "readings", D, "joints", J)
    for n in (4, 8):
        rows = [np.flatnonzero(L.visit == v)[:n] for v in np.unique(L.visit)]; rows = [r for r in rows if len(r) == n]; i = torch.from_numpy(np.concatenate(rows)); who = torch.from_numpy(np.repeat(np.arange(len(rows)), n)); B = len(rows)
        s = {k: torch.zeros(B, *v.shape[1:]).index_add_(0, who, v.index_select(0, i)) for k, v in L.all.items()}; s["T"] = None; s.update(H.places(L.all, i, who, torch.ones(len(i)), B)); *t, where, units = H.tell(s, D, J); pays, press = (x.numpy() for x in where); odd = t[0].numpy(); same = lambda x: max((x > 0).mean(), (x < 0).mean())
        for name, x in (("what came went with reading r where reading k stood", pays[:, :2]), ("what came went with joint j where reading k stood", press.transpose(0, 1, 3, 2))):
            z = x.mean(0) / (x.std(0) + .05); top = np.argsort(-np.abs(z).reshape(-1))[:10]; print(f"  after {n} looks, {B} visits; {name}: " + " | ".join(f"{'moment' if c == 0 else 'end'} {a} where {k} {x[:, c, a, k].mean():+.2f} same {same(x[:, c, a, k]):.2f}" for c, a, k in zip(*np.unravel_index(top, z.shape))))
        m = np.abs(odd.mean(0)) / (odd.std(0) + .05); print("    plain: " + " | ".join(f"{'gx' if c == 2 else 'yx'} {d} {odd[:, d, c].mean():+.2f} same {same(odd[:, d, c]):.2f}" for c in (2, 3) for d in np.argsort(-m[:, c])[:4]))
