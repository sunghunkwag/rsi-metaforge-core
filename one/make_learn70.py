"""learn70 = learn69, but every body counts by how far off it still is: what is wrong in a body is taken beside what has lately been wrong there (FAIR, as in off / (lately off + FAIR)), so that a body that cannot be told from its looks does not drown those in which small errors matter."""
p = "/tmp/claude-0/s/727497978870/scratchpad/one/"; s = open(p + "learn69.py").read()
def put(a, b, n=1):
    global s
    assert s.count(a) == n, (s.count(a), a[:80]); s = s.replace(a, b)
put("KEEN=2e-3 (or what stands in DIR/keen) LOOKS\"\"\"", "KEEN=2e-3 (or what stands in DIR/keen) LOOKS FAIR=.03 (what is wrong in a body counts beside what has lately been wrong there ; 0: as it is)\"\"\"")
put("    def work(some, of):\n", "    FAIR = float(E(\"FAIR\", .03)); much_ = lambda f: [2 * FAIR / (off.get((f, w), [FAIR])[0] + FAIR) if FAIR else 1. for w in (0, 1)]\n    def work(some, of):\n")
put("        for f in some:\n            for where, store in enumerate((", "        for f, by in some:\n            for where, store in enumerate((")
put("((l + AUX * n + WORTH * v) / of / 2).backward()", "((by[where] * l + AUX * n + WORTH * v) / of / 2).backward()")
put("net.zero_grad(set_to_none=True); [heads[f].zero_grad(set_to_none=True) for f in some]; said = work(some, of); i = 0", "net.zero_grad(set_to_none=True); [heads[f].zero_grad(set_to_none=True) for f, _ in some]; said = work(some, of); i = 0")
put("                        for j, f in enumerate(some):\n", "                        for j, (f, _) in enumerate(some):\n")
put("            for j, f in enumerate(s.some):\n", "            for j, (f, _) in enumerate(s.some):\n")
put("some = [every[j] for j in d.choice(len(every), min(BODIES * (1 + len(crew)), len(every)), False, far / far.sum())]", "some = [(every[j], much_(every[j])) for j in d.choice(len(every), min(BODIES * (1 + len(crew)), len(every)), False, far / far.sum())]")
put("far = np.array([(off.get((f, 0), [.3])[0] + .005) ** .5 for f in every])", "far = np.array([min(off.get((f, 0), [.3])[0] + .005, .1) ** .5 for f in every])")
put("l, n, v = h.lesson(net, heads[f], looks[f], store, B // 2, MANY); ", "l, n, v = h.lesson(net, heads[f], looks[f], store, B // 2, MANY)\n                if not np.isfinite(float(l) + float(n) + float(v)): print(f, where, 'is no number', float(l), float(n), float(v), flush=True); continue\n                ")
open(p + "learn70.py", "w").write(s)
