"""Writes the learner, the actor and the readers of hand74 out of those of hand73. Only to be run when none of them runs."""
S = "/tmp/claude-0/s/727497978870/scratchpad/one/"
def make(src, dst, *swaps):
    s = open(S + src).read()
    for a, b, n in swaps: assert s.count(a) == n, (src, s.count(a), a); s = s.replace(a, b)
    open(S + dst, "w").write(s)
make("learn73.py", "learn74.py", ("import hand73 as h, shaken73 as shaken\n", "import hand74 as h, shaken74 as shaken\n", 1))
make("live73.py", "live74.py", ("import hand73 as h, shaken73 as shaken\n", "import hand74 as h, shaken74 as shaken\n", 1))
make("heart73.py", "heart74.py", ("import hand73 as h\n", "import hand74 as h\n", 1))
make("near73.py", "near74.py", ("import hand73 as h\n", "import hand74 as h\n", 1), ("if D * D * J <= h.MOST_T else {}); ", 'if D * D * J <= h.MOST_T else {}); one.update({f(k): v for k in ("gx", "yx", "hg", "hy") for f, v in ((lambda k: "P" + k, np.outer(one[k], one["x1"])), (lambda k: "Q" + k, one[k] ** 2))}); ', 1))
make("again.sh", "again74.sh", ("learn73.py", "learn7[34].py", 2), ("LEARN=learn73", "LEARN=learn74", 1))
make("held_read.sh", "held_read.sh", ("one/heart73.py", "one/heart74.py", 1))
