"""Writes the learner, the actor and the readers of hand73 out of those of hand67. Only to be run when none of them runs."""
S = "/tmp/claude-0/s/727497978870/scratchpad/one/"
def make(src, dst, *swaps):
    s = open(S + src).read()
    for a, b, n in swaps: assert s.count(a) == n, (src, s.count(a), a); s = s.replace(a, b)
    open(S + dst, "w").write(s)
make("learn72.py", "learn73.py", ("import hand67 as h, shaken\n", "import hand73 as h, shaken73 as shaken\n", 1), ("d = h.d = ", "d = h.h.d = ", 1), ("int(h.d.integers(2 ** 31))", "int(h.h.d.integers(2 ** 31))", 1), ('mean, lessons = k["mean"], k["lessons"]', 'mean, lessons = {**{n: p.detach().clone() for n, p in net.state_dict().items()}, **k["mean"]}, k["lessons"]', 1))
make("live72.py", "live73.py", ("import hand67 as h, shaken\n", "import hand73 as h, shaken73 as shaken\n", 1))
make("heart67.py", "heart73.py", ("import hand67 as h\n", "import hand73 as h\n", 1), ("h.d = np.random", "h.h.d = np.random", 1))
