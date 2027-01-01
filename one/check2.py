import os, sys, pickle, time
os.nice(9); open("/proc/self/oom_score_adj", "w").write("960"); sys.path.insert(0, sys.argv[1]); os.environ.update(LRU_CACHE_CAPACITY="1", ONEDNN_PRIMITIVE_CACHE_CAPACITY="1")
import numpy as np, torch   # noqa: E402
torch.set_num_threads(1); torch.set_grad_enabled(False)
from studies.liquid_mind import aside as A, learn as L, wires as W   # noqa: E402
from studies.liquid_mind.mind import Mind   # noqa: E402
slow = A.slow_of(sys.argv[2], True); mind = Mind(); A.put_on(mind, slow["slow"] if "slow" in slow else slow); mind.eval()
kept = pickle.load(open(sys.argv[3], "rb")); mem = kept["memory"]; mem = mem.visits if hasattr(mem, "visits") else mem["visits"]; rs = [r for v, ks in sorted(mem.items()) for k, r in sorted(ks.items())]; dice = np.random.default_rng(1); rs = [rs[i] for i in dice.permutation(len(rs))[:16]]
learner = L.Learner(mind, 0); b = learner._put(rs, [], 0); x = learner.sights(b)[0]; L.SOME, L.SEEN = 1, tuple(range(65)); L.anew = lambda r, at, d: W.laid_out(r, at); who, new = learner.other(rs); e = (new - x[:, who]).abs().amax((0, 2))
for i, d in zip(who.tolist(), e.tolist()): print(rs[i]["name"][:26], round(d, 5), "empty pieces told at first:", int((~W.unpack(rs[i]["key_b"]).any(1)).sum()), "of", len(rs[i]["key_i"]), "changes", len(rs[i]["pi"]), "twice in a moment", int(len(rs[i]["pi"]) - len(set(zip(rs[i]["pt"].tolist(), rs[i]["pi"].tolist())))))
