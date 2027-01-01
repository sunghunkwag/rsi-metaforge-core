"""How much of what the eye's one sum over the pieces does within a stretch could be told in the same words whatever the wires are, by lines alone? The same stretches, once as they were seen and once through other wires; the directions of the
sum along which both say the same, found on half of the worlds and asked on the other half. And what the levels say now. argv: PROGRAM SLOW PART OUT [--mean]"""
import os, sys, pickle, time
os.nice(15); open("/proc/self/oom_score_adj", "w").write("960")
for c in ("LRU_CACHE_CAPACITY", "ONEDNN_PRIMITIVE_CACHE_CAPACITY"): os.environ.setdefault(c, "1")
S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path.insert(0, S + "tongue"); sys.path.insert(0, sys.argv[1])
import numpy as np, torch, zlib   # noqa: E402
torch.set_num_threads(1); torch.set_grad_enabled(False)
import wires as W   # noqa: E402
from studies.liquid_mind import aside as A   # noqa: E402
from studies.liquid_mind.memory import pack, T   # noqa: E402
from studies.liquid_mind.mind import Mind, LEVELS, N, MINE, SIGHT   # noqa: E402
slow = A.slow_of(sys.argv[2], "--mean" in sys.argv); mind = Mind(); A.put_on(mind, slow["slow"] if "slow" in slow else slow); mind.eval()
part = pickle.load(open(sys.argv[3], "rb")); began = time.time(); dice = np.random.default_rng(7); out = []
def seen(x, where):
    """x: (T + 1, places, 192) -> the sum over the pieces at every moment, and what moved: (T, SIGHT) each"""
    key = np.flatnonzero(x[0].any(1)); ch = (x[1:] != x[:-1]).any(2); t, i = np.nonzero(ch); n = len(x[0]) ** -.5
    f = lambda p, w: mind.give(mind.look(torch.from_numpy(p), torch.from_numpy(w))) if len(p) else torch.zeros(0, SIGHT)    # noqa: E731
    base = f(x[0, key], where[key]).sum(0); new, old = f(x[t + 1, i], where[i]), f(x[t, i], where[i]); d = torch.zeros(T, SIGHT).index_add(0, torch.from_numpy(t), new - old)
    stir = torch.zeros(T, SIGHT).index_add(0, torch.from_numpy(t), mind.give(mind.notice(torch.from_numpy(x[t + 1, i]), torch.from_numpy(x[t, i]), torch.from_numpy(where[i])))) if len(t) else torch.zeros(T, SIGHT)
    return (base + d.cumsum(0)) * n, stir * n
keys = [k for k in sorted(part["stretches"]) if part["stretches"][k].get("fork") is None or part["stretches"][k]["fork"][0] == k[0]]; dice.shuffle(keys); many = int(os.environ.get("MANY", 150)); per = {}
for v, k in keys:
    r = part["stretches"][v, k]; name = part["packs"][part["pack"][v]]["name"]
    if per.get(name, 0) >= 12 or len(out) >= many: continue
    x = W.laid_out(r); kinds = W.sheets(r); y = W.rewired(x, kinds, r["where"], dice); per[name] = per.get(name, 0) + 1
    a, b = seen(x, r["where"]), seen(y, r["where"]); la, lb = (mind.latents(*q) for q in (a, b)); out.append((name, "+".join(sorted({c for c, _ in kinds})), r["sure"], a[0].numpy(), b[0].numpy(), la.numpy(), lb.numpy()))
print(len(out), "stretches", len(per), "worlds", round(time.time() - began), "s"); pickle.dump(out, open(sys.argv[4], "wb"))
