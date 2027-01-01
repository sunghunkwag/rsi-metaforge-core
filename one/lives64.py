"""How far the one hand has come in every body: what it brings by itself beside its teacher who is told everything, in the same worlds. argv: DIR [LESSONS: only visits lived after so many lessons]"""
import sys, json, collections, os
at, since = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0; by = collections.defaultdict(list); rows = []
for l in open(at + "/lives.txt"):
    r = json.loads(l)
    if "one" in r and r["lessons"] >= since: by[r["f"]].append(r)
late = lambda v: (v[3] * 128 + v[4] * 256) / 384; w = lambda rs, k, g: sum(g(r[k]) * r[k + "_"][1] for r in rs if k in r) / max(sum(r[k + "_"][1] for r in rs if k in r), 1)
for f, rs in by.items():
    one, home, blind = (w(rs, k, late) for k in ("one", "home", "blind")); off = [sum(r["off"][i] for r in rs) / len(rs) for i in (0, 2, 4)]; share = (one - blind) / (home - blind) if abs(home - blind) > 1e-9 else 0; rows.append((rs[0]["left"], os.path.basename(f)[:-4], len(rs), one, home, blind, share, off, sum(r["s"] for r in rs) / len(rs), w(rs, "one", lambda v: v[0]), w(rs, "one", lambda v: v[2])))
for r in sorted(rows, key=lambda r: (r[0], -r[6])): print(f"{r[1]:36s}{'left out' if r[0] else '        '} {r[2]:3d} rounds | one {r[3]:9.4g} | teacher {r[4]:9.4g} | blind {r[5]:9.4g} | share {r[6]:+.2f} | off " + " ".join(f"{x:.2f}" for x in r[7]) + f" | {r[8]:.0f} s")
t = [max(-1, min(1.5, r[6])) for r in rows if not r[0]]; t and print(f"middle share of those taught {sorted(t)[len(t) // 2]:+.2f}, mean {sum(t) / len(t):+.2f} in {len(t)}")
