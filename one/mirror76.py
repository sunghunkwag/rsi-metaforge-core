"""Is what the hand gets wrong a habit of its teacher that no visit can show? Its moves beside its teacher's word, and beside the word the same teacher would have for the same body seen in a mirror (or with like limbs changed). argv: PROGRAM NET DIR(near rows) NAME TEACHER.pkl SX(reading:sign,..) SJ(joint:sign,..)"""
import sys, pickle
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [sys.argv[1], S + "one"]; sys.dont_write_bytecode = True
import numpy as np, torch, torch.nn.functional as F, hand76 as H, shaken76 as sh
from studies.liquid_mind import practice as P
h = H.h; torch.set_num_threads(1); k = pickle.load(open(sys.argv[2], "rb")); net = H.One(); net.load_state_dict({n: torch.from_numpy(v) for n, v in k["net"].items()}); d = np.random.default_rng(3); print(k["lessons"], "lessons"); f_ = lambda a: torch.from_numpy(np.array(a))
f = sys.argv[4]; L = sh.Shaken(f"{S}one/g67/looks/{f}.pkl"); D, J, much = map(int, open(f"{sys.argv[3]}/near/{f}.pkl.size").read().split()); st = h.Lived(f"{sys.argv[3]}/near/{f}.pkl", D, J, much); q = pickle.load(open(sys.argv[5], "rb")); w = {n: torch.from_numpy(np.array(v)) for n, v in q["hand"].items()}; hand, unit = P.Hand(D, J, np.random.default_rng(0), q["know"]), q["unit"]
(SX, GX), (SJ, GJ) = (map(np.array, zip(*[(abs(int(a)), 1 if int(b) > 0 else -1) for a, b in (x.split(":") for x in s.split(","))])) for s in sys.argv[6:8]); assert sorted(SX) == list(range(D)) and sorted(SJ) == list(range(J)); others = np.flatnonzero(L.visit < 300000)
def teacher(x, was, came, did, dt, clock, wait):
    y = np.zeros((len(x), J)); x, was = np.concatenate([x, came], 1), np.concatenate([was, came], 1)
    for t in np.unique(dt): i = dt == t; z = torch.from_numpy(hand.feel(x[i], (x[i] - was[i]) / t ** .5, clock[i], np.concatenate([did[i], np.repeat(did[i][:, -1:], 3, 1)], 1), float(t), wait[i])); y[i] = torch.tanh(F.linear(F.silu(F.linear(F.silu(F.linear(z, w["a.weight"], w["a.bias"])), w["b.weight"], w["b.bias"])), w["c.weight"], w["c.bias"])).detach().numpy()
    return y
B, M_ = 48, 32; rows = d.permutation(st.full())[:B]; B = len(rows)
for n in (1, 2, 4, 8):
    i = np.concatenate([(lambda c: c[d.integers(0, len(c), n)])(others[L.delay[others] == st.w[r]] if (L.delay[others] == st.w[r]).any() else others) for r in rows]); who = torch.arange(B).repeat_interleave(n); s = L.sums(torch.from_numpy(i), who, torch.ones(len(i)), B); *t, units = h.tell(s, D, J); when = np.sort(d.integers(0, 512, (B, M_)), 1)
    with torch.no_grad():
        codes = net.codes(*t); x = f_(st.x[rows[:, None], when]); m = f_(st.m[rows[:, None], when]); did = f_(st.q[rows[:, None], when]).float() / 50; still = f_(np.sqrt((np.asarray(st.x[rows, :8, :D], np.float64) ** 2).mean(1)).astype(np.float32))[:, None]
        g = h.shown(units, x[..., :D], x[..., D:], m[..., 0], m[..., 1], m[..., 2:4], m[..., 4], f_(when).float(), still, m[..., 5:7]); a = net(codes, *g[:3], did, g[3])[0].reshape(-1, J).numpy()
    label = f_(st.r[rows[:, None], when]).float().reshape(-1, J).numpy() / 125; X = x.reshape(-1, 2 * D).numpy().astype(float); M = m.reshape(-1, 8).numpy().astype(float); Q = did.reshape(-1, 5, J)[:, :3].numpy().astype(float); came = M[:, 2:4] / unit; wait = np.repeat(st.w[rows], M_).astype(int)
    b = teacher(X[:, :D], X[:, D:], came, Q, M[:, 0], M[:, 1], wait); c = np.zeros_like(b); c[:, SJ] = teacher(X[:, :D][:, SX] * GX, X[:, D:][:, SX] * GX, came, Q[:, :, SJ] * GJ, M[:, 0], M[:, 1], wait) * GJ
    per = lambda z: z.reshape(B, M_, J).__pow__(2).mean((1, 2)); p, r_, mid = per(a - label), per(a - c), per(a - (b + c) / 2); print(f"{f} looks {n} | teacher reckoned anew {per(b - label).mean():.3f} | the two words lie apart {per(b - c).mean():.3f} (a quarter: {per(b - c).mean() / 4:.3f}) | off from its teacher {p.mean():.3f}, from the one in the mirror {r_.mean():.3f}, the nearer in every visit {np.minimum(p, r_).mean():.3f} (the first in {(p < r_).mean():.2f}), from the middle of both {mid.mean():.3f}", flush=True)
