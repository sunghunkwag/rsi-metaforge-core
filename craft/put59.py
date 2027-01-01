"""next59 = next58 whose practised hand hears too where it pays to move what (hand74). Run on a fresh copy of next58: rm -rf next59; cp -a next58 next59; python put59.py"""
P = "/tmp/claude-0/s/727497978870/scratchpad/ways/next59/studies/liquid_mind/craft.py"; t = open(P).read()
def put(a, b, n=1):
    global t
    assert t.count(a) == n, (t.count(a), a[:90]); t = t.replace(a, b)
put("""with every other reading and with what came, and of every
reading with every joint times where every reading stood (what a pedal does goes with where the car looks), are its only memory""", """with every other reading and with what came, and of these
times where every reading stood (what a pedal does goes with where the car looks, and which way things want to go with where the goal lies), are its only memory""")
put("""    if readings ** 2 * hands.shape[1] <= TURNS:
        s["T"]""", """    for k in WAYS:
        s["P" + k], s["Q" + k] = np.outer(s[k], s["x1"]), s[k] ** 2
    if readings ** 2 * hands.shape[1] <= TURNS:
        s["T"]""")
put("""LAGS, SPAN, CALM = 3, 8, 6. """, """WAYS = "gx", "yx", "hg", "hy"                      # how what came goes with every reading and every joint, moment by moment and by the end: kept beside where every reading stood too
LAGS, SPAN, CALM = 3, 8, 6. """)
put("""and how what every joint does to every reading goes with where every reading stands; and the units of this visit.\"\"\"""", """how what every joint does to every reading goes with where every reading stands, and where it pays to move which reading
    and which joint; and the units of this visit.\"\"\"""")
put("""    return (*(x.astype(F) for x in (odd, even, tie, rel, np.stack([2 * s["hg"] / n, 2 * s["hy"] / n], -1), whole)), turn), units
""", """    wide = np.maximum(spread, 1e-3 * size)
    gk, yk, hk, hy = (2 * np.clip((s["P" + i] / n - (s[i] / n)[:, None] * x1) / (np.sqrt(s["Q" + i] / n) + 1e-3)[:, None] / wide, -1, 1) * n / (n + 3) for i in WAYS)
    gk, yk = gk * live[:, None], yk * live[:, None]                                             # what never moves cannot pay
    pays = np.stack([gk, yk, gk.T, yk.T]), np.stack([hk.T, hy.T])
    return (*(x.astype(F) for x in (odd, even, tie, rel, np.stack([2 * s["hg"] / n, 2 * s["hy"] / n], -1), whole, *pays)), turn), units
""")
put("""    def reads(self, odd, even, tie, rel, oddj, whole, turn) -> tuple:""", """    def reads(self, odd, even, tie, rel, oddj, whole, pays, press, turn) -> tuple:""")
put("""        if turn is not None:
            some, bent""", """        sure, at = np.abs(press), np.arange(readings)
        e = e + line("pe", np.concatenate([np.abs(pays).mean(2), pays[:2, at, at], sure.mean(2)]).T)
        g = g + line("qe", sure.mean(1).T)
        if turn is not None:
            some, bent""")
put("""            there = by_joint = 0.
""", """            there = line(f"po.{l}", np.concatenate([by(pays, hears("pr", o), f"lr.{l}") * readings ** -.5, by(press, hears("pt", q), f"lt.{l}") * joints ** -.5], 1))
            by_joint = line(f"pj.{l}", by(press.transpose(0, 2, 1), hears("pb", o), f"lb.{l}") * readings ** -.5)
""")
put("""                there = line(f"tt.{l}",""", """                there = there + line(f"tt.{l}",""")
put("""                by_joint = line(f"ttj.{l}",""", """                by_joint = by_joint + line(f"ttj.{l}",""")
open(P, "w").write(t)
