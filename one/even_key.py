"""Which joint maps come first by the cheap key? argv: PROGRAM FILE"""
import sys, time; S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [sys.argv[1], S + "one"]; sys.dont_write_bytecode = True
import numpy as np, even76 as v, itertools
D, J, (a, *h), n = v.home(f"{S}one/g67/looks/{sys.argv[2]}.pkl"); a, units = a; w = a["tie"].transpose(1, 0, 2); alive = units["live"] > 0; wide = np.log(units["spread"] + 1e-30); apart = (np.abs(wide[:, None] - wide[None]) < .5) & (alive[:, None] == alive[None]); whole = (w ** 2).sum(); t = time.time(); rows = []
for js in itertools.permutations(range(J)):
    for gs in itertools.product((1, -1), repeat=J):
        o = w[:, :, list(js)] * np.array(gs); m2, o2, c = (w ** 2).sum((1, 2)), (o ** 2).sum((1, 2)), np.einsum("dki,eki->de", w, o); r = np.where(apart[..., None], np.stack([m2[:, None] + o2[None] - 2 * c, m2[:, None] + o2[None] + 2 * c], -1), np.inf); rows.append((r.min((1, 2)).sum() / whole, js, gs, r))
rows.sort(key=lambda x: x[0]); print(f"{time.time() - t:.1f} s"); [print(round(k, 4), " ".join(f"{'+' if g > 0 else '-'}{j}" for j, g in zip(js, gs))) for k, js, gs, _ in rows[:24]]
print("tie by reading", [(d, round(float((w[d] ** 2).sum() / whole), 3)) for d in np.argsort(-(w ** 2).sum((1, 2)))[:12]], "live", int(alive.sum()))
