"""Does the practised hand feel the same in the pack (visit84, teacher) as in the earlier loop (mix69)? The same visit, moment by moment. argv: PROGRAM NAME"""
import os, sys, pickle, zlib
S = "/tmp/claude-0/s/727497978870/scratchpad/"
if __name__ == "__main__":
    open("/proc/self/oom_score_adj", "w").write("970"); program, name = sys.argv[1:3]; sys.path.insert(0, program); sys.dont_write_bytecode = True
    import numpy as np
    from studies.liquid_mind import craft as K, forks, practice as P, worlds as W, bodies as B
    forks.Brood.here = forks.Brood(); C = 4; seed = zlib.crc32(name.encode()) % (1 << 20) + 6711; k = pickle.load(open(S + f"master/judged/{name.replace('/', '_')}.pkl", "rb")); craft = K.Craft(pickle.load(open(S + "craft/net_f.pkl", "rb"))["net"])
    for make in ("pack", "twin"):
        p = W.Pack(name, C, C, seed, 256) if make == "pack" else B.Twin(name, seed, 32, C)
        def wires(): x = [s for _, s in p.sheets]; return np.concatenate([np.asarray(s.order[0]) + q for s, q in zip(x, np.cumsum([0] + [s.order.shape[1] for s in x[:-1]]))]), np.concatenate([np.asarray(s.unit[0]) for s in x]).astype(float), p.perm[0].copy(), p.turned[0].copy(), int(p.delay[0])
        a = wires(); can = p.lead(craft, (1., -1.27)) if hasattr(p, "lead") else None; x0 = p.guide.x[0].copy() if can else None; out, at = W.blank(C, 256), np.arange(C); p.step(None, out, at); b = wires()
        print(make, "| lead", can, "| wires before = after the first step:", [bool(np.array_equal(x, y)) for x, y in zip(a, b)], "| order", a[0][:12], "unit", np.round(a[1][:6], 3), "perm", a[2], "turned", a[3], "delay", a[4], "| joints", p.joints, "pace", p.pace)
        r = p.readings() if hasattr(p, "readings") else p.reads(p.sight); print("   readings", np.round(r[0][:10], 3), "| guide x", None if x0 is None else np.round(x0[:10], 3)); home = np.zeros(len(a[0])); home[a[0]] = r[0] / a[1]; print("   home", np.round(home[:12], 3)); print("   known mean", np.round(k["know"]["mean"][:12], 3))
        rng = np.random.default_rng(0)
        for t in range(3): m = np.repeat(np.rint(4 * rng.uniform(-1, 1, p.joints))[None] / 4, C, 0).astype(np.float32); p.step(m, out, at)
        r = p.readings() if hasattr(p, "readings") else p.reads(p.sight); home[a[0]] = r[0] / a[1]; print("   after 3 moves, home", np.round(home[:12], 3), "ticks", out["dt"][0], "gain", out["gain"][0]); p.close()
