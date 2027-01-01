"""Three small checks behind the step by hand.

python -m rsi14.byhand.checks degrees OUT.json      of what degree is the polynomial whose root a level of "level: root" is? (numbers put in for all other variables)
python -m rsi14.byhand.checks error OUT.json        how far off is the value that the world gives for a level? Against the same root worked out to 40 digits
python -m rsi14.byhand.checks speed CHAIN OUT.json  units a second of one core, on tries of acts
"""
import collections
import ctypes
import json
import random
import sys
import time

import numpy as np

from rsi14.byhand.common import W, enter, mind_of, say
from rsi14.byhand.shut_vessel import drawn
from rsi14.engine import lib


def run(text, val, power, exp, log, number):
    """A formula in reverse order, in whatever numbers."""
    st = []
    for a in text:
        if a in "+-*/^":
            y, x = st.pop(), st.pop()
            st.append(x + y if a == "+" else x - y if a == "-" else x * y if a == "*" else x / y if a == "/" else power(x, y))
        elif a in ("neg", "exp", "ln", "log"):
            x = st.pop()
            st.append(-x if a == "neg" else exp(x) if a == "exp" else log(x))
        else:
            st.append(number(a[1:]) if a[0] == "#" else val(int(a)))
    return st[0]


def degrees(out: str) -> None:
    import sympy as sp
    w, Q, rng, rows = enter(), sp.Symbol("Q"), random.Random(5), []
    for k, _ in drawn(w, 150)["level: root"]:
        row, known = w["rows"][k], {}
        e = run(row["text"].split(), lambda i: Q if i == row["solve"][0] else known.setdefault(i, sp.Rational(rng.randint(3, 40), rng.randint(7, 17))), lambda x, y: x ** sp.nsimplify(y), sp.exp, sp.log, lambda s: sp.nsimplify(float(s)))
        p = sp.Poly(sp.expand(sp.numer(sp.together(e))), Q)
        rows.append({"question": int(k), "degree": p.degree(), "terms": len(p.terms())})
    c = collections.Counter(r["degree"] for r in rows)
    say(questions=len(rows), degrees={str(d): c[d] for d in sorted(c)})
    json.dump(rows, open(out, "w"), indent=0)


def error(out: str) -> None:
    import mpmath as mp
    mp.mp.dps = 40
    w, rng, off, P = enter(), np.random.default_rng(3), [], ctypes.POINTER(ctypes.c_double)
    for k, _ in drawn(w, 150)["level: root"][:60]:
        law, row = W.law("curated", int(k)), w["rows"][k]
        lo, hi, d, s = np.array(law.low), np.array(law.high), law.d, row["solve"][0]
        x, y = np.ascontiguousarray(lo[:, None] + (hi - lo)[:, None] * rng.random((d, 16))), np.zeros(16)
        lib().world_values(ctypes.byref(law.c), x.ctypes.data_as(P), y.ctypes.data_as(P))
        for r in range(0, 16, 5):
            if np.isfinite(y[r]):
                z = mp.findroot(lambda q: run(row["text"].split(), lambda i: q if i == s else mp.mpf(float(x[i, r])), lambda a, b: a ** b, mp.exp, mp.log, mp.mpf), mp.mpf(float(y[r])))
                off.append(abs(float((mp.mpf(float(y[r])) - z) / z)))
    off = np.sort(off)
    row = {"values": len(off), **{n: float(f"{off[min(len(off) - 1, int(q * len(off)))]:.2g}") for n, q in (("middle", 0.5), ("nine in ten below", 0.9), ("worst", 1))}}
    say(**row)
    json.dump(row, open(out, "w"), indent=0)


def speed(chain: str, out: str) -> None:
    from rsi14.byhand import price as R, programs as P
    enter()
    Ls, rng, rows = R.lists(P.Language(), 145, 3_000_000), np.random.default_rng(5), []
    R._G.update(lists=Ls, mind=mind_of(chain)[0], vars={})
    for kind in ("level", "total", "course"):
        for k in R.questions_of(kind)[:2]:
            R._G["vars"][k], t, u = R.variables(k), time.process_time(), 0
            for way, n in {"lim": 60, "until": 40, "for": 6, "from": 4}.items():
                u += sum(x[1] for x in R._acts((way, np.sort(rng.permutation(len(Ls[way][1]))[:max(1, n // (6 if kind == "course" else 1))]), k, 1))[1])
            t = time.process_time() - t
            rows.append({"kind": kind, "question": int(k), "units": int(u), "seconds": round(t, 1), "units a second": float(f"{u / t:.3g}")})
            say(**rows[-1])
    json.dump(rows, open(out, "w"), indent=0)


if __name__ == "__main__":
    {"degrees": degrees, "error": error, "speed": speed}[sys.argv[1]](*sys.argv[2:])
