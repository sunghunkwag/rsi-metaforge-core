"""Two questions of a reviewer about the cheap road to a level (byhand/raised.py), answered on a changed copy of the core.

python -m rsi14.byhand.powers opens CHAIN OUT.jsonl          percent of the levels found with 100,000 units
python -m rsi14.byhand.powers price CHAIN OUT.json           what the search would pay for the second limit, before and after the first one was raised

1. raised.py works out "the value at which this expression is nothing" by a routine of the session's that looks both ways. Does the symbol do as well as the search finds it, UNTIL z stays: z + E(z), or z - E(z), from 1?
2. Can one more limit open the levels with powers that are no whole numbers? The power of Q in a relation may then also be the value of another variable of the question, v or v + 1.

The change is made in a copy in a folder of its own (``changed``); nothing of rsi14/core is touched.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MARK = "RSI14_POWERS"


def changed(to: Path) -> Path:
    """The core with both changes, compiled under the name that rsi14/engine.py looks for."""
    from rsi11 import engine as E
    from rsi14 import engine
    for part in ("rsi12", "rsi14"):
        shutil.copytree(ROOT / part / "core", to / part / "core", ignore=shutil.ignore_patterns("_build"))
    core = to / "rsi14" / "core"
    text = {f: (core / f).read_text() for f in ("inquire.c", "change.c", "price.c")}

    def sub(f, a, b):
        assert text[f].count(a) == 1, (f, text[f].count(a), a[:80])
        text[f] = text[f].replace(a, b)
    # codes of terms from 4096 on, powers from 16 on: the value of variable (b - 16) / 2, and one more if b is odd
    sub("inquire.c", "#define F_OF(c) ((c) < 64 ? (c) >> 2 : ((c) - 64) >> 4)", "#define F_OF(c) ((c) < 64 ? (c) >> 2 : (c) < 4096 ? ((c) - 64) >> 4 : ((c) - 4096) >> 8)")
    sub("inquire.c", "#define B_OF(c) ((c) < 64 ? (c) & 3 : ((c) - 64) & 15)", """#define B_OF(c) ((c) < 64 ? (c) & 3 : (c) < 4096 ? ((c) - 64) & 15 : ((c) - 4096) & 255)
static __thread const double **LINECOL; static int VMODE; void vmode_set(int k) { VMODE = k; }
static inline double expo_(int b, int r) { const double *const *c = LINECOL ? (const double *const *)LINECOL : (const double *const *)NOW->col; return c[(b - 16) >> 1][r] + ((b - 16) & 1); }""")
    sub("inquire.c", "#define term_q(b, y) ((b) < 3 ? term_q(b, y) : raised_to(y, b))", "#define term_q(b, y) ((b) < 3 ? term_q(b, y) : (b) < 16 ? raised_to(y, b) : pow(y, expo_(b, r)))")
    sub("inquire.c", "#define term_dq(b, y) ((b) < 3 ? term_dq(b, y) : (b) * raised_to(y, (b) - 1))", "#define term_dq(b, y) ((b) < 3 ? term_dq(b, y) : (b) < 16 ? (b) * raised_to(y, (b) - 1) : expo_(b, r) * pow(y, expo_(b, r) - 1))")
    sub("inquire.c", "two = -1, sum[16], sq = -1; for (int b = 0; b < 16; b++) sum[b] = -1;", "two = -1, sum[64], sq = -1; for (int b = 0; b < 64; b++) sum[b] = -1;")
    sub("inquire.c", "for (int b = 3; b < 16; b++) high |= sum[b] >= 0; if (high) { for (int b = 0; b < 16; b++) if (sum[b] >= 0)", "for (int b = 3; b < 64; b++) high |= sum[b] >= 0; if (high) { for (int b = 0; b < 64; b++) if (sum[b] >= 0)")
    # a set more for every variable of the question: 1 and f(x), each with Q^0, Q^1, Q^v and Q^(v + 1)
    sub("inquire.c", "sets += up; ON_LINE = 0;", "int at_v[MAXV], nv = 0; if (VMODE && (q->kind == 0 || q->kind == 2 || q->kind == 5)) for (int k = 0; k < n; k++) if (rel[k] != i) at_v[nv++] = rel[k]; int upv = (VMODE & 3) * nv; sets += up + upv; const double *linecol[MAXV]; for (int k = 0; k < I->d; k++) linecol[k] = I->col[k]; ON_LINE = 0;")
    sub("inquire.c", "ALL w[r] = I->X[0][rel[k]][3]; I->col[rel[k]] = w; }", "ALL w[r] = I->X[0][rel[k]][3]; I->col[rel[k]] = w; linecol[rel[k]] = w; } linecol[i] = I->X[1][i];")
    sub("inquire.c", "double fine = fmax(3e-13, 100 * off); int S[16], k = 0;\n", "double fine = fmax(3e-13, 100 * off); int S[16], k = 0; LINECOL = linecol; for (int z = 0; z < I->d; z++) LINE_V[z] = linecol[z][3];\n")
    sub("inquire.c", "else for (int z = 0; z < 12; z++) set[z] = LADDER[l - up][z];", """else if (l < up + upv) { int f = WITH[(l - up) / nv], v = at_v[(l - up) % nv], to[4] = {0, 1, 16 + 2 * v, 17 + 2 * v}; for (int z = 0; z < 4; z++) { set[1 + 2 * z] = 4096 + to[z]; set[2 + 2 * z] = 4096 + (f << 8 | to[z]); } set[0] = 8; }
        else for (int z = 0; z < 12; z++) set[z] = LADDER[l - up - upv][z];""")
    s = text["inquire.c"]                                        # every way out of the loop over the sets puts the pointer back
    a, b = s.index("double fine = fmax(3e-13, 100 * off); int S[16], k = 0; LINECOL = linecol;"), s.index("if (k < 2 || k > MAXP + 1) return 0;\n    CLOSED[0]")
    text["inquire.c"] = s[:a] + s[a:b].replace("return 0;", "{ LINECOL = 0; return 0; }") + "    LINECOL = 0;\n    " + s[b:]
    sub("inquire.c", "if (up && k) { if (k < best_k)", "if (up + upv && k) { if (k < best_k)")
    sub("inquire.c", "if (up && best_k < 99)", "if (up + upv && best_k < 99)")
    sub("inquire.c", "static int ON_LINE, LINE_S[16];", "static double LINE_V[MAXV]; static int ON_LINE, LINE_S[16];")
    sub("price.c", "double t = LINE_C[k] * term_f(F_OF(LINE_S[k]), p->x[r]) * raised_to(one[r], B_OF(LINE_S[k]));", "int b_ = B_OF(LINE_S[k]); double t = LINE_C[k] * term_f(F_OF(LINE_S[k]), p->x[r]) * (b_ < 16 ? raised_to(one[r], b_) : pow(one[r], LINE_V[(b_ - 16) >> 1] + ((b_ - 16) & 1)));")
    sub("change.c", "for (int k = 0; k < m; k++) { double t = s[k][r] * raised_to(z, b[k]); e += t; d += b[k] * t; }", "for (int k = 0; k < m; k++) { double ex = b[k] < 16 ? b[k] : expo_(b[k], r), t = s[k][r] * (b[k] < 16 ? raised_to(z, b[k]) : pow(z, ex)); e += t; d += ex * t; }")
    # the root as the program that is found says it, run as every loop that adds to z is run (until_adds). 1 + 2 * start (nothing, 1, 2, pi) + form (0: z + E(z), 1: z - E(z))
    sub("change.c", "static void root_of(int m, const double *const *s, const int *b, double *out) {\n", """static int ROOTMODE; void rootmode_set(int k) { ROOTMODE = k; }
typedef struct { int m; const double *const *s; const int *b; } Rel_;
static void rel_(void *who, const double *one, const double *two, double *y, double *e) { (void)two; const Rel_ *p = who; ALL { double v = 0, size = 0; for (int k = 0; k < p->m; k++) { double t = p->s[k][r] * (p->b[k] < 16 ? raised_to(one[r], p->b[k]) : pow(one[r], expo_(p->b[k], r))); v += t; size += fabs(t); } y[r] = v; e[r] = 2e-16 * size; } }
static void root_of(int m, const double *const *s, const int *b, double *out) {
    if (ROOTMODE) {
        static const int AT[] = {E_NIL, ONE, TWO, PI}; int minus = (ROOTMODE - 1) & 1, o = AT[(ROOTMODE - 1) >> 1]; Prog q; memset(&q, 0, sizeof q); q.loop = UNTIL; q.body.n = 3; q.body.root = 2; q.body.op[0] = E_Z; q.body.op[1] = E_F; q.body.a[1] = 0; q.body.op[2] = minus ? SUB : ADD; q.body.a[2] = minus ? 0 : 1; q.body.b[2] = minus ? 1 : 0;
        Row z, off; ALL z[r] = o == ONE ? 1 : o == TWO ? 2 : o == PI ? 3.14159265358979323846 : 0; Rel_ who = {m, s, b}; int rounds = until_adds(&q, 0, 0, rel_, &who, z, out, off, 0); ROOTS[0]++; ROOTS[1] += rounds; if (NOW) pay(NOW, 4 + 3 * m * rounds); return; }
""")
    for f, t in text.items():
        (core / f).write_text(t)
    (to / "build").mkdir()
    subprocess.run(["gcc", *E.FLAGS, "-DPERFECT", "-DOPENMOST=60", "-o", str(to / "build" / engine._build().name), str(core / "inquire.c"), "-lm"], check=True)
    return to / "build"


ROOTS = ["the session's", *(f"until {z} ; {f}" for z in ("0", "1", "2", "pi") for f in ("+ z f z", "- z f z"))]          # rootmode 0 .. 8


def opens(chain: str, out: str) -> None:
    from rsi14.byhand import opened, raised
    from rsi14.byhand.common import C, enter, np, say
    from rsi14.byhand.shut_vessel import drawn
    from rsi14.engine import lib
    opened.M, _ = raised.begin(chain)
    of = {k: [int(q) for q, _ in v] for k, v in drawn(enter(), 150).items() if k in ("level: root", "level: odd root")}
    kind = {q: k for k, v in of.items() for q in v}
    jobs = [(q, s) for q in kind for s in (99, 98, 97)]
    for purse in (1e5, 4e5):
        for v in (0, 1):
            ok = {}
            lib().vmode_set(v)
            raised.raise_to(raised.HIGHEST)
            for mode, how in enumerate(ROOTS):
                lib().rootmode_set(mode)
                with C.mp.get_context("fork").Pool(C.cores()) as p:
                    got = p.map(opened.job, [(q, purse, s) for q, s in jobs], chunksize=4)
                ok[how] = np.array([r == 1 and u <= 1.1 * purse for _, _, r, u in got])
                ok[how + ": wrong"] = sum(r == -1 for _, _, r, _ in got)
            found = [ok[h] for h in ROOTS[1:]]                   # the eight programs that the search can find, alone, and all of them kept and tried one after the other, each with units of its own
            rows = [(h, ok[h], ok[h + ": wrong"]) for h in ROOTS] + [("any of the eight", np.any(found, 0), None), ("z + E(z) or z - E(z), from 1", found[2] | found[3], None)]
            for how, x, wrong in rows:
                share = lambda want: round(100 * float(np.mean([a for a, (q, _) in zip(x, jobs) if want in ("all", kind[q])])), 1)
                line = {"chain": chain, "the root": how, "highest whole power": raised.HIGHEST, "powers that are values of variables": bool(v), "purse": purse, "found": {k: share(k) for k in of}, "of all": share("all"), "questions": {k: len(q) for k, q in of.items()}, "wrong": wrong}
                open(out, "a").write(json.dumps(line) + "\n")
                say(**line)


def price(chain: str, out: str) -> None:
    """As raised.price_of does it. Before: the looks with every limit raised in turn, the symbol still to be found, and the trial of what was found. After the first limit was raised: the same looks and the same trial, but the symbol is there already and
    is the first that is tried on the relation."""
    from rsi14.byhand import opened, raised
    from rsi14.byhand import price as R, programs as P
    from rsi14.byhand.common import C, W, enter, np, say
    from rsi14.byhand.shut_vessel import drawn
    from rsi14.engine import lib
    M, pile = raised.begin(chain)
    lib().vmode_set(1)
    raised.raise_to(0)
    small = sorted((k for k, _ in pile["level: odd root"]), key=lambda k: (W.law("curated", int(k)).d, k))[:24]
    with C.mp.get_context("fork").Pool(C.cores()) as p:
        got = p.map(opened.job, [(k, 1e5, s) for k in small for s in (99, 98, 97)], chunksize=1)
    good = [k for k in small if sum(r == 1 for q, _, r, _ in got if q == k) >= 2]
    eight = [int(good[z]) for z in np.random.default_rng([1414, 3]).permutation(len(good))[:8]]
    whole, keep = raised.raise_to, raised.HIGHEST
    raised.raise_to, raised.HIGHEST = (lambda power, exact=1.0: whole(0, exact)), 3        # whole powers stay at two: only the new limit is raised
    r = raised.price_of(P.Language(), chain, eight)
    raised.raise_to, raised.HIGHEST = whole, keep
    lib().rootmode_set(0)
    for k, q in r["questions"].items():
        one = q.get("symbols", 0) / max(1, q.get("tried", 0) + q.get("of that cost", 1) / (1 + q.get("right ones", 0)))                       # a symbol on this relation, in the mean
        q["after the first"] = q["looks"] + raised.OTHERS * R.PURSE + one + 2e5
    r["after the first"] = float(np.median([q["after the first"] for q in r["questions"].values()]))
    say(chain=chain, questions=eight, before=r["price"], after=r["after the first"])
    json.dump({"chain": chain, **r}, open(out, "w"), indent=1)


if __name__ == "__main__":
    what, chain, out = sys.argv[1:4]
    if not os.environ.get(MARK):
        os.environ["RSI14_PERFECT"] = "1"
        with tempfile.TemporaryDirectory() as t:
            build = changed(Path(t))
            sys.exit(subprocess.run([sys.executable, "-W", "ignore", "-m", "rsi14.byhand.powers", *sys.argv[1:]], env={**os.environ, MARK: "1", "RSI14_BUILD_DIR": str(build)}).returncode)
    {"opens": opens, "price": price}[what](chain, out)
