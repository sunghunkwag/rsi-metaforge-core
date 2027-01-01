"""What the one hand brings in the pools beside its teacher and beside hands by chance, by body, out of DIR/lives.txt. argv: DIR [FROM_LESSON]"""
import json, sys, collections, os, numpy as np
at, since = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0; got = collections.defaultdict(list)
for l in open(at + "/lives.txt"):
    r = json.loads(l)
    if "broke" not in r and r["lessons"] >= since and "one" in r: got[os.path.basename(r["f"])[:-4]].append(r)
share = []
for f, rs in sorted(got.items()):
    w = np.array([32, 32, 64, 128, 256]) / 512; m = lambda k: np.mean([np.array(r[k]) @ w for r in rs if k in r]) if any(k in r for r in rs) else np.nan; late = lambda k: np.mean([r[k][-1] for r in rs if k in r]); off = np.mean([r["off"] for r in rs], 0); s = (m("one") - m("blind")) / (m("home") - m("blind")) if m("home") > m("blind") else np.nan; share.append(s)
    print(f"{f:36s} {len(rs):3d} times {'left' if rs[0]['left'] else '    '} one {m('one'):9.4g} home {m('home'):9.4g} blind {m('blind'):9.4g} | share {s:+.2f} | last half one {late('one'):9.4g} home {late('home'):9.4g} | off {' '.join(f'{x:.3f}' for x in off)}")
s = np.array(share); s = s[np.isfinite(s)]; print("middle share", np.median(s).round(2), "mean of clipped", np.clip(s, -1, 1.5).mean().round(2), "in", len(s))
