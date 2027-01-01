S = "/tmp/claude-0/s/727497978870/scratchpad/"
s = open(S + "one/looks68.py").read()
def put(a, b, n=1):
    global s
    assert s.count(a) == n, (s.count(a), a[:100]); s = s.replace(a, b)
put('argv: PROGRAM OUTDIR TEACHER.pkl.. ; env ROUNDS=4 (with other laws) LOOKS=16 (in a visit) GROUPS=8 (visits side by side, in two engines) NICE TAKEN ;', 'Every visit has laws of its own here (looks68.py had two laws in a round of eight visits, and the one hand knew them by heart).\nargv: PROGRAM OUTDIR TEACHER.pkl.. ; env ROUNDS=4 LOOKS=8 (in a visit) GROUPS=8 (visits side by side) ENGINES=GROUPS (each with laws of its own) DICE=72 (another number: other visits) LAWDICE=DICE SPELL=0 (seconds: goes on with further rounds until then) NICE TAKEN ;')
put('int(E("ROUNDS", 4)), int(E("LOOKS", 16)), int(E("GROUPS", 8)), 16;', 'int(E("ROUNDS", 4)), int(E("LOOKS", 8)), int(E("GROUPS", 8)), 16; DICE, LAWDICE, SPELL = int(E("DICE", 72)), int(E("LAWDICE", E("DICE", 72))), float(E("SPELL", 0));')
i = s.index("        GROUPS, ROUNDS = (2, 2 * int"); j = s.index("\n", i); s = s[:i] + '        few = "H1" in name or "G1" in name or "Mjlab" in name or name.startswith(("myo", "Panda", "Spot")); GROUPS = 2 if few else int(E("GROUPS", 8)); ENG = min(int(E("ENGINES", GROUPS)), GROUPS); ROUNDS = 99 if SPELL else int(E("ROUNDS", 4)) * (4 if few else 1)        # those of whom a hundred take too much room' + s[j:]
put('            for r in range(ROUNDS):\n                part', '            for r in range(ROUNDS):\n                if SPELL and r and (time.time() - t0) * (r + 1) / r > SPELL: break\n                part')
put('d = np.random.default_rng([root, 68, r]); es = [Alike(name, d.integers(1, 2 ** 31 - 1, GROUPS // 2), np.random.default_rng([root, 68, r, q])) for q in range(2)];', 'd = np.random.default_rng([root, DICE, r]); es = [Alike(name, d.integers(1, 2 ** 31 - 1, GROUPS // ENG), np.random.default_rng([root, LAWDICE, r, q])) for q in range(ENG)];')
put('m = G // 2 * 16; got = [e.step(raw[i * m:(i + 1) * m], ticks) for i, e in enumerate(es)]', 'm = G // ENG * 16; got = [e.step(raw[i * m:(i + 1) * m], ticks) for i, e in enumerate(es)]', 2)
put('np.log(256), LOOKS - 1)', 'np.log(160), LOOKS - 1)'); put('np.log(200), LOOKS)', 'np.log(160), LOOKS)')
put('looks of {ROUNDS * GROUPS * LOOKS} in {visit} visits', 'looks in {visit} visits with {visit // GROUPS * ENG} laws')
open(S + "one/looks72.py", "w").write(s)
