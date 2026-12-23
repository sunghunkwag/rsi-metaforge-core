"""The registered claims once more, without the reader and without its statistics:  RSI12_REGISTERED=1 python -m rsi12.recheck DIR [OUT.json]

1. Every deciding test is counted again from the raw files, with other code.
2. The minds are read back from their files and examined again on the first panel of every level: do they find out the same quantities with the same number of units?
3. What the minds of the last round say is taken as plain text, worked out by Python at new points, and compared with the published formula, also as plain text.
"""
from __future__ import annotations

import gzip
import json
import math
import statistics
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

from rsi12 import chain as C, engine as N, world as W
from rsi12.beside import infix
from rsi12.run import load_mind, name, panel

NAMES = {k: getattr(np, k) for k in ("exp", "log", "sqrt", "sin", "cos", "tan", "tanh", "abs", "arcsin", "arccos")} | {"ln": np.log, "asin": np.arcsin, "acos": np.arccos, "pi": np.pi}


def read(p: Path):
    with gzip.open(p, "rt") as f:
        return json.load(f)


def paired(a: str, b: str) -> tuple:
    """Points ahead, and twice the chance of so many heads or more among the quantities that only one side found out."""
    x, y = sum(i == "1" != j for i, j in zip(a, b)), sum(j == "1" != i for i, j in zip(a, b))
    return 100 * (a.count("1") - b.count("1")) / len(a), min(1.0, float(Fraction(2 * sum(math.comb(x + y, k) for k in range(max(x, y), x + y + 1)), 2 ** (x + y))))


def shares(k: int, n: int, l: int, m: int) -> float:
    """Twice the smaller chance: that at least k, or that at most k, of the k + l hits lie among the first n of n + m, all orders alike."""
    of = lambda i: math.comb(n, i) * math.comb(m, k + l - i) if 0 <= i <= n and 0 <= k + l - i <= m else 0
    return min(1.0, float(Fraction(2 * min(sum(map(of, range(k, k + l + 1))), sum(map(of, range(0, k + 1)))), math.comb(n + m, k + l))))


def count(d: Path) -> dict:
    out = {}
    for f in sorted(d.glob("chain_*.json.gz")):
        c = read(f)
        s, plan = c["seed"], c["plan"]
        ex = read(d / f"exams_{s}.json.gz")["exams"]
        for g in range(1, len(plan["units"]) + 1):
            if g in plan["rounds"]:
                ones, hits = lambda t: t["judged"]["right"].count("1"), {}
                bar = max(statistics.median(ones(t) for t in c["levels"][g]["tries"] if t["own"]), c["levels"][g]["parent"]["right"].count("1") + plan["judge"] / 100)
                for arm in ("new", "old", "more"):
                    t = [ones(r) for r in read(d / f"arm_{s}_{g}_{arm}.json.gz")["tries"]]
                    hits[arm] = (sum(x >= bar for x in t), len(t))
                out[f"{s} R2 {g} before"], out[f"{s} R2 {g} more"] = shares(*hits["new"], *hits["old"]), shares(*hits["new"], *hits["more"])
            if g - 1 in plan["rounds"]:
                rows = {(e["mind"], e["purse"], e["note"]): e["right"] for e in ex if e["part"] == name(plan["panels"][g - 1][0]) and e["seed"] == 99}
                own = rows[str(g), plan["purse"], ""]
                for who, other in (("before", str(g - 1)), ("once", f"once{g}")):
                    more = [v for (m, _, note), v in rows.items() if m == other and note == f"matched to the time of {g}"]
                    out[f"{s} R1 {g} {who}"] = paired(own, more[0] if more else rows[other, plan["purse"], ""])[1]
    return out


def again(d: Path) -> dict:
    out = {}
    for f in sorted(d.glob("chain_*.json.gz")):
        c = read(f)
        s, plan, n, same, units = c["seed"], c["plan"], 0, 0, 0
        ex = read(d / f"exams_{s}.json.gz")["exams"]
        for g in (g + 1 for g in plan["rounds"]):
            part = plan["panels"][g - 1][0]
            was = next(e for e in ex if e["mind"] == str(g) and e["part"] == name(part) and e["purse"] == plan["purse"] and e["seed"] == 99 and not e["note"])
            pool, which = panel(plan, part)
            e = C.exam(load_mind(d, f"{s}_{g}"), pool, which, plan["purse"])
            n += len(e)
            same += sum(("1" if r == 1 else "2" if r == -1 else "0") == w for r, w in zip(e[:, 0], was["right"]))
            units += int((e[:, 1] == np.array(was["units"])).sum())
        out[str(s)] = {"of": n, "the same outcome": same, "the same units": units}
        print("again", s, out[str(s)], flush=True)
    return out


FORM = ["", "1", "2", "pi", "(-{0})", "(1/{0})", "({0}**2)", "sqrt({0})", "exp({0})", "log({0})", "sin({0})", "cos({0})", "tanh({0})", "arcsin({0})", "({0}+{1})", "({0}-{1})", "({0}*{1})", "({0}/{1})"]


def plain(t: tuple) -> str:
    """An answer as Python reads it, with all digits of its numbers."""
    if t[0] == "x":
        return f"x{t[1]}"
    if t[0] == "number":
        return f"({t[1]!r})"
    return f"({t[1]!r}*{plain(t[3])}+({t[2]!r}))" if t[0] == "line" else FORM[t[0]].format(*map(plain, t[1:]))


def texts(d: Path, points: int = 400) -> dict:
    """``as said``: the answer is right to one part in 100,000 at nearly all points where the published formula has a value. Answers that the examiner had found wrong are only counted."""
    out, rng = {}, np.random.default_rng(12345)
    for f in sorted(d.glob("chain_*.json.gz")):
        c = read(f)
        s, plan = c["seed"], c["plan"]
        G, row = plan["rounds"][-1] + 1, {"answers": 0, "as said": 0, "wrong already for the examiner": 0, "not": []}
        mind = load_mind(d, f"{s}_{G}")
        pool, which = panel(plan, plan["panels"][G - 1][0])
        for k in which:
            r = N.inquire(W.law(pool, int(k)), mind, plan["purse"], 99 * 100003 + int(k), text=True)
            if r["right"] != 1:
                row["wrong already for the examiner"] += r["right"] == -1
                continue
            q = W.rows(pool)[int(k)]
            X = rng.uniform(0.5, 3.0, (points, q["d"]))
            at = {f"x{j}": X[:, j] for j in range(q["d"])}
            with np.errstate(all="ignore"):
                y = np.broadcast_to(eval(infix(q["text"]), {"__builtins__": {}, **NAMES}, at), points)
                v = np.broadcast_to(eval(plain(r["answer"]), {"__builtins__": {}, **NAMES}, at), points)
                ok = np.isfinite(y)
                off = np.abs(v[ok] - y[ok]) / np.maximum(np.abs(y[ok]), np.median(np.abs(y[ok])) or 1.0)
            row["answers"] += 1
            good = bool(np.quantile(off, 0.95) < 1e-5)
            row["as said"] += good
            if not good:
                row["not"].append([pool, int(k), float(np.median(off)), float(np.quantile(off, 0.95))])
        out[str(s)] = row
        print("texts", s, {k: v if k != "not" else v[:5] for k, v in row.items()}, flush=True)
    return out


def main() -> None:
    d = Path(sys.argv[1])
    tests = count(d)
    out = {"tests": tests}
    if (d / "reading.json").exists():
        was, off = json.loads((d / "reading.json").read_text()), {}
        for k, p in tests.items():
            s, gate, g, name = k.split()
            r = was["chains"][s][gate][g]
            q = (r["S1"] if gate == "R1" else r)[name]["p"]
            if abs(p - q) > 1e-9 * max(p, q) + 1e-300:
                off[k] = [p, q]
        out["not the same as in the reading"] = off
        print(len(tests), "tests counted again;", len(off), "differ")
    out["again"], out["texts"] = again(d), texts(d)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
