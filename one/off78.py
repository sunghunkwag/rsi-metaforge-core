"""How far a net is off its teacher's word of now in visits that were put down, all visits of a body: its moves are reckoned anew out of the looks and moments of home. argv: PROGRAM NET DIR NAMES.."""
import sys, pickle
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [sys.argv[1], S + "one"]; sys.dont_write_bytecode = True
import numpy as np, torch, hand75 as H, hand74
h = H.h; torch.set_num_threads(1); k = pickle.load(open(sys.argv[2], "rb")); net = H.One(); net.load_state_dict({n: torch.from_numpy(v) for n, v in k["net"].items()})
for f in sys.argv[4:]:
    L = hand74.Looks(f"{sys.argv[3]}/looks/{f}.pkl"); D, J, much = map(int, open(f"{sys.argv[3]}/near/{f}.pkl.size").read().split()); st = h.Lived(f"{sys.argv[3]}/near/{f}.pkl", D, J, much); ids = np.load(f"{sys.argv[3]}/near/{f}.pkl.v.npy"); every = []
    for v in np.unique(ids[:st.full()]):
        e = np.zeros((4, 512)); rows = np.flatnonzero(ids == v)[:4]; i = np.flatnonzero(L.visit == v); ages = L.age[i]
        if len(rows) < 4 or not len(i): continue
        for n in range(1, len(i) + 1):
            at, to = ages[n - 1], ages[n] if n < len(i) else 512; w = torch.ones(n); who = torch.zeros(n, dtype=torch.long); j = torch.from_numpy(i[:n]); s = {**{q: x.index_select(0, j).sum(0, keepdim=True) for q, x in L.all.items()}, "T": hand74.turns(L.all, j, who, w, 1), **hand74.places(L.all, j, who, w, 1)}
            with torch.no_grad():
                *t, units = H.tell(s, D, J); codes = net.codes(*t); codes = [c.expand(4, *c.shape[1:]) for c in codes]; units = {q: x.expand(4, *x.shape[1:]) if torch.is_tensor(x) and x.ndim and len(x) == 1 else x for q, x in units.items()}; when = np.arange(at, to); f_ = lambda a: torch.from_numpy(np.array(a)); x = f_(st.x[rows][:, when]); m = f_(st.m[rows][:, when]); did = f_(st.q[rows][:, when]).float() / 50; still = f_(np.sqrt((np.asarray(st.x[rows][:, :8, :D], np.float64) ** 2).mean(1)).astype(np.float32))[:, None]
                g = h.shown(units, x[..., :D], x[..., D:], m[..., 0], m[..., 1], m[..., 2:4], m[..., 4], f_(np.broadcast_to(when, (4, len(when)))).float(), still, m[..., 5:7]); does, _ = net(codes, *g[:3], did, g[3]); e[:, when] = ((does - f_(st.r[rows][:, when]).float() / 125) ** 2).mean(-1).numpy()
        every.append(e.mean(0))
    a = np.array(every); print(f"{f:36s} {len(a)} visits | off {a.mean():.4f} ({a.mean(1).std(ddof=1) / len(a) ** .5:.4f}) | by eighths", np.round(a.reshape(len(a), 8, 64).mean((0, 2)), 3), flush=True)
