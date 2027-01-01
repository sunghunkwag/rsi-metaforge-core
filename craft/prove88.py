"""Where the one hand may lead: in the mind's own practice visits every body was lived in both ways from the same dice, as today and with the one hand beside the tries. argv: NET.pkl OUT.pkl LIST(names, a line each: those that are not there do not lead) DIRS.. ; env SAY=1 (numbers by body ; else only how many lead)
The yardstick is that of the trial itself (fixed on 2027-01-01 at 08:40 UTC, before any of these numbers was read; at 10:15, still before that, every visit was given its own spread, as in the trial): what the visits bring beside today's way in spreads of that visit's stretches, and .45 spreads more for every halving of the real moments. What a body's visits say is drawn towards the mean of all bodies, by as much
as visits differ among themselves beside bodies; the hand leads where more than nothing is left to be expected. What comes without any price is told as well: if over the bodies it leads that is behind by more than one error, the hand does not go to a trial."""
import sys, os, glob, re, pickle, numpy as np
net, out, lists, *dirs = sys.argv[1:]; w, rows = np.array([1, -1.27]), {}
for d in dirs:
    for p in sorted(glob.glob(d + "/*.pkl")):
        got = pickle.load(open(p, "rb"))["got"]; name = re.sub(r"\.\d+$", "", os.path.basename(p)[:-4])
        for v in sorted({v for _, v in got}):
            if got.get(("quick", v)) is None or got.get(("seldom", v)) is None: continue
            a, b = ((np.asarray(got[k, v][0]) @ w).reshape(8, -1).mean(1) for k in ("quick", "seldom")); rows.setdefault(name, []).append((a, b, float(got["quick", v][3][0]), float(got["seldom", v][3][0])))
names = [l.strip() for p in lists.split(",") for l in open(p) if l.strip()]; r_ = {n: rows.get(n.replace("/", "_"), []) for n in names}; lived = [n for n in dict.fromkeys(names) if len(r_[n]) >= int(os.environ.get("LEAST", 3))]
each = {n: np.array([(b.mean() - a.mean()) / np.r_[a, b].std() if np.ptp(np.r_[a, b]) > 1e-12 else 0. for a, b, *_ in r_[n]]) for n in lived}; within = np.mean([g.var(ddof=1) for g in each.values()])      # one spread of visits for all: that of a few is too rough
price = np.array([.45 * np.log2(sum(x[3] for x in r_[n]) / sum(x[2] for x in r_[n])) for n in lived]); m = np.array([each[n].mean() for n in lived]); left = m - price; e2 = np.array([within / len(each[n]) for n in lived])
top = float(np.sum(left / e2) / np.sum(1 / e2)); between = max(0., float(left.var(ddof=1) - e2.mean())); expect = (left / e2 + top / (between + 1e-9)) / (1 / e2 + 1 / (between + 1e-9)); leads = expect > 0; practised = {n: (0., 0.) for n in names}; practised.update({n: (1., 0.) for n, y in zip(lived, leads) if y})
if os.environ.get("SAY"): [print(f"{n:36s} {len(r_[n])} visits | {x:+.2f} ({e ** .5:.2f}) for {2 ** (q / .45):.2f} of the real moments, left {l:+.2f}, to be expected {y:+.2f} | {'leads' if y > 0 else '-'}") for n, x, q, l, y, e in zip(lived, m, price, left, expect, e2)]
say = lambda x, e: f"{x.mean():+.3f} (by the spread of visits {np.sqrt(e.sum()) / len(x):.3f}" + (f", by that of bodies {x.std(ddof=1) / len(x) ** .5:.3f})" if len(x) > 1 else ")") if len(x) else "-"     # noqa: E731
k = pickle.load(open(net, "rb")); k["practised"] = practised; pickle.dump(k, open(out, "wb")); print(f"{k['lessons']} lessons; {leads.sum()} of {len(practised)} bodies are led; {len(lived)} have been lived both ways ({sum(map(len, each.values()))} visits; spread of visits {within ** .5:.2f}, of bodies {between ** .5:.2f})")
print(f"all: what comes {say(m, e2)}, {np.exp(np.mean(price) / .45 * np.log(2)):.2f} of the real moments, left {say(left, e2)}\nled: what comes {say(m[leads], e2[leads])}, left {say(left[leads], e2[leads])} -> {out}")
