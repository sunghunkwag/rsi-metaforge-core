"""Where the program's hand hears otherwise than the one that learns: which pair, and how large. argv: PROGRAM CRAFT.py LOOKS.pkl"""
import sys, pickle
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [sys.argv[1], S + "one"]; sys.dont_write_bytecode = True
import numpy as np, torch, hand74 as H
import importlib.util as U; spec = U.spec_from_file_location("craft59", sys.argv[2]); craft = U.module_from_spec(spec); spec.loader.exec_module(craft)
r = pickle.load(open(sys.argv[3], "rb")); D, J, rows = r["D"], r["J"], r["looks"][:6]; one = [H.h.look(x["x0"], x["mean"], x["off"], x["hands"] / 4, x["g"], x["alive"], x["over"], x["ticks"]) for x in rows]; every = {q: torch.from_numpy(np.stack([o[q] for o in one])) for q in H.KEYS}
s = {q: v.sum(0, keepdim=True) for q, v in every.items()}; s["T"] = None; s.update(H.places(every, torch.arange(6), torch.zeros(6, dtype=torch.long), torch.ones(6), 1)); *t, units = H.tell(s, D, J); mine = t[7][0][0].numpy(); sums = None
for x in rows:
    sees = x["mean"] + np.where(x["alive"][..., None] > 0, x["off"], 0); o = craft.look(x["x0"], sees, x["hands"] / 4, x["g"], x["over"], np.ones(len(x["hands"]), bool), x["ticks"]); sums = o if sums is None else {q: sums[q] + p for q, p in o.items()}
known, unit = craft.tell(sums); g = np.abs(known[6] - mine); i = np.argsort(-g.reshape(-1))[:6]
for c, a, b in zip(*np.unravel_index(i, g.shape)): print(f"kind {c} reading {a} where {b}: program {known[6][c, a, b]:+.3f} learner {mine[c, a, b]:+.3f} | live {unit['live'][a]} {unit['live'][b]}, gx by look {np.round([o['gx'][a] for o in one], 3)}, x1 {np.round([o['x1'][b] for o in one], 4)}, spread/size {unit['spread'][b] / unit['size'][b]:.2e}, moves {float(np.sqrt(sums['o2'][a] / 6) / unit['size'][a]):.1e}")
