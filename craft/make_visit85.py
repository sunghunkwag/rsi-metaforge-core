"""visit85 = visit84 with the rule of next57 for when hands are tried out (the pack says itself whether what has been practised did at least as well as what was found by trying), and several visits side by side in the count."""
S = "/tmp/claude-0/s/727497978870/scratchpad/craft/"; s = open(S + "visit84.py").read()
def put(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:80]); s = s.replace(a, b)
put("""                    if "seldom" in way and t:
                        won = led[t - 8:t].mean() > .5
                        if not won: gap, due = 8, t""", """                    if "seldom" in way and t:
                        won = bool(out["won"][0])
                        if not won: gap, due = 8, t""")
put("if t % 8 == 0 and t >= due and not out[\"lent\"][0]:", "if t % 8 == 0 and t >= due:")
put("if stands is not None and way != \"quick\": sheet.now[:] = -1", "if E(\"STANDS\") and stands is not None and way != \"quick\": sheet.now[:] = -1")
put("(hold if stands is None or way == \"quick\" else stands)", "(hold if stands is None or way == \"quick\" or not E(\"STANDS\") else stands)")
put("            if can is False: return None\n", "            if can is False: return None\n            assert \"won\" in out\n")
open(S + "visit85.py", "w").write(s)
s = open(S + "visit85.py").read()
put("""        f = f"{E('TEACH', S + 'master/judged')}/{name.replace('/', '_')}.pkl"\n""", """        f = next((q for q in (f"{x}/{name.replace('/', '_')}.pkl" for x in E("TEACH", S + "master/judged:" + S + "master/new").split(":")) if os.path.exists(q)), "nobody")\n""")
put("        g.moves = go; g.worth = (lambda: np.zeros(C)) if \"blind\" in way else (lambda: says()[1]) if \"teacher\" in way and t is not None else worth\n", """        faith = K.Trust()
        if "faith" in way: one = type("One", (K.Trust,), {"__float__": lambda s: 1.}); faith = g.trust = one()        # its word about places counts in full, whatever comes
        hear = g.hear
        def hears(sees, hands, gain, cost, over, done, ticks):
            hear(sees, hands, gain, cost, over, done, ticks)
            if t is None or "teacher" not in way: return
            know, _, judge, unit = t; ticks = np.asarray(ticks, float); b = np.nan_to_num(np.asarray(gain, float)) * weigh[0] + np.nan_to_num(np.asarray(cost, float)) * weigh[1]; n, late, e = len(hands), np.full(len(hands), g.came[0, 1]), np.concatenate([[0], np.cumsum(ticks)])
            for q in range(8): late = (f := np.exp(-ticks[q] / K.LATELY)) * late + (1 - f) * b[:, q] / ticks[q]
            x, y = (home(np.nan_to_num(np.asarray(sees[:, q], float))) for q in (7, 6)); c = np.stack([b[:, 7] / ticks[7], late], 1) / unit
            v = judge(know.feel(np.concatenate([x, c], 1), np.concatenate([x - y, np.zeros((n, 2))], 1) / ticks[7] ** .5, np.full(n, g.clock[0] + e[8] / K.BEAT), np.repeat(back(np.asarray(hands, float))[:, None], 6, 1), float(ticks[7]), np.full(n, wait[0]))) * unit
            faith.hear(v, (b[:, 8:] * K.KEEPS ** (e[8:-1] - e[8])).sum(1), e[-1] - e[8], np.asarray(done, bool) & np.isfinite(sees).all((1, 2)) & ~np.asarray(over, bool)[:, :8].any(1))
        g.hear = hears; g.moves = go; g.worth = (lambda: np.zeros(C)) if "blind" in way else (lambda: float(faith) * says()[1]) if "teacher" in way and t is not None else worth; g.faith = lambda: float(faith if "teacher" in way else g.trust)
""")
put("        finally: p.close()\n        return G, led, off, lived\n", "            kept = p.guide.faith() if way != \"quick\" else 0.\n        finally: p.close()\n        return G, led, off, lived, kept\n")
put(" looks)\" for way in r if way", " looks), believed {np.mean([x[4] for (a, _), x in got.items() if a == way]):.2f}\" for way in r if way")
open(S + "visit85.py", "w").write(s)
