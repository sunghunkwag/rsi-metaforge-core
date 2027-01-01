"""What the sums of what is done where tell: over the visits laid aside of a body, which of them come out alike every time. argv: PROGRAM LOOKS.pkl.."""
import sys
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [sys.argv[1], S + "one"]; sys.dont_write_bytecode = True
import numpy as np, torch, hand73 as H
for f in sys.argv[2:]:
    L = H.Looks(f); D, J = L.D, L.J; print(f.split("/")[-1], "readings", D, "joints", J)
    for n in (4, 8):
        rows = [np.flatnonzero(L.visit == v)[:n] for v in np.unique(L.visit)]; rows = [r for r in rows if len(r) == n]; i = torch.from_numpy(np.concatenate(rows)); who = torch.from_numpy(np.repeat(np.arange(len(rows)), n)); B = len(rows)
        s = {k: torch.zeros(B, *v.shape[1:]).index_add_(0, who, v.index_select(0, i)) for k, v in L.all.items()}; s["T"] = H.turns(L.all, i, who, torch.ones(len(i)), B); *t, T, units = H.tell(s, D, J); T = T.numpy(); tie = t[2].numpy()
        z = T.mean(0) / (T.std(0) + .05); top = np.argsort(-np.abs(z).reshape(-1))[:8]; print(f"  after {n} looks, {B} visits; joint does to reading (by where reading): " + " | ".join(f"{'soon' if c == 0 else 'all'} j{j}->{d} (by {k}) {T[:, c, d, j, k].mean():+.2f} same sign {max((T[:, c, d, j, k] > 0).mean(), (T[:, c, d, j, k] < 0).mean()):.2f}" for c, d, j, k in zip(*np.unravel_index(top, z.shape))))
        m = np.abs(tie.mean(0)) / (tie.std(0) + .05); best = np.argsort(-m.reshape(-1))[:4]; print("    plain ties that come out alike: " + " | ".join(f"bin {c} j{j}->{d} {tie[:, c, d, j].mean():+.2f} same sign {max((tie[:, c, d, j] > 0).mean(), (tie[:, c, d, j] < 0).mean()):.2f}" for c, d, j in zip(*np.unravel_index(best, m.shape))))
