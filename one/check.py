"""With no wires changed the sights once more are those that were seen; and the lesson runs. argv: PROGRAM SLOW PART"""
import os, sys, pickle, time
os.nice(9); open("/proc/self/oom_score_adj", "w").write("960"); sys.path.insert(0, sys.argv[1]); os.environ.update(LRU_CACHE_CAPACITY="1", ONEDNN_PRIMITIVE_CACHE_CAPACITY="1")
import numpy as np, torch   # noqa: E402
torch.set_num_threads(1)
from studies.liquid_mind import aside as A, learn as L, wires as W   # noqa: E402
from studies.liquid_mind.mind import Mind, LEVELS   # noqa: E402
slow = A.slow_of(sys.argv[2], True); mind = Mind(); A.put_on(mind, slow["slow"] if "slow" in slow else slow); mind.eval()
kept = pickle.load(open(sys.argv[3], "rb")); mem = kept["memory"]; mem = mem.visits if hasattr(mem, "visits") else mem["visits"]; rs = [r for v, ks in sorted(mem.items()) for k, r in sorted(ks.items())]; dice = np.random.default_rng(1); rs = [rs[i] for i in dice.permutation(len(rs))[:16]]
print([r["name"][:22] for r in rs]); learner = L.Learner(mind, 0); real = L.anew
with torch.no_grad():
    b = learner._put(rs, [], 0); x, dx, x_far, stir = learner.sights(b); L.SOME = 2
    L.anew = lambda r, at, d: W.laid_out(r, at); who, new = learner.other(rs); old = x[list(L.SEEN)][:, who]
    print("as it was seen:", float((new - old).abs().max()), "of", float(old.abs().max())); L.anew = real
    t = time.time(); b["anew"] = learner.other(rs); print("seen through other wires in", round(time.time() - t, 2), "s for", len(b["anew"][0]))
    own = learner.latents(b, x, x_far, stir)[0]; print("lesson and shares", [np.round(np.asarray(v, dtype=float), 3).tolist() if not torch.is_tensor(v) else round(float(v), 3) for v in learner.tongue(b, {"own": own})])
    L.anew = lambda r, at, d: W.laid_out(r, at); b["anew"] = learner.other(rs); own = learner.latents(b, x, x_far, stir)[0]; print("and with no wires changed", [np.round(np.asarray(v, dtype=float), 3).tolist() if not torch.is_tensor(v) else round(float(v), 3) for v in learner.tongue(b, {"own": own})])
