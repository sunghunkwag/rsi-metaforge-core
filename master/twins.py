"""Is a visit with one copy the same world as with four? argv: PROGRAM NAMES.."""
import os, sys, zlib
if __name__ == "__main__":
    open("/proc/self/oom_score_adj", "w").write("980"); sys.path.insert(0, sys.argv[1]); sys.dont_write_bytecode = True
    import numpy as np
    from studies.liquid_mind import bodies as B, forks, practice as P, worlds as W
    forks.Brood.here = forks.Brood()
    for name in sys.argv[2:]:
        for v in range(4):
            seed = zlib.crc32(name.encode()) % (1 << 20) + 6711 + 7919 * v; got = {}
            for C in (1, 2, 4):
                p = B.Twin(name, seed, 32, C); out, at = W.blank(C, 256), np.arange(C); p.step(None, out, at); d = np.random.default_rng(3); r = [p.readings()[0].copy()]; g, t = 0., []
                for i in range(40): p.step(np.repeat(np.rint(4 * np.clip(d.normal(size=(1, p.joints)), -1, 1)).astype(np.float32) / 4, C, 0), out, at); r.append(p.readings()[0].copy()); g += float(out["gain"][0]) - 1.27 * float(out["cost"][0]); t.append(float(out["dt"][0]))
                x = [s for _, s in p.sheets]; got[C] = (p.perm[0].copy(), int(p.delay[0]), np.concatenate([np.asarray(s.unit[0]) for s in x]), np.array(r), g, t); p.close()
            a = got[1]
            print(name, v, "| the same as with one copy:", " ; ".join(f"{C} copies: fingers {np.array_equal(a[0], b[0])}, delay {a[1] == b[1]}, units {np.allclose(a[2], b[2])}, first sight {np.allclose(a[3][0], b[3][0], atol=1e-4)}, time {a[5] == b[5]}, sights until {int(np.argmax(np.abs(a[3] - b[3]).max(1) > 1e-3)) if (np.abs(a[3] - b[3]).max() > 1e-3) else 'the end'}, brings {a[4]:.3f} {b[4]:.3f}" for C, b in got.items() if C > 1), flush=True)
