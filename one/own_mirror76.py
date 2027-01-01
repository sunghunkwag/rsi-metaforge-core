"""In the visits a hand has led itself: does it take one leg for the other? argv: PROGRAM NET DIR NAME TEACHER.pkl SX(reading:sign,..) SJ(joint:sign,..)"""
import sys, pickle
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [sys.argv[1], S + "one"]; sys.dont_write_bytecode = True
import numpy as np, torch, torch.nn.functional as F, hand76 as H, shaken76 as sh
from studies.liquid_mind import practice as P
h = H.h; torch.set_num_threads(1); k = pickle.load(open(sys.argv[2], "rb")); net = H.One(); net.load_state_dict({n: torch.from_numpy(v) for n, v in k["net"].items()}); d = np.random.default_rng(3); print(k["lessons"], "lessons"); f_ = lambda a: torch.from_numpy(np.array(a))
f = sys.argv[4]; L = sh.Shaken(f"{S}one/g67/looks/{f}.pkl"); led = H.led_by(f"{sys.argv[3]}/near/{f}.pkl", 300000); ids = led.ids(); D, J = led.D, led.J; q = pickle.load(open(sys.argv[5], "rb")); w = {n: torch.from_numpy(np.array(v)) for n, v in q["hand"].items()}; hand, unit = P.Hand(D, J, np.random.default_rng(0), q["know"]), q["unit"]; (SX, GX), (SJ, GJ) = (map(np.array, zip(*[(abs(int(a)), 1 if int(b) > 0 else -1) for a, b in (x.split(":") for x in s.split(","))])) for s in sys.argv[6:8]); SX, GX = np.r_[SX, D, D + 1], np.r_[GX, 1, 1]; others = np.flatnonzero(L.visit < 300000)
def teacher(x, was, did, dt, clock, wait):
    y = np.zeros((len(x), J))
    for t in np.unique(dt): i = dt == t; z = torch.from_numpy(hand.feel(x[i], (x[i] - was[i]) / t ** .5, clock[i], np.concatenate([did[i], np.repeat(did[i][:, -1:], 3, 1)], 1), float(t), wait[i])); y[i] = torch.tanh(F.linear(F.silu(F.linear(F.silu(F.linear(z, w["a.weight"], w["a.bias"])), w["b.weight"], w["b.bias"])), w["c.weight"], w["c.bias"])).detach().numpy()
    return y
for v in np.unique(ids)[:8]:
    rows = np.flatnonzero(ids == v); mine = L.order[int(v)]; out = []
    for age in (16, 64, 160, 320, 448):
        n = max(1, int((L.age[mine] <= age).sum())); same = others[L.delay[others] == led.w[rows[0]]]; same = same if len(same) else others; res = []
        for pick in (mine[:n], same[d.integers(0, len(same), n)]):
            s = L.sums(torch.from_numpy(pick), torch.zeros(n, dtype=torch.long), torch.ones(n), 1); *t, units = h.tell(s, D, J); when = np.sort(d.integers(age, min(age + 64, 512), (4, 32)), 1)
            with torch.no_grad():
                codes = [c.expand(4, *c.shape[1:]) for c in net.codes(*t)]; u = {a: x.expand(4, *x.shape[1:]) for a, x in units.items()}; x = f_(led.x[rows[:, None], when]); m = f_(led.m[rows[:, None], when]); did = f_(led.q[rows[:, None], when]).float() / 50; still = f_(np.sqrt((np.asarray(led.x[rows, :8, :D], np.float64) ** 2).mean(1)).astype(np.float32))[:, None]
                g = h.shown(u, x[..., :D], x[..., D:], m[..., 0], m[..., 1], m[..., 2:4], m[..., 4], f_(when).float(), still, m[..., 5:7]); a = net(codes, *g[:3], did, g[3])[0].reshape(-1, J).numpy()
            label = f_(led.r[rows[:, None], when]).float().reshape(-1, J).numpy() / 125; X = x.reshape(-1, 2 * D).numpy().astype(float); M = m.reshape(-1, 8).numpy().astype(float); Q = did.reshape(-1, 5, J)[:, :3].numpy().astype(float); came = M[:, 2:4] / unit; now, was = np.concatenate([X[:, :D], came], 1), np.concatenate([X[:, D:], came], 1); wait = np.repeat(led.w[rows], 32).astype(int)
            b, c = teacher(now, was, Q, M[:, 0], M[:, 1], wait), np.zeros_like(label); c[:, SJ] = teacher(now[:, SX] * GX, was[:, SX] * GX, Q[:, :, SJ] * GJ, M[:, 0], M[:, 1], wait) * GJ; res += [((a - label) ** 2).mean(), ((a - c) ** 2).mean(), ((a - (b + c) / 2) ** 2).mean()]
        out.append([n, ((b - label) ** 2).mean(), ((b - c) ** 2).mean()] + res)
    o = np.array(out); print(f"visit {v} delay {led.w[rows[0]]} looks {o[:, 0].astype(int)} | (teacher reckoned anew {o[:, 1].mean():.3f}; the two words apart {np.round(o[:, 2], 2)}) | its looks: from the teacher {np.round(o[:, 3], 2)}, in the mirror {np.round(o[:, 4], 2)}, from the middle {np.round(o[:, 5], 2)} | other looks: {np.round(o[:, 6], 2)}, {np.round(o[:, 7], 2)}", flush=True)
