"""Keeps of what was lived beside the looks only the visits that were written whole. argv: PROGRAM NEAR NAMES(.pkl).."""
import os, sys
if __name__ == "__main__":
    program, at, *names = sys.argv[1:]; S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [program, S + "one"]; sys.dont_write_bytecode = True
    import numpy as np, hand67 as h
    for f in names:
        D, J, much = map(int, open(f"{at}/{f}.size").read().split()); s = h.Lived(f"{at}/{f}", D, J, much); n = s.full(); ok = (np.asarray(s.m[:n])[..., 0] > 0).all(1); a = [np.array(v[:n][ok]) for v in (s.x, s.m, s.q, s.w, s.r)]; print(f, n, "visits,", int(ok.sum()), "whole")
        [os.remove(f"{at}/{f}{x}") for x in (".x", ".m", ".q", ".w", ".l", ".n", ".size") if os.path.exists(f"{at}/{f}{x}")]
        if ok.any():
            t = h.Lived(f"{at}/{f}", D, J, len(a[0]))
            for v, w in zip((t.x, t.m, t.q, t.w, t.r), a): v[:] = w; v.flush()
            open(f"{at}/{f}.n", "w").write(str(len(a[0]))); open(f"{at}/{f}.size", "w").write(f"{D} {J} {len(a[0])}")
