"""Both ways of a visit from the same dice: do moments last equally long, and whose hands are lived in every look? argv: PROGRAM NET NAME SEED MOMENTS"""
import sys, pickle, numpy as np
sys.path.insert(0, sys.argv[1])
if __name__ == "__main__":
    from studies.liquid_mind import craft as K, forks, worlds as W
    forks.Brood.here = forks.Brood()
    net, name, seed, T = pickle.load(open(sys.argv[2], "rb"))["net"], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]); kept = {}
    for way in ("quick", "guided"):
        p = W.Pack(name, 4, 4, seed, 256); out, at = W.blank(4, 256), np.arange(4); d = np.random.default_rng(5); went, dones, dts, sights = [], [], [], []
        if way == "guided": p.lead(K.Craft(net), (1., -1.27))
        gather = p.engine.gather
        def g(k): went.append(int(k)); return gather(k)
        try: p.engine.gather = g
        except AttributeError: pass
        p.step(None, out, at); hold = np.zeros(p.joints)
        for t in range(T):
            if t >= 15 and (t - 15) % 8 == 0:
                hands = ((d.integers(0, 9, (8, 4, p.joints)) - 4) / 4).astype(np.float32); hands[:, 2:] = hands[:, :1]; gain, cost, over, done, ticks, *_ = p.futures(hands, 16, False, 2); dones.append((went[-1] if went else "-", done.sum(0).tolist())); hold = hands[int(d.integers(8)), 0]
            p.step(np.repeat(hold[None], 4, 0).astype(np.float32), out, at); dts.append(int(out["dt"][0]))
        kept[way] = dts; print(name, way, "| in every look (last way gone | lived to the end, by copy):", " ".join(f"{a}{b}" for a, b in dones)[:600]); p.close()
    print("moments last equally long:", kept["quick"] == kept["guided"], "| ticks", sum(kept["quick"]), sum(kept["guided"]))
