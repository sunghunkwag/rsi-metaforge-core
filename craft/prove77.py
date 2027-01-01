"""Where the one hand may lead: in the mind's own practice visits every body was lived in both ways from the same dice, as today and with the one hand beside the tries. argv: NET.pkl OUT.pkl LIST(names, a line each: those that are not there do not lead) DIRS.. ; env SAY=1 (numbers by body ; else only how many lead)
It leads where it is to be expected to bring more than today's way: what its visits brought there (in spreads of a stretch), drawn towards the mean of all bodies by as much as visits differ among themselves beside bodies."""
import sys, os, glob, re, pickle, numpy as np
net, out, lists, *dirs = sys.argv[1:]; w, rows = np.array([1, -1.27]), {}
for d in dirs:
    for p in sorted(glob.glob(d + "/*.pkl")):
        got = pickle.load(open(p, "rb"))["got"]; name = re.sub(r"\.\d+$", "", os.path.basename(p)[:-4])
        for v in sorted({v for _, v in got}):
            if got.get(("quick", v)) is None or got.get(("seldom", v)) is None: continue
            a, b = ((np.asarray(got[k, v][0]) @ w).reshape(8, -1).mean(1) for k in ("quick", "seldom")); rows.setdefault(name, []).append((a, b, float(got["seldom", v][3][0]) / float(got["quick", v][3][0])))
names = [l.strip() for p in lists.split(",") for l in open(p) if l.strip()]; mean, err, much = {}, {}, {}; r_ = {n: rows.get(n.replace("/", "_"), []) for n in names}; lived = [n for n in names if len(r_[n]) >= int(os.environ.get("LEAST", 3))]
each = {n: np.array([(b.mean() - a.mean()) / (np.concatenate([np.r_[x, y] for x, y, _ in r_[n]]).std() + 1e-12) for a, b, _ in r_[n]]) for n in lived}; within = np.mean([g.var(ddof=1) for g in each.values()])      # one spread of visits for all: that of a few is too rough
m = np.array([each[n].mean() for n in lived]); e2 = np.array([within / len(each[n]) for n in lived]); top = float(np.sum(m / e2) / np.sum(1 / e2)); between = max(0., float(m.var(ddof=1) - e2.mean())); expect = (m / e2 + top / (between + 1e-9)) / (1 / e2 + 1 / (between + 1e-9)); practised = {n: (0., 0.) for n in names}
for n, x, y, e in zip(lived, m, expect, e2):
    practised[n] = (1., 0.) if y > 0 else (0., 0.); much = np.exp(np.mean([np.log(q) for *_, q in r_[n]]))
    if os.environ.get("SAY"): print(f"{n:36s} {len(r_[n])} visits | {x:+.2f} ({e ** .5:.2f}), to be expected {y:+.2f}, at {much:.2f} of the real moments | {'leads' if y > 0 else '-'}")
k = pickle.load(open(net, "rb")); k["practised"] = practised; pickle.dump(k, open(out, "wb")); print(f"{k['lessons']} lessons; {sum(a > 2 * e for a, e in practised.values())} of {len(practised)} bodies are led; {len(lived)} have been lived both ways ({sum(map(len, each.values()))} visits; mean {top:+.3f}, spread of visits {within ** .5:.2f}, of bodies {between ** .5:.2f}; to be expected where it leads {np.mean(expect[expect > 0]) if (expect > 0).any() else 0:+.3f}) -> {out}")
