S = "/tmp/claude-0/s/727497978870/scratchpad/master/"; t = open(S + "mix64.py").read()
def put(a, b, n=1):
    global t
    assert t.count(a) == n, (t.count(a), a); t = t.replace(a, b)
put('way in ("four", "both", "swayed", "next"); p = B.Twin', 'way.rstrip("V") in ("four", "both", "swayed", "next"); judged, way = way.endswith("V"), way.rstrip("V"); p = B.Twin')
put('    net = lambda x:', '''    jd = {n: torch.from_numpy(np.array(v)) for n, v in k["judge"].items()}; judge = lambda x: F.linear(F.silu(F.linear(F.silu(F.linear(torch.from_numpy(x), jd["0.weight"], jd["0.bias"])), jd["2.weight"], jd["2.bias"])), jd["4.weight"], jd["4.bias"])[:, 0].numpy() * k["unit"]
    net = lambda x:''')
put('b = int(np.argmax(worth + 1e-9 * d.random(C))) if worth.std() > 1e-9 else int(d.integers(C));', 'worth = worth + far * judge(know.feel(now, (now - last) / dt ** .5, clock, did, dt, wait)) if judged else worth; b = int(np.argmax(worth + 1e-9 * d.random(C))) if worth.std() > 1e-9 else int(d.integers(C)); far = 1.;')
put('worth = np.zeros(C); alive = np.ones(C)', 'worth = np.zeros(C); alive = np.ones(C); far = 1.')
put('worth += g * alive * P.FADE_ ** (t % SPAN); alive = np.where(out["ended"][:C], .3, alive)', 'worth += g * (far if judged else alive * P.FADE_ ** (t % SPAN)); far *= P.FADE_ ** ticks; alive = np.where(out["ended"][:C], .3, alive)')
put('''                        x = sheet.some(np.array([0]), hold[None])[0]; gain, cost, over, done, ticks, *_ = p.futures(np.repeat(x[:, None], C, 1), 16, False);''', '''                        x = sheet.some(np.array([0]), hold[None])[0]
                        if judged:
                            m, ticks = p._moves(np.repeat(x[:, None, None], 16, 1).repeat(C, 2).astype(np.float32)); gain, cost, over, done, shown = p.engine.futures(m, ticks); sees = np.concatenate([s.units(np.concatenate([np.asarray(W.reach(shown, q))[:, -len(ticks):].reshape(16, 16, C, -1) for q in w_], -1)) for w_, s in p.sheets], -1)[:, :, 0].astype(float)
                        else: gain, cost, over, done, ticks, *_ = p.futures(np.repeat(x[:, None], C, 1), 16, False)
                       ''')
put('''.sum(1)[:, 0]; y = np.where(np.asarray(done)[:, 0], y, -np.inf);''', '''.sum(1)[:, 0]
                        if judged:
                            z, e = np.zeros((16, 2, D)), np.concatenate([[0], np.cumsum(ticks)]); z[:, :, o] = np.nan_to_num(sees[:, -2:]) / u; h = np.zeros((16, J)); h[:, perm] = x * turned; cm = P.tasted(np.repeat(now[:1, D:], 16, 0), g[:, -1, 0] / k["unit"], float(ticks[-1]), np.zeros(16, bool)); two = np.concatenate([z, np.stack([cm, cm], 1)], -1); dd = np.repeat(h[:, None], 6, 1)
                            y = (g[:, :, 0] * P.FADE_ ** e[:-1][None]).sum(1) + P.FADE_ ** e[-1] * judge(know.feel(two[:, 1], (two[:, 1] - two[:, 0]) / float(ticks[-1]) ** .5, np.full(16, clock[0] + e[-1] / know.beat), dd, float(ticks[-1]), np.full(16, wait[0])))
                        y = np.where(np.asarray(done)[:, 0], y, -np.inf);''')
open(S + "mix67.py", "w").write(t)
