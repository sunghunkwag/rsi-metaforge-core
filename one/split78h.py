"""In visits that the one hand has led: is it what it has heard, or where it has come to, that puts it wrong? argv: PROGRAM NET DIR NAMES.."""
import sys, pickle
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [sys.argv[1], S + "one"]; sys.dont_write_bytecode = True
import numpy as np, torch, hand76 as H, shaken76 as sh
h = H.h; torch.set_num_threads(1); k = pickle.load(open(sys.argv[2], "rb")); net = H.One(); net.load_state_dict({n: torch.from_numpy(v) for n, v in k["net"].items()}); d = np.random.default_rng(3); print(k["lessons"], "lessons"); f_ = lambda a: torch.from_numpy(np.array(a))
def off(s, st, rows, when):
    """sums (B,..), moments when (B, M) of the rows"""
    with torch.no_grad():
        *t, units = H.h.tell(s, st.D, st.J); codes = net.codes(*t); x = f_(st.x[rows[:, None], when]); m = f_(st.m[rows[:, None], when]); did = f_(st.q[rows[:, None], when]).float() / 50; still = f_(np.sqrt((np.asarray(st.x[rows, :8, :st.D], np.float64) ** 2).mean(1)).astype(np.float32))[:, None]
        g = h.shown(units, x[..., :st.D], x[..., st.D:], m[..., 0], m[..., 1], m[..., 2:4], m[..., 4], f_(when).float(), still, m[..., 5:7]); does, _ = net(codes, *g[:3], did, g[3]); return ((does - f_(st.r[rows[:, None], when]).float() / 125) ** 2).mean((1, 2)).numpy()
for f in sys.argv[4:]:
    L = sh.Shaken(f"{S}one/g67/looks/{f}.pkl"); led = H.led_by(f"{sys.argv[3]}/near/{f}.pkl", int(__import__("os").environ.get("FIRST", 300000))); ids = led.ids(); full = led.full(); D, J, much = map(int, open(f"{S}one/p72/near/{f}.pkl.size").read().split()); far = h.Lived(f"{S}one/p72/near/{f}.pkl", D, J, much); HE = sh.Shaken(f"{S}one/held/looks/{f}.pkl"); out = {}; others = np.arange(len(HE.delay))
    for age in (0, 16, 32, 64, 128, 256, 448):
        rows = np.arange(full); own_i, own_w, oth_i, n_ = [], [], [], []
        for b, r in enumerate(rows):
            mine = L.order[int(ids[r])]; n = max(1, int((L.age[mine] <= age + 31).sum())) if age else 1; own_i.append(mine[:n]); own_w.append(np.full(n, b)); same = others[HE.delay[others] == led.w[r]]; same = same if len(same) else others; oth_i.append(same[d.integers(0, len(same), n)]); n_.append(n)
        w = torch.from_numpy(np.concatenate(own_w)); one = torch.ones(len(w)); a = L.sums(torch.from_numpy(np.concatenate(own_i)), w, one, len(rows)); b = HE.sums(torch.from_numpy(np.concatenate(oth_i)), w, one, len(rows)); when = np.sort(d.integers(age, min(age + 64, 512), (len(rows), 32)), 1); i2 = d.integers(0, far.full(), len(rows)); w2 = d.integers(0, 512, (len(rows), 32))
        # other states need the same delay as the sums
        good = np.array([(lambda c: c[int(d.integers(len(c)))] if len(c) else i2[q])(np.flatnonzero(far.w[:far.full()] == led.w[r])) for q, r in enumerate(rows)]); out[age] = [np.mean(n_), off(a, led, rows, when).mean(), off(b, led, rows, when).mean(), off(a, far, good, w2).mean(), off(b, far, good, w2).mean()]
    t = np.array(list(out.values())); print(f"{f}: {full // 4} visits\n   from moment            {list(out)}\n   looks heard            {np.round(t[:, 0], 1)}\n   its looks, its places  {np.round(t[:, 1], 3)}\n   other looks, its places{np.round(t[:, 2], 3)}\n   its looks, other places{np.round(t[:, 3], 3)}\n   other looks and places {np.round(t[:, 4], 3)}", flush=True)
