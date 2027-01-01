"""The yardstick of the trial of the one practised hand (both56.py). Fixed on 2027-01-01 at 02:25 UTC, sharpened at 04:05 and made whole at 04:57 UTC; at 10:30 UTC it was added that a visit in which nothing came in either way counts as no difference, and is not left out: all this before any of its lists had been lived. argv: FILES.. [-v]
Whole visits: what a body brings on average in a stretch when, after every look, three of its four copies go eight moments ahead with the practised hand and all go on from the best, beside the tempo of today, in spreads between the stretches of that world, both ways
together. Every world is a witness; one that is in several files counts once, with the mean of them.
It is asked at equal price: the real moments of a visit are counted, lived ones, tried ones and those that copies went ahead; what as many more of them would have brought to the way of today is taken off: .45 spreads for twice as many. The hand stays if what is left is
ahead by more than twice the error in the first list, and by more than twice the error again in the second; and, because tries that become rarer make a visit cheaper by themselves, only if in both lists together what the visits bring, without
any price, is not behind by more than one error. Every world is lived eight times in its list, with other wires and dice; the mean of them is its one witness. Worth is gain - 1.27 cost where a world has costs.
A world in which the practice of the hand has brought nothing is not led by it: both ways are one and the same there, it is not lived, and it is a witness for nothing at all (0). Worlds that can never be led (teams) do not count. What the real moments are worth is taken off world by world."""
import sys, pickle, collections, numpy as np
sys.dont_write_bytecode = True; sys.path.insert(0, "/tmp/claude-0/s/727497978870/scratchpad/ways/next57")
say = lambda x: (lambda v: f"{v.mean():+.3f} ({v.std(ddof=1) / len(v) ** .5:.3f}, {len(v)})" if len(v) > 1 else "-")(np.array([y for y in x if np.isfinite(y)]))    # noqa: E731
won = lambda x: f"{(np.asarray(x) > 1e-9).sum()}:{(np.asarray(x) < -1e-9).sum()}"                # noqa: E731
TEAMS = {k["name"] for k in pickle.load(open("/tmp/claude-0/s/727497978870/scratchpad/spine/run/census.pkl", "rb")) if k.get("players", 1) > 1}
new = lambda: collections.defaultdict(list)                                                      # noqa: E731
def moments(v, m): return sum(len(r) + 16 * sum(n for _, n in a) for r, a in zip(v["raw"][:m], v["asked"][:m]))    # one line, for the copies are one
files = [f for f in sys.argv[1:] if not f.startswith("-")]; whole, one, two, led, brings = new(), new(), new(), new(), {0: new(), 1: new()}; real, grow = {0: new(), 1: new()}, {0: new(), 1: new()}; out, nothing, empty = [], set(), []
for f in files:
    D = pickle.load(open(f, "rb")); print(f"{f.split('/')[-1]}: a hand of {D['lessons']} lessons; not led, for its practice has brought nothing there: {' '.join(sorted({k[1] for k in D.get('nothing', [])}))}"); nothing |= {tuple(k) for k in D.get("nothing", []) if k[1] not in TEAMS}
    for i, key in enumerate(D["names"]):
        a, b = D["met"].get(2 * i), D["met"].get(2 * i + 1); key = tuple(key)
        if a is None or b is None or not a["looks"] or not b["looks"]: out.append(key[1]); continue
        m = min(len(a["raw"]), len(b["raw"]))
        if m < 3 or not all(a["one"][:m]) or not all(b["one"][:m]) or not all(x[0] for x in b["guide"][:m]): out.append(key[1]); continue
        ra, rb = (np.stack([x.sum(0) for x in v["raw"][:m]])[:, 0] for v in (a, b)); w = np.concatenate([ra, rb]).std()
        for way, v in ((0, a), (1, b)): real[way][key].append(moments(v, m))
        led[key].append(np.mean([x[1] for x in b["guide"][:m]]))
        for way, r in ((0, ra), (1, rb)): brings[way][key].append(r.mean())
        if w > 1e-9:
            whole[key].append((rb.mean() - ra.mean()) / w); one[key].append((rb[:m // 2].mean() - ra[:m // 2].mean()) / w); two[key].append((rb[m // 2:].mean() - ra[m // 2:].mean()) / w)
            for way, r in ((0, ra), (1, rb)): grow[way][key].append((r[m // 2:].mean() - r[:m // 2].mean()) / w)
        else: [d[key].append(0.) for d in (whole, one, two, *grow.values())]; empty.append(key[1])
mean = lambda d: np.array([np.mean(v) for v in d.values()])                                      # noqa: E731
b = mean(whole); ratio = np.exp(np.mean(np.log(mean(real[1]) / mean(real[0]))))
print(f"WHOLE VISITS beside the life of today: {say(b)} | {won(b)} | middle {np.median(b):+.3f} | first half {say(mean(one))}, second half {say(mean(two))} | nothing came in {len(empty)} visits, and {len(out)} do not count: {' '.join(out)}")
print(f"the practised hand led {np.mean(mean(led)):.2f} of the time | real moments a visit: today {mean(real[0]).mean():.0f}, new {mean(real[1]).mean():.0f}, {ratio:.2f} of it | second half of the visit beside the first: today {say(mean(grow[0]))} new {say(mean(grow[1]))}")
b = np.r_[b, np.zeros(len(nothing))]; charge = np.r_[[.45 * np.log2(np.mean(real[1][k]) / np.mean(real[0][k])) for k in whole], np.zeros(len(nothing))]; rest = b - charge; left = rest.mean(); z = left / (rest.std(ddof=1) / len(rest) ** .5); even = b.mean() > -b.std(ddof=1) / len(b) ** .5
print(f"with the {len(nothing)} worlds in which both ways are the same: {say(b)} without a price\nby the yardstick: {say(rest)} is left after {charge.mean():+.3f} for the real moments, {z:.1f} errors ->", "PASSED" if z > 2 else "not passed", "| without any price it is", "not behind" if even else "BEHIND by more than one error"); fam = new(); [fam[x[0]].append(np.mean(v)) for x, v in whole.items()]; print("   by family:", " | ".join(f"{f} {say(v) if len(v) > 1 else f'{v[0]:+.2f} (1)'}" for f, v in sorted(fam.items())))
if "-v" in sys.argv:
    for x, y in sorted(whole.items(), key=lambda v: -np.mean(v[1])): print(f"      {x[1][:44]:44s} whole {np.mean(y):+.2f}  first half {np.mean(one[x]):+.2f} second {np.mean(two[x]):+.2f}  led {np.mean(led[x]) if x in led else 0:.2f}  brings a moment {np.mean(brings[0][x]) / 64:.3g} -> {np.mean(brings[1][x]) / 64:.3g}")
