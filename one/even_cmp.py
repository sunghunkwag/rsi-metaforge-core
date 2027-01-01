"""The fast search beside the slow one: same left over? argv: PROGRAM NAMES(files)"""
import sys, time; S = "/tmp/claude-0/s/727497978870/scratchpad/"; sys.path[:0] = [sys.argv[1], S + "one"]; sys.dont_write_bytecode = True
import numpy as np, even76 as v, even78 as w
for f in sys.argv[2:]:
    D, J, (a, *h), n = v.home(f"{S}one/g67/looks/{f}.pkl")
    for m in (w,):
        t = time.time(); out, noise = m.changes(D, J, a, h, .25); print(f, D, J, m.__name__, f"{time.time() - t:.1f} s", len(out), [(round(c[0], 3), " ".join(f"{'+' if g > 0 else '-'}{q}" for q, g in zip(c[4], c[5]))) for c in out[:5]]); [print("    ", {k: round(x, 2) for k, x in c[1].items()}, " ".join(f"{'+' if g > 0 else '-'}{q}" for q, g in zip(c[2], c[3])), len(c[6])) for c in out[:4]]
