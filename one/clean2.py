"""Rows that were never written (the time of a moment is nothing) in what was lived. argv: PROGRAM DIR"""
import os, sys, glob
if __name__ == "__main__":
    program, at = sys.argv[1:3]; S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [program, S + "one"]; sys.dont_write_bytecode = True
    import numpy as np, hand67 as h
    for q in (at + "/store", S + "one/g67/near", S + "one/p68/near"):
        for p in sorted(glob.glob(q + "/*.size")):
            s = h.Lived(p[:-5], *map(int, open(p).read().split())); n = s.full()
            if not n: print(q[-12:], os.path.basename(p), "nothing in it"); continue
            m = np.asarray(s.m[:n]); bad = np.flatnonzero((m[..., 0] <= 0).any(1)); odd = ~np.isfinite(m).all() or ~np.isfinite(np.asarray(s.x[:n])).all()
            if len(bad) or odd: print(q[-12:], os.path.basename(p), n, "visits; without time:", bad[:12], (m[bad][..., 0] <= 0).sum(1)[:12], "no number" if odd else "")
