"""Which part of what it has heard in its own visits misleads it? argv: PROGRAM NET DIR NAME AGE"""
import sys, pickle
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [sys.argv[1], S + "one"]; sys.dont_write_bytecode = True
import numpy as np, torch, hand76 as H, shaken76 as sh
h = H.h; torch.set_num_threads(1); k = pickle.load(open(sys.argv[2], "rb")); net = H.One(); net.load_state_dict({n: torch.from_numpy(v) for n, v in k["net"].items()}); d = np.random.default_rng(3); print(k["lessons"], "lessons"); f_ = lambda a: torch.from_numpy(np.array(a))
def off(t, units, st, rows, when):
    with torch.no_grad():
        codes = net.codes(*t); x = f_(st.x[rows[:, None], when]); m = f_(st.m[rows[:, None], when]); did = f_(st.q[rows[:, None], when]).float() / 50; still = f_(np.sqrt((np.asarray(st.x[rows, :8, :st.D], np.float64) ** 2).mean(1)).astype(np.float32))[:, None]
        g = h.shown(units, x[..., :st.D], x[..., st.D:], m[..., 0], m[..., 1], m[..., 2:4], m[..., 4], f_(when).float(), still, m[..., 5:7]); does, _ = net(codes, *g[:3], did, g[3]); return ((does - f_(st.r[rows[:, None], when]).float() / 125) ** 2).mean((1, 2)).numpy()
f, age = sys.argv[4], int(sys.argv[5]); L = sh.Shaken(f"{S}one/g67/looks/{f}.pkl"); led = H.led_by(f"{sys.argv[3]}/near/{f}.pkl", 300000); ids = led.ids(); rows = np.arange(led.full()); others = np.flatnonzero(L.visit < 300000); own_i, own_w, oth_i = [], [], []
for b, r in enumerate(rows):
    mine = L.order[int(ids[r])]; n = max(1, int((L.age[mine] <= age).sum())); own_i.append(mine[:n]); own_w.append(np.full(n, b)); same = others[L.delay[others] == led.w[r]]; same = same if len(same) else others; oth_i.append(same[d.integers(0, len(same), n)])
w = torch.from_numpy(np.concatenate(own_w)); one = torch.ones(len(w)); a = L.sums(torch.from_numpy(np.concatenate(own_i)), w, one, len(rows)); b = L.sums(torch.from_numpy(np.concatenate(oth_i)), w, one, len(rows)); when = np.sort(d.integers(age, min(age + 64, 512), (len(rows), 32)), 1); *A, ua = H.h.tell(a, led.D, led.J); *B, ub = H.h.tell(b, led.D, led.J)
e = off(A, ua, led, rows, when); g = off(B, ub, led, rows, when); print(f, "from moment", age, "| its looks", np.round(e.reshape(-1, 4).mean(1), 2), round(float(e.mean()), 3), "| other looks", np.round(g.reshape(-1, 4).mean(1), 2), round(float(g.mean()), 3), "| delays", led.w[rows][::4])
for i, n in enumerate("odd even tie rel oddj whole turn where".split()):
    x, y = list(A), list(B); x[i], y[i] = B[i], A[i]; apart = float(((A[i] - B[i]) ** 2).mean() ** .5) if torch.is_tensor(A[i]) else float(((A[i][0] - B[i][0]) ** 2).mean() ** .5); print(f"   {n:6s} its looks with this part of others {off(x, ua, led, rows, when).mean():.3f} | other looks with this part of its own {off(y, ub, led, rows, when).mean():.3f} | apart {apart:.3f}")
print(f"   units  its looks with this part of others {off(A, ub, led, rows, when).mean():.3f} | other looks with this part of its own {off(B, ua, led, rows, when).mean():.3f}")
for n in ua:
    u = dict(ub); u[n] = ua[n]; print(f"      unit {n}: {off(B, u, led, rows, when).mean():.3f}", end="")
print(); ODD = "x1/size skew gx yx dr sign_still".split()
for c in range(6): x = list(B); x[0] = B[0].clone(); x[0][..., c] = A[0][..., c]; print(f"      odd {ODD[c]}: {off(x, ub, led, rows, when).mean():.3f}", end="")
print(); q = (A[0] - B[0]).abs().mean(0).numpy(); print("   apart by reading, odd x1/size", np.round(q[:, 0], 2)); print("   x1 its", np.round((a["x1"] / a["one"][:, :1]).mean(0).numpy(), 2), "\n   others", np.round((b["x1"] / b["one"][:, :1]).mean(0).numpy(), 2))
