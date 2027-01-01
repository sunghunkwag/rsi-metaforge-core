"""The hand of the program beside the one that learns: the same looks, the same moments, the same net (with something in what is new). argv: PROGRAM(with practice) CRAFT.py NET LOOKS.pkl.."""
import sys, pickle
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [sys.argv[1], S + "one"]; sys.dont_write_bytecode = True
import numpy as np, torch, hand74 as H
import importlib.util as U; spec = U.spec_from_file_location("craft58", sys.argv[2]); craft = U.module_from_spec(spec); spec.loader.exec_module(craft); sys.argv.pop(2)
torch.manual_seed(0); k = pickle.load(open(sys.argv[2], "rb")); net = H.One(); net.load_state_dict({n: torch.from_numpy(v) for n, v in k["net"].items()})
with torch.no_grad():
    for m in (*net.tt, *net.ttj, net.et, net.jt, *net.po, *net.pj, net.pe, net.qe):
        if float(m.weight.abs().max()) == 0: m.weight.normal_(0, .1)
hand = craft.Craft({n: v.numpy() for n, v in net.state_dict().items()})
for f in sys.argv[3:]:
    r = pickle.load(open(f, "rb")); D, J, rows = r["D"], r["J"], r["looks"][:6]; L = H.Looks.__new__(H.Looks); one = [H.h.look(x["x0"], x["mean"], x["off"], x["hands"] / 4, x["g"], x["alive"], x["over"], x["ticks"]) for x in rows]; every = {q: torch.from_numpy(np.stack([o[q] for o in one])) for q in H.KEYS}
    s = {q: v.sum(0, keepdim=True) for q, v in every.items()}; s["T"] = H.turns(every, torch.arange(6), torch.zeros(6, dtype=torch.long), torch.ones(6), 1); s.update(H.places(every, torch.arange(6), torch.zeros(6, dtype=torch.long), torch.ones(6), 1)); *t, units = H.tell(s, D, J); codes = net.codes(*t); t = [*t[:6], *t[7], t[6]]; d = np.random.default_rng(2)
    z, w, u, did, more = (d.normal(size=(1, 7, *q)).astype(np.float32) for q in ((D,), (D,), (D,), (5, J), (H.h.MORE,)))
    with torch.no_grad(): a, v = net(codes, *map(torch.from_numpy, (z, w, u, did, more)))
    sums = None
    for x in rows:
        sees = x["mean"] + np.where(x["alive"][..., None] > 0, x["off"], 0); o = craft.look(x["x0"], sees, x["hands"] / 4, x["g"], x["over"], np.ones(len(x["hands"]), bool), x["ticks"]); sums = o if sums is None else {q: sums[q] + p for q, p in o.items()}
    known, unit = craft.tell(sums); b, c = hand.does(hand.wired(known), z[0], w[0], u[0], did[0], more[0]); gaps = [float(np.abs(p - q.numpy()[0]).max()) for p, q in zip(known, t) if p is not None]
    print(f"{f.split('/')[-1]:24s} D {D} J {J} | told apart by " + " ".join(f"{g:.1e}" for g in gaps) + f" | moves by {np.abs(a[0].numpy() - b).max():.1e}, worth by {np.abs(v[0].numpy() - c).max():.1e}, both of them as large as {np.abs(b).mean():.2f} {np.abs(c).mean():.2f} | with what is new: {known[8] is not None}")
    if max(gaps[:2]) > 1e-2:
        g = np.abs(known[1] - t[1].numpy()[0]); i, j = np.nonzero(g > 1e-2); own = (units["live"][0].numpy(), (s["o2"][0] / 6).sqrt().numpy() / units["size"][0].numpy()); print("   even parts apart (reading, which, how much, here, there, live, moved/size):", "; ".join(f"{a} {b} {g[a, b]:.2f} {known[1][a, b]:.2f} {t[1][0, a, b]:.2f} {own[0][a]:.0f} {own[1][a]:.1e}" for a, b in list(zip(i, j))[:14]))
