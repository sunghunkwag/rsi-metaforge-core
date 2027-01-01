"""How far the one hand has come in every body: what it brings by itself beside its teacher who is told everything, in the same worlds (after the first 128 moments). argv: DIR [LESSONS: only visits lived after so many lessons]"""
import sys, json, collections, os
at, since = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0; by = collections.defaultdict(list)
for l in open(at + "/lives.txt"):
    r = json.loads(l)
    if "one" in r and r["lessons"] >= since: by[r["f"]].append(r)
late = lambda v: (v[3] * 128 + v[4] * 256) / 384; share = []
for f, rs in sorted(by.items()):
    one, home = (sum(late(r[k]) for r in rs if k in r) / max(sum(k in r for r in rs), 1) for k in ("one", "home")); blind = [late(r["blind"]) for r in rs if "blind" in r]; off = sum(r["off"][-1] for r in rs) / len(rs); early = sum(r["off"][0] for r in rs) / len(rs)
    first = sum(r["one"][0] for r in rs) / len(rs); print(f"{os.path.basename(f)[:-4]:38s} {'left out' if rs[0]['left'] else '        '} {len(rs):3d} rounds | one hand {one:9.4g} | teacher {home:9.4g}" + (f" | blind {sum(blind) / len(blind):9.4g}" if blind else "") + f" | off {early:.3f} -> {off:.3f} | first 32 {first:.3g} | {sum(r['s'] for r in rs) / len(rs):.0f} s a round")
