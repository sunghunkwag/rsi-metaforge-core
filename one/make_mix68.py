S = "/tmp/claude-0/s/727497978870/scratchpad/one/"; t = open(S + "mix66.py").read()
def put(a, b, n=1):
    global t
    assert t.count(a) == n, (t.count(a), a); t = t.replace(a, b)
put("import hand66 as h", "import hand67 as h")
put("one (the one hand alone; the looks go on) | bone (one copy by the tries, three by the one hand) ;", "one (the one hand alone; the looks go on) | four (four copies of it that sway more and more, the best goes on) | bone (one copy by the tries, three by the one hand); with V behind it: the one that goes on is chosen by what came and by what the hand itself says the place is worth to it ;")
put('C, splits, looks, by1 = 4, way in ("both", "bone"), way in ("quick", "both", "one", "bone"), way in ("one", "bone");', 'judged, way = way.endswith("V"), way.rstrip("V"); C, splits, looks, by1 = 4, way in ("both", "bone", "four"), way in ("quick", "both", "one", "bone", "four"), way in ("one", "bone", "four");')
put("loud, sway, worth, alive = np.array([0., 0., .25, .5])[:, None], d.normal(size=(C, J)), np.zeros(C), np.ones(C)", "loud, sway, worth, alive, far = np.array([0., 0., .25, .5] if way != 'four' else [0., .15, .3, .5])[:, None], d.normal(size=(C, J)), np.zeros(C), np.ones(C), 1.; best, grad, told = np.zeros((C, J)), np.zeros((C, J)), np.zeros((C, 2)); five = lambda: np.concatenate([did[:, :3], best[:, None], grad[:, None]], 1)")
put("b = int(np.argmax(worth + 1e-9 * d.random(C))) if worth.std() > 1e-9 else int(d.integers(C));", """
                    if judged: worth = worth * (1 - P.FADE_) / float(hand.units["g"][0]) + far * hand.moves(now[:, :D], last[:, :D], dt, clock, now[:, D:], fresh, five(), told, False)[1]
                    far = 1.; b = int(np.argmax(worth + 1e-9 * d.random(C))) if worth.std() > 1e-9 else int(d.integers(C));""")
put("if by1: hand.sq = hand.sq[b:b + 1].repeat(C, 1)", "best, grad, told = (np.repeat(z[b:b + 1], C, 0) for z in (best, grad, told))\n                    if by1: hand.sq = hand.sq[b:b + 1].repeat(C, 1)")
# the look: heard by all copies that stand at the place where it was made
put("hand.hear({n: torch.from_numpy(z)[None].expand(C, *z.shape) for n, z in s.items()})", """hand.hear({n: torch.from_numpy(z)[None].expand(C, *z.shape) for n, z in s.items()}); w_ = h.last_look(x, y); here = slice(0, C if t % SPAN == 0 or not splits else 1); best[here], grad[here], told[here] = w_""")
put("do[:1 if splits else C] = hold", "do[:(way != 'four') if splits else C] = hold")
put("i = slice(1 if splits else 0, C)", "i = slice(1 if splits and way != 'four' else 0, C)")
put("a = hand.moves(now[:, :D], last[:, :D], dt, clock, now[:, D:], fresh, did[:, :3]);", "a, _ = hand.moves(now[:, :D], last[:, :D], dt, clock, now[:, D:], fresh, five(), told);")
put("worth += g * alive * P.FADE_ ** (t % SPAN);", "worth += g * (far if judged else alive * P.FADE_ ** (t % SPAN)); far *= P.FADE_ ** ticks;")
put("did[new, 1:] = 0\n", "did[new, 1:] = 0; best[new], grad[new], told[new] = 0, 0, 0\n")
open(S + "mix68.py", "w").write(t)
