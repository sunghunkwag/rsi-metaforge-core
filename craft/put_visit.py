"""visit56.py with a witness: how far the one hand's moves are from those of its teacher, who is told everything, at every moment that is lived ahead; and ways in which the judge's word is left out or the teacher leads (applied once)."""
p = "/tmp/claude-0/s/727497978870/scratchpad/craft/visit56.py"; s = open(p).read()
def put(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:70]); s = s.replace(a, b)
put("""    def visit(name, v, way):
        seed""", """    def teacher(name):
        \"\"\"The practised hand of this body alone, with its judge: it is told its wires.\"\"\"
        f = f"{E('TEACH', S + 'master/judged')}/{name.replace('/', '_')}.pkl"
        if not os.path.exists(f): return None
        k = pickle.load(open(f, "rb")); know = P.Hand(len(k["know"]["mean"]) - P.CAME, len(k["loud"]), np.random.default_rng(0), k["know"]); w, j = ({n: np.array(x) for n, x in k[i].items()} for i in ("hand", "judge")); a, b, c = "abc" if "a.weight" in j else "024"; silu = lambda x: x / (1 + np.exp(-np.clip(x, -60, 60)))
        three = lambda x, w, a, b, c: silu(silu(x @ w[a + ".weight"].T + w[a + ".bias"]) @ w[b + ".weight"].T + w[b + ".bias"]) @ w[c + ".weight"].T + w[c + ".bias"]; return know, lambda x: np.tanh(three(x, w, "a", "b", "c")).astype(float), lambda x: three(x, j, a, b, c)[:, 0].astype(float), k["unit"]
    def watch(p, name, way, off):
        \"\"\"From now on the guide of this pack is watched, or led by its teacher.\"\"\"
        g, t = p.guide, teacher(name); x = [s for _, s in p.sheets]; o = np.concatenate([np.asarray(s.order[0]) + q for s, q in zip(x, np.cumsum([0] + [s.order.shape[1] for s in x[:-1]]))]); u = np.concatenate([np.asarray(s.unit[0]) for s in x]).astype(float); perm, turned, wait = p.perm[0].copy(), p.turned[0].copy(), np.full(C, int(p.delay[0]))
        def home(r): y = np.zeros(r.shape); y[..., o] = r / u; return y
        def back(a): y = np.zeros(a.shape); y[..., perm] = a * turned; return y
        does, worth, moves = g.does, g.worth, g.moves
        def says():
            know, hand, judge, unit = t; now, was = (np.concatenate([home(q), c / unit], 1) for q, c in ((g.x, g.came), (g.was, g.before))); did = back(np.concatenate([g.did, np.repeat(g.did[:, -1:], 6 - g.did.shape[1], 1)], 1)); f = know.feel(now, (now - was) / g.dt ** .5, g.clock, did, g.dt, wait); return hand(f)[:, perm] * turned, judge(f) * unit
        g.before = g.came.copy(); see = g.see
        def seen(x, m, gain, cost, ticks, new): b = g.came.copy(); see(x, m, gain, cost, ticks, new); g.before = np.where(new[:, None], g.came, b)
        g.see = seen
        def go():
            if t is None: return moves()
            a, _ = says(); mine = does(); off.append((g.seen, float(((mine[0] - a) ** 2)[1:].mean()), float(((mine[0] - a) ** 2)[0].mean())))
            return K.quarters((a if "teacher" in way else mine[0]) + np.resize(K.SWAYS, C)[:, None] * g.sway)
        g.moves = go; g.worth = (lambda: np.zeros(C)) if "blind" in way else (lambda: says()[1]) if "teacher" in way and t is not None else worth
    def visit(name, v, way):
        off = []; seed""")
put("""            if can is False: return None""", """            if can is False: return None
            if way != "quick": watch(p, name, way, off)""")
put("        return G, led\n", "        return G, led, off\n")
put(" spent = ", " _ = ") if s.count(" spent = ") == 1 else None
put("""(f" | {(r['guided'].mean() - r['quick'].mean()) / s:+.2f}, led {np.mean([x[1].mean() for (a, _), x in got.items() if a == 'guided']):.2f}" if "guided" in r and "quick" in r else "")""", """"".join(f" | {way} {(r[way].mean() - r['quick'].mean()) / s:+.2f}, led {np.mean([x[1].mean() for (a, _), x in got.items() if a == way]):.2f}, off {np.mean([q[1] for (a, _), x in got.items() if a == way for q in x[2]] or [np.nan]):.3f}" for way in r if way != "quick" and "quick" in r)""")
open(p, "w").write(s)
