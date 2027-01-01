"""How far off is the hand when a visit has been stuck in one place? argv: PROGRAM NET NAMES.. ; the same lessons told as they are, and told as if the visit had been stuck"""
import sys, pickle
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [sys.argv[1], S + "one"]; sys.dont_write_bytecode = True
import numpy as np, torch, hand75 as H, shaken75 as sh
h = H.h; torch.set_num_threads(1); k = pickle.load(open(sys.argv[2], "rb")); net = H.One(); net.load_state_dict({n: torch.from_numpy(v) for n, v in k["net"].items()}); print(k["lessons"], "lessons"); all_ = []
for f in sys.argv[3:]:
    L = sh.Shaken(f"{S}one/g67/looks/{f}.pkl"); st = [h.Lived(p, L.D, L.J, int(open(p + ".size").read().split()[2])) for p in [f"{S}one/k3/store/{f}.pkl", f"{S}one/p72/near/{f}.pkl"]]; out = []; heads = torch.nn.ModuleList([h.Head(L.D), h.Head(L.J)])
    # what is right of it: nothing more told is the same, and the place alone changes what goes with where things stood
    w = np.zeros(6, int); h.d = np.random.default_rng(1); L.places = None; a = L.some(w, [4] * 6); x = H.Places(st).some(6, h.d); none = H.stuck(a, x, h.d, 0.); b = H.stuck(a, x, h.d, 1.); far = max(float((none[n] - v).abs().max()) for n, v in a.items() if v is not None)
    ta, tb = H.tell(a, L.D, L.J), H.tell(b, L.D, L.J); n = b["one"][:, 0]
    for places in (None, H.Places(st)):
        L.places = places
        for s in st:
            e = []
            for i in range(6):
                h.d = np.random.default_rng(100 + i)
                with torch.no_grad(): e.append(float(h.lesson(net, heads, L, s, 24, 24)[0]))
            out.append(np.mean(e))
    all_.append(out); print(f"{f:28s} nothing told more: {far:.1e}, looks then {[round(float(q)) for q in n]} | as it is: lived {out[0]:.3f} near {out[1]:.3f} | stuck in half of the visits: lived {out[2]:.3f} near {out[3]:.3f}", flush=True)
print("mean", np.round(np.mean(all_, 0), 3))
