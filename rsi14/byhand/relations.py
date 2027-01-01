"""Could raising the limits alone open a course or a total: more functions of x, higher powers of the quantity, more terms, more values on a line? (A reviewer's test, made again.)

python -m rsi14.byhand.relations OUT.json [KINDS]

The system closes a relation when a few terms f(x) * Q^b add up to nothing on all values of a line. If ALL terms of a large dictionary together are independent along a line, then no part of them closes, however many terms a set may hold. The line is
the one that no answer can do without: the time of a course, the end of a total. Worked out to 130 digits at 62 places:

    first     the system's own eight functions of x (1, x, x^2, x^3, x^4, ln x, 1/x, exp x), each with the powers 0 to 5 of Q: 48 terms at once (the system has ten, and powers up to 2)
    second    more functions (atan, ln(1 + x), and exp(-x), exp of plus and minus the slope of the rate for a course; x^-2, sqrt, x ln x and powers with exponents that stand in the rate for a total), each with 1, Q, ln|Q| and 1/Q: 52 to 60 terms

What is left of the last dependent column is nothing (less than 1e-100) if there is a relation, and 1e-20 to 1e-75 if there is none: smooth functions on a short line are nearly dependent, and 130 digits tell the one from the other. Integrals by Gauss
and Legendre with 48 places, halved until both halves say the same to 1e-112. Beside the stuck kinds the same for kinds that the old symbols can say, where a relation has to be found.
"""
from __future__ import annotations

import json
import sys
import time

import mpmath as mp
from mpmath.calculus.quadrature import GaussLegendre

from rsi14.byhand.common import C, W, enter, np, say
from rsi14.byhand.shut_vessel import drawn

DIGITS, PLACES, NOTHING = 130, 62, -100
ONE = {"neg": lambda a: -a, "exp": mp.exp, "ln": mp.log, "sqrt": mp.sqrt, "abs": abs, "sin": mp.sin, "cos": mp.cos, "tanh": mp.tanh}
mp.mp.dps = DIGITS
NODES = GaussLegendre(mp.mp).calc_nodes(5, mp.mp.prec)
EIGHT = [lambda x: mp.mpf(1), lambda x: x, lambda x: x ** 2, lambda x: x ** 3, lambda x: x ** 4, mp.log, lambda x: 1 / x, mp.exp]
OF_Q = [lambda y: mp.mpf(1), lambda y: y, lambda y: mp.log(abs(y)), lambda y: 1 / y]


def rate(words, x):
    """A published rate, written in reverse Polish, at one point."""
    st = []
    for w in words:
        if w in ("+", "-", "*", "/", "^"):
            b, a = st.pop(), st.pop()
            st.append(a + b if w == "+" else a - b if w == "-" else a * b if w == "*" else a / b if w == "/" else a ** int(b) if b == int(b) else a ** b)
        elif w in ONE:
            st.append(ONE[w](st.pop()))
        else:
            st.append(mp.mpf(w[1:]) if w[0] == "#" else x[int(w)])
    return st[0]


def integral(f, a, b, deep: int = 0, whole=None):
    def rule(a, b):
        h, c = (b - a) / 2, (a + b) / 2
        return h * mp.fsum(w * f(c + h * t) for t, w in NODES)
    whole = rule(a, b) if whole is None else whole
    m = (a + b) / 2
    l, r = rule(a, m), rule(m, b)
    if abs(l + r - whole) <= mp.mpf(10) ** -112 * max(mp.mpf(1), abs(whole)) or deep > 40:
        return l + r
    return integral(f, a, m, deep + 1, l) + integral(f, m, b, deep + 1, r)


def remains(columns) -> float:
    """log10 of the least that is left of a column when those before it are taken out (Gram and Schmidt, twice)."""
    Q, least = [], mp.mpf(1)
    for c in columns:
        s = mp.sqrt(mp.fsum(v * v for v in c))
        v = [a / s for a in c]
        for _ in range(2):
            for q in Q:
                h = mp.fdot(v, q)
                v = [a - h * b for a, b in zip(v, q)]
        s = mp.sqrt(mp.fsum(a * a for a in v))
        least = min(least, s)
        if s < mp.mpf(10) ** -110:
            return -999.0
        Q.append([a / s for a in v])
    return float(mp.log10(least))


def one(a) -> tuple:
    """A line by lot; if the quantity does not move on it (rates that are cut off at nothing), another one."""
    kind, k, seed = a
    for draw in range(8):
        r = on_a_line(kind, k, seed + 1000 * draw)
        if isinstance(r[2], list):
            break
    return r


def on_a_line(kind: str, k: int, seed: int) -> tuple:
    row, law, rng = enter()["rows"][k], W.law("curated", int(k)), np.random.default_rng([31, seed])
    words, s = row["text"].split(), row["solve"][0]
    p = [mp.mpf(float(v)) for v in rng.uniform(law.low, law.high)]
    f = lambda q: rate(words, [*p[:s], q, *p[s + 1:]])
    try:
        if kind.startswith("total"):                             # from a = p[s] to b: the rate added up
            a = p[s]
            xs = [b for b in sorted(mp.mpf(float(v)) for v in rng.uniform(0.3, 3.5, PLACES)) if abs(b - a) > 1e-3]
            at = integral(f, a, xs[0])
            ys = [at]
            for u, v in zip(xs, xs[1:]):
                at += integral(f, u, v)
                ys.append(at)
            powers = sorted({int(w) for z, w in enumerate(words[:-1]) if words[z + 1] == "^" and w.isdigit()})[:1]
            more = [lambda x: x ** -2, mp.sqrt, lambda x: x * mp.log(x), mp.atan, lambda x: mp.log(1 + x)] + [lambda x, v=v, u=u: x ** (p[v] + u) for v in powers for u in (0, 1)]
        else:                                                    # from a = p[s]: the time that it takes to come to y is 1 / rate added up
            a, X = p[s], np.tile([float(v) for v in p], (16, 1))
            X[:, -1] = np.linspace(0.3, 3.5, 16)
            Y = law.values(X)
            if not np.isfinite(Y).all() or np.ptp(Y) < 1e-3:
                return kind, k, "always the same, or no values"
            ys = [mp.mpf(float(Y[0])) + (mp.mpf(float(Y[-1])) - mp.mpf(float(Y[0]))) * z / (PLACES - 1) for z in range(PLACES)]
            g, slope = (lambda q: 1 / f(q)), (f(a + mp.mpf(10) ** -40) - f(a)) * mp.mpf(10) ** 40
            slope = (f(a * 2) - f(a)) / a if abs(f(a * 3) - 2 * f(a * 2) + f(a)) < mp.mpf(10) ** -100 else slope               # exact, if the rate is a line
            at = integral(g, a, ys[0])
            xs = [at]
            for u, v in zip(ys, ys[1:]):
                at += integral(g, u, v)
                xs.append(at)
            more = [mp.atan, lambda x: mp.log(1 + x), lambda x: mp.exp(-x), lambda x: mp.exp(-slope * x), lambda x: mp.exp(slope * x)]
        if max(ys) - min(ys) < 1e-20:
            return kind, k, "always the same, or no values"
        first = [[h(x) * y ** b for x, y in zip(xs, ys)] for h in EIGHT for b in range(6)]
        second = [[h(x) * g(y) for x, y in zip(xs, ys)] for h in EIGHT + more for g in OF_Q]
        return kind, k, [round(remains(first), 1), round(remains(second), 1), len(second)]
    except (ZeroDivisionError, ValueError, TypeError, OverflowError) as e:
        return kind, k, repr(e)[:80]


if __name__ == "__main__":
    t0, of = time.time(), drawn(enter(), 150)
    kinds = sys.argv[2].split(",") if len(sys.argv) > 2 else ["total: area", "course: curve", "total: sum", "total: logs", "course: line"]
    jobs = [(kind, int(k), z) for kind in kinds for z, (k, _) in enumerate(of[kind][:150 if kind in ("total: area", "course: curve") else 12])]
    out = {kind: {} for kind in kinds}
    with C.mp.get_context("fork").Pool(C.cores()) as pool:
        for kind, k, r in pool.imap_unordered(one, jobs, chunksize=1):
            out[kind][k] = r
    rows = []
    for kind, v in out.items():
        good = [r for r in v.values() if isinstance(r, list)]
        rows.append({"kind": kind, "questions": len(v), "worked out": len(good), "a relation in the first": sum(r[0] < NOTHING for r in good), "in the second": sum(r[1] < NOTHING for r in good),
                     "the least that is left where there is none": [min([r[z] for r in good if r[z] >= NOTHING], default=None) for z in (0, 1)], "seconds": round(time.time() - t0)})
        say(**rows[-1])
    json.dump({"digits": DIGITS, "places": PLACES, "kinds": rows, "questions": out}, open(sys.argv[1], "w"), indent=0)
