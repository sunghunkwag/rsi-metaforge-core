p = "/tmp/claude-0/s/727497978870/scratchpad/craft/"; s = open(p + "prove78.py").read()
for a, b in [
    ("each = {n: np.array([(b.mean() - a.mean()) / (np.concatenate([np.r_[x, y] for x, y, *_ in r_[n]]).std() + 1e-12) for a, b, *_ in r_[n]]) for n in lived}",
     "each = {n: np.array([(b.mean() - a.mean()) / np.r_[a, b].std() if np.ptp(np.r_[a, b]) > 1e-12 else 0. for a, b, *_ in r_[n]]) for n in lived}"),
    ("The yardstick is that of the trial itself (fixed on 2027-01-01 at 08:40 UTC, before any of these numbers was read): what the visits bring beside today's way in spreads of a stretch,",
     "The yardstick is that of the trial itself (fixed on 2027-01-01 at 08:40 UTC, before any of these numbers was read; at 10:15, still before that, every visit was given its own spread, as in the trial): what the visits bring beside today's way in spreads of that visit's stretches,")]:
    assert s.count(a) == 1, (s.count(a), a[:80]); s = s.replace(a, b)
open(p + "prove88.py", "w").write(s)
