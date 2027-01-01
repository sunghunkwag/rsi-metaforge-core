"""Would the square of where a reading stands tell more of what a joint does? Of plain ties, of ties times where readings stood, and of ties times the square of it: how large the mean over visits is beside its sway. argv: PROGRAM LOOKS.pkl.."""
import sys
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [sys.argv[1], S + "one"]; sys.dont_write_bytecode = True
import numpy as np, torch, hand74 as H
for f in sys.argv[2:]:
    L = H.Looks(f); D, J, n = L.D, L.J, 8; rows = [np.flatnonzero(L.visit == v)[:n] for v in np.unique(L.visit)]; rows = [r for r in rows if len(r) == n]; i = np.concatenate(rows); B = len(rows); a = {k: L.all[k][torch.from_numpy(i)].double().numpy().reshape(B, n, *L.all[k].shape[1:]) for k in ("S", "N", "M", "x1", "x2")}
    done = np.stack([a["S"][:, :, 6], a["S"][:, :, :6].sum(2)], 2); own, press = (np.stack([a[k][:, :, 6], a[k][:, :, :6].sum(2)], 2) for k in ("N", "M")); one = done / np.sqrt(own[..., None] * press[:, :, :, None] + 1e-30)                # of every look: (B, n, 2, D, J), from -1 to 1
    x = a["x1"] - a["x1"].mean(1, keepdims=True); x = x / (np.sqrt((x ** 2).mean(1, keepdims=True)) + 1e-9); q = x ** 2; q = (q - q.mean(1, keepdims=True)) / (q.std(1, keepdims=True) + 1e-9)
    plain = one.mean(1); by = np.einsum("bncdj,bnk->bcdjk", one - one.mean(1, keepdims=True), x) / n; bys = np.einsum("bncdj,bnk->bcdjk", one - one.mean(1, keepdims=True), q) / n
    for name, t in (("plain", plain), ("where", by), ("square of where", bys)):
        z = t.mean(0) / (t.std(0) + .05); top = np.argsort(-np.abs(z).reshape(-1))[:6]; at = list(zip(*np.unravel_index(top, z.shape))); print(f"{f.split('/')[-1]:26s} {B} visits {name:16s} " + " | ".join(f"{'soon' if c[0] == 0 else 'all'} j{c[2]}->{c[1]}{' by ' + str(c[3]) if len(c) > 3 else ''} {t[(slice(None), *c)].mean():+.2f} same {max((t[(slice(None), *c)] > 0).mean(), (t[(slice(None), *c)] < 0).mean()):.2f}" for c in at))
