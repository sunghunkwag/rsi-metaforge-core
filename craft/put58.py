"""next58 = next57 whose practised hand hears too what a joint does where (hand73). Run on a fresh copy of next57: rm -rf next58; cp -a next57 next58; python put58.py"""
P = "/tmp/claude-0/s/727497978870/scratchpad/ways/next58/studies/liquid_mind/craft.py"; t = open(P).read()
def put(a, b, n=1):
    global t
    assert t.count(a) == n, (t.count(a), a[:90]); t = t.replace(a, b)
put("""one and the same place differ in nothing but the hand: so what sets their sights apart is what the joints do. Sums over that, of every reading with every joint, with every other reading and with what came, are its only memory
of a visit; they grow with every look by one fixed rule. From them the net reads,""", """one and the same place differ in nothing but the hand: so what sets their sights apart is what the joints do. Sums over that, of every reading with every joint, with every other reading and with what came, and of every
reading with every joint times where every reading stood (what a pedal does goes with where the car looks), are its only memory of a visit; they grow with every look by one fixed rule. From them the net reads,""")
put("""MOST = 128                                         # readings a body may have
""", """MOST = 128                                         # readings a body may have
TURNS = 20000                                      # what every joint does to every reading is kept beside where every reading stood as long as that is no more than so many numbers
""")
put("""    return {k: np.asarray(v, F) for k, v in s.items()}


def tell""", """    if readings ** 2 * hands.shape[1] <= TURNS:
        s["T"] = np.stack([s["S"][6], s["S"][:6].sum(0)])[..., None] * s["x1"]
    return {k: np.asarray(v, F) for k, v in s.items()}


def tell""")
put("""reading, what turns round with the sign of a joint, and of all together; and the units of this visit.\"\"\"""", """reading, what turns round with the sign of a joint, and of all together, and how what every joint does to every reading goes with where every reading stands; and the units of this visit.\"\"\"""")
put("""    return tuple(x.astype(F) for x in (odd, even, tie, rel, np.stack([2 * s["hg"] / n, 2 * s["hy"] / n], -1), whole)), units
""", """    turn = None
    if "T" in s:
        done, beside = np.stack([s["S"][6], s["S"][:6].sum(0)]), [np.stack([s[i][6], s[i][:6].sum(0)]) for i in ("N", "M")]
        turn = (s["T"] - done[..., None] * x1) / np.sqrt(beside[0][..., None] * beside[1][:, None] + 1e-30)[..., None] / units["spread"]
        turn = (2 * np.clip(turn, -1, 1) * n / (n + 3) * (live[:, None, None] * live)).astype(F)
    return (*(x.astype(F) for x in (odd, even, tie, rel, np.stack([2 * s["hg"] / n, 2 * s["hy"] / n], -1), whole)), turn), units
""")
put("""    def reads(self, odd, even, tie, rel, oddj, whole) -> tuple:""", """    def reads(self, odd, even, tie, rel, oddj, whole, turn) -> tuple:""")
put("""        q, g = line("q0", oddj), two("j0", hard.mean(1).T, np.abs(oddj), far(whole, joints))

        def turn(name, e, o, me, mo, a):
            \"\"\"One step of finding out: what is even, and what turns round with the sign.\"\"\"
            p = line(name + ".o", np.concatenate([o, mo], 1))
""", """        q, g = line("q0", oddj), two("j0", hard.mean(1).T, np.abs(oddj), far(whole, joints))
        if turn is not None:
            some, bent = self.w["td.0.weight"].shape[0], np.abs(turn)
            e, g = e + line("et", 4 * np.concatenate([bent.mean((2, 3)), bent.mean((1, 2))]).T), g + line("jt", 4 * bent.mean((1, 3)).T)
            as_moved, as_place = turn.reshape(-1, readings), turn.transpose(0, 2, 3, 1).reshape(-1, readings)

        def step(name, e, o, me, mo, a, more=0.):
            \"\"\"One step of finding out: what is even, and what turns round with the sign.\"\"\"
            p = line(name + ".o", np.concatenate([o, mo], 1)) + more
""")
put("""            (e, o), (g, q) = turn(f"turn.{l}", e, o, me, mo, far(a, readings)), turn(f"turnj.{l}", g, q, ne, no, far(a, joints))
""", """            there = by_joint = 0.
            if turn is not None:                                                                   # what a joint does to a reading, by where another stands: all three hear of it
                i, k, j = hears("td", o), hears("tk", o), hears("tj", q)
                moved, place = (as_moved @ k).reshape(2, readings, joints, some), (as_place @ i).reshape(2, joints, readings, some)
                law = lambda name, x: (x * self.w[f"{name}.{l}.weight"].T[:, None]).sum(0) * (readings * joints) ** -.5     # noqa: B023, E731
                there = line(f"tt.{l}", np.concatenate([law("ld", np.einsum("cdjq,jq->cdq", moved, j)), law("lk", np.einsum("cjkq,jq->ckq", place, j))], 1))
                by_joint = line(f"ttj.{l}", law("lj", np.einsum("cdjq,dq->cjq", moved, i)))
            (e, o), (g, q) = step(f"turn.{l}", e, o, me, mo, far(a, readings), there), step(f"turnj.{l}", g, q, ne, no, far(a, joints), by_joint)
""")
put('part = s["N"][:6] / (s["N"][:6].sum(0) + 1e-30)', 'part = s["N"][:6] / (s["N"][:6].sum(0) + 1e-30) * live                                      # of what never moves there is only noise')
put('log(spread / size), log(quick * 4 / (spread + 1e-9 * size))', 'log(np.maximum(spread / size, 1e-3)), log(np.maximum(quick * 4 / (spread + 1e-3 * size), 1e-3))')      # below that it is rounding
open(P, "w").write(t)
