"""visit84 = visit56 + the way "seldom": as long as the practised hand wins after a look, the next look comes after twice as many moments (no more than MOSTGAP); when what was held wins, hands are tried out again at once. Also counts the real moments."""
S = "/tmp/claude-0/s/727497978870/scratchpad/craft/"; s = open(S + "visit56.py").read()
def put(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:80]); s = s.replace(a, b)
put("""            for t in range(T):
                if t % 8 == 0 and not out["lent"][0]:""", """            gap, due, at_, MOST_ = 8, 0, 0, int(E("MOSTGAP", 64))
            for t in range(T):
                if t % 8 == 0:
                    lived[0] += 8 * (C if way != "quick" and t else 1)
                    if "seldom" in way and t:
                        won = led[t - 8:t].mean() > .5
                        if not won: gap, due = 8, t
                        elif at_ == t - 8: gap = min(2 * gap, MOST_); due = at_ + gap
                    else: due = t
                if t % 8 == 0 and t >= due and not out["lent"][0]:
                    at_ = t; lived[0] += 256; lived[1] += 1""")
put("        off = []; seed", "        off, lived = [], [0, 0]; seed")
put("        return G, led, off\n", "        return G, led, off, lived\n")
put(", off {np.mean([q[1] for (a, _), x in got.items() if a == way for q in x[2]] or [np.nan]):.3f}\"", ", off {np.mean([q[1] for (a, _), x in got.items() if a == way for q in x[2]] or [np.nan]):.3f}, moments {np.mean([x[3][0] for (a, _), x in got.items() if a == way]) / np.mean([x[3][0] for (a, _), x in got.items() if a == 'quick']):.2f} ({np.mean([x[3][1] for (a, _), x in got.items() if a == way]):.0f} looks)\"")
open(S + "visit84.py", "w").write(s)
