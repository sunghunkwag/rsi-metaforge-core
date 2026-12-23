"""The registered claims once more, without the reader and without its statistics:  RSI13_REGISTERED=1 python -m rsi13.recheck DIR [OUT.json]

1. Every deciding test is counted again from the raw files, with other code.
2. The minds of the open chains are read back from their files, with all that they remember, and examined again on one sealed part: do they find out the same quantities with the same number of units? (DIR is a whole run, with its minds.)
3. What the last mind of every open chain says is taken as plain text, worked out by NumPy at 400 new points, and compared with the published formula, also taken as plain text.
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

from rsi13 import chain as C, engine as N, world as W
from rsi13.run import load_mind, panel

ONE = {"neg": np.negative, "exp": np.exp, "ln": np.log, "sqrt": np.sqrt, "sin": np.sin, "cos": np.cos, "tan": np.tan, "tanh": np.tanh, "abs": np.abs, "asin": np.arcsin, "acos": np.arccos, "inv": np.reciprocal, "sq": np.square}
TWO = {"+": np.add, "-": np.subtract, "*": np.multiply, "/": np.divide, "^": np.power}


def read(p: Path):
    with gzip.open(p, "rt") as f:
        return json.load(f)


def paired(a: str, b: str) -> float:
    """Twice the chance of so many heads or more among the quantities that only one side found out."""
    x, y = sum(i == "1" != j for i, j in zip(a, b)), sum(j == "1" != i for i, j in zip(a, b))
    return min(1.0, float(Fraction(2 * sum(math.comb(x + y, k) for k in range(max(x, y), x + y + 1)), 2 ** (x + y))))


def shares(k: int, n: int, l: int, m: int) -> float:
    """Twice the smaller chance: that at least k, or that at most k, of the k + l hits lie among the first n of n + m, all orders alike."""
    of = lambda i: math.comb(n, i) * math.comb(m, k + l - i) if 0 <= i <= n and 0 <= k + l - i <= m else 0
    return min(1.0, float(Fraction(2 * min(sum(map(of, range(k, k + l + 1))), sum(map(of, range(0, k + 1)))), math.comb(n + m, k + l))))


def signs(d: list) -> float:
    """The chance that ones and twos with signs by lot add up to a sum at least as far from 0 as ``d`` does."""
    a, b, far = sum(abs(x) == 1 for x in d), sum(abs(x) == 2 for x in d), abs(sum(d))
    hit = sum(math.comb(a, i) * math.comb(b, j) for i in range(a + 1) for j in range(b + 1) if abs(2 * i - a + 2 * (2 * j - b)) >= far) if a * b < 40_000 else None
    if hit is None:                                              # for each number of twos with a plus, all ones at once
        up, run = [0], 0
        for i in range(a + 1):
            run += math.comb(a, i)
            up.append(run)                                       # up[i]: ways with fewer than i ones with a plus
        hit = 0
        for j in range(b + 1):
            t = 2 * (2 * j - b)
            low, high = (a - t - far) // 2, -((-(a - t + far)) // 2)      # 2i - a + t <= -far, or >= far
            low, high = max(-1, min(a, low)), min(a + 1, max(0, high))
            hit += math.comb(b, j) * (up[a + 1] if low >= high else up[low + 1] + up[a + 1] - up[high])
    return min(1.0, float(Fraction(hit, 2 ** (a + b))))


def together(rows: dict, mind: str, plan: dict, note: str = "") -> str | None:
    """One line of right and wrong over all parts of the first panel."""
    parts = [[r for (m, p, u, s, n), r in rows.items() if m == mind and p == part and s == 99 and n == note and (note or u == plan["purse"])] for part in plan["S1"]]
    return "".join(p[0] for p in parts) if all(parts) else None


def exams(d: Path, kind: str, seed: int) -> dict:
    return {(e["mind"], e["part"], e["purse"], e["seed"], e["note"]): e["right"] for e in read(d / f"exams_{kind}_{seed}.json.gz")["exams"]}


def count(d: Path) -> dict:
    out = {}
    for f in sorted(d.glob("chain_open_*.json.gz")):
        c = read(f)
        s, plan, rows = c["seed"], c["plan"], exams(d, "open", c["seed"])
        for g in plan["rounds"]:
            ones, hits = lambda t: t["judged"]["right"].count("1"), {}
            bar = max(statistics.median(ones(t) for t in c["levels"][g]["tries"] if t["own"]), c["levels"][g]["parent"]["right"].count("1") + plan["judge"] / 100)
            for arm in ("new", "old", "more"):
                t = [ones(r) for r in read(d / f"arm_open_{s}_{g}_{arm}.json.gz")["tries"]]
                hits[arm] = (sum(x >= bar for x in t), len(t))
            out[f"{s} R2 {g} before"], out[f"{s} R2 {g} more"] = shares(*hits["new"], *hits["old"]), shares(*hits["new"], *hits["more"])
            own = together(rows, str(g + 1), plan)
            for who, other in (("before", str(g)), ("once", f"once{g + 1}")):
                out[f"{s} R1 {g + 1} {who}"] = paired(own, together(rows, other, plan, f"matched to the time of {g + 1}") or together(rows, other, plan))
        if (d / f"exams_closed_{s}.json.gz").exists():
            G = str(len(plan["units"]))
            mine = {"open": together(rows, G, plan), "closed": together(exams(d, "closed", s), G, plan)}
            out[f"{s} open 0 closed"] = paired(mine["open"], mine["closed"])
            if (d / f"exams_open-small_{s}.json.gz").exists() and (d / f"exams_closed-small_{s}.json.gz").exists():
                small = {k: together(exams(d, f"{k}-small", s), G, plan) for k in mine}
                out[f"{s} world 0 open"] = paired(mine["open"], small["open"])
                out[f"{s} world 0 more"] = signs([(a == "1") - (b == "1") - (e == "1") + (f == "1") for a, b, e, f in zip(mine["open"], small["open"], mine["closed"], small["closed"])])
    return out


def nulls(d: Path, tests: int) -> dict:
    """How often each gate passes what is no improvement, counted without the reader: hits and cases. A gate is void if one of the two is above a tenth."""
    out, void = {}, []
    for f in sorted(d.glob("chain_open_*.json.gz")):
        c = read(f)
        s, plan, rows = c["seed"], c["plan"], read(d / f"exams_open_{c['seed']}.json.gz")["exams"]
        at, count_at = 0.05 / (plan.get("earlier", 121) + tests), plan.get("nulls count at", {})
        def line(mind, seed, note):
            return "".join(next(e["right"] for e in rows if (e["mind"], e["part"], e["seed"], e["note"], e["purse"]) == (mind, p, seed, note, plan["purse"])) for p in plan["S1"])
        def put(name, better, p):
            k, n = out.get(name, (0, 0))
            out[name] = (k + (better and p <= at), n + 1)
        for g in range(1, len(plan["units"]) + 1):
            if g in count_at.get("R1", [g]):
                for name, a, b in (("R1, itself under another seed", line(str(g), 98, "itself under another seed"), line(str(g), 99, "")),
                                   ("R1, a change by lot", line(f"by lot {g}", 99, "the mind before after as large a change by lot"), line(str(g - 1), 99, ""))):
                    put(name, 100 * (a.count("1") - b.count("1")) >= len(a), paired(a, b))
        for g in plan.get("null_levels", plan["arm_levels"]):
            if g in count_at.get("R2", [g]):
                ones, hits = lambda t: t["judged"]["right"].count("1"), {}
                bar = max(statistics.median(ones(t) for t in c["levels"][g]["tries"] if t["own"]), c["levels"][g]["parent"]["right"].count("1") + plan["judge"] / 100)
                for arm in ("new", "old", "again", "by lot"):
                    t = [ones(r) for r in read(d / f"arm_open_{s}_{g}_{arm.replace(' ', '-')}.json.gz")["tries"]]
                    hits[arm] = (sum(x >= bar for x in t), len(t))
                for name, a, b in (("R2, other seeds", "again", "new"), ("R2, a change by lot", "by lot", "old")):
                    put(name, hits[a][0] * hits[b][1] > hits[b][0] * hits[a][1], shares(*hits[a], *hits[b]))
    for name, (k, n) in out.items():
        if 10 * k > n and name[:2] not in void:
            void.append(name[:2])
    return {**{k: list(v) for k, v in out.items()}, "void": sorted(void)}


def again(d: Path) -> dict:
    out = {}
    for f in sorted(d.glob("chain_open_*.json.gz")):
        c = read(f)
        s, plan, n, same, units = c["seed"], c["plan"], 0, 0, 0
        part, old = plan["S1"][0], read(d / f"exams_open_{s}.json.gz")["exams"]
        pool, which = panel(plan, part)
        for g in range(1, len(plan["units"]) + 1):
            was = next(e for e in old if e["mind"] == str(g) and e["part"] == part and e["purse"] == plan["purse"] and e["seed"] == 99 and not e["note"])
            e = C.exam(load_mind(d, f"open_{s}_{g}")[0], pool, which, plan["purse"])
            n += len(e)
            same += sum(("1" if r == 1 else "2" if r == -1 else "0") == w for r, w in zip(e[:, 0], was["right"]))
            units += int((e[:, 1] == np.array(was["units"])).sum())
        out[str(s)] = {"of": n, "the same outcome": same, "the same units": units}
        print("again", s, out[str(s)], flush=True)
    return out


SAY = [None, "#1.0", "#2.0", "#" + repr(math.pi), "neg", "inv", "sq", "sqrt", "exp", "ln", "sin", "cos", "tanh", "asin", "+", "-", "*", "/"]


def value(t: tuple, X: np.ndarray, had: dict) -> np.ndarray:
    """An answer, worked out without the core. Parts that it says more than once are worked out once."""
    todo = [t]
    while todo:
        u = todo[-1]
        if id(u) in had:
            todo.pop()
            continue
        kids = [u[3]] if u[0] == "line" else [] if u[0] in ("x", "number") else list(u[1:])
        left = [k for k in kids if id(k) not in had]
        if left:
            todo += left
            continue
        z = [had[id(k)] for k in kids]
        w = SAY[u[0]] if isinstance(u[0], int) else None
        had[id(u)] = X[:, u[1]] if u[0] == "x" else np.full(len(X), u[1]) if u[0] == "number" else u[1] * z[0] + u[2] if u[0] == "line" else np.full(len(X), float(w[1:])) if w[0] == "#" else TWO[w](*z) if w in TWO else ONE[w](*z)
        todo.pop()
    return had[id(t)]


def formula(text: str, X: np.ndarray) -> np.ndarray:
    st = []
    for w in text.split():
        if w[0] == "#":
            st.append(np.full(len(X), float(w[1:])))
        elif w in ONE:
            st.append(ONE[w](st.pop()))
        elif w in TWO:
            b, a = st.pop(), st.pop()
            st.append(TWO[w](a, b))
        else:
            st.append(X[:, int(w)])
    return st[0]


def texts(d: Path, points: int = 400) -> dict:
    """``as said``: the answer is right to one part in 100,000 at nearly all points where the published formula has a value. Answers that the examiner had found wrong are only counted."""
    out, rng = {}, np.random.default_rng(12345)
    for f in sorted(d.glob("chain_open_*.json.gz")):
        c = read(f)
        s, plan = c["seed"], c["plan"]
        row, mind = {"answers": 0, "as said": 0, "with a form that was known": 0, "wrong already for the examiner": 0, "not": []}, load_mind(d, f"open_{s}_{len(plan['units'])}")[0]
        pool, which = panel(plan, plan["S2"][0])
        for k in which:
            r = N.inquire(W.law(pool, int(k)), mind, plan["purse"], 99 * 100003 + int(k), text=True, record=True, most={"wholes": 0})
            if r["right"] != 1:
                row["wrong already for the examiner"] += r["right"] == -1
                continue
            q = W.rows(pool)[int(k)]
            X = rng.uniform(0.5, 3.0, (points, q["d"]))
            with np.errstate(all="ignore"):
                y, v = formula(q["text"], X), value(r["answer"], X, {})
                ok = np.isfinite(y)
                off = np.abs(v[ok] - y[ok]) / np.maximum(np.abs(y[ok]), np.median(np.abs(y[ok])) or 1.0)
            row["answers"] += 1
            row["with a form that was known"] += len(r["recalled"]) > 0
            good = bool(np.quantile(off, 0.95) < 1e-5)
            row["as said"] += good
            if not good:
                row["not"].append([pool, int(k), float(np.median(off)), float(np.quantile(off, 0.95))])
        out[str(s)] = row
        print("texts", s, {k: v if k != "not" else v[:5] for k, v in row.items()}, flush=True)
    return out


def main() -> None:
    sys.setrecursionlimit(20_000)
    d = Path(sys.argv[1])
    tests = count(d)
    out = {"tests": tests, "nulls": nulls(d, len(tests))}
    print("nulls, hits and cases:", out["nulls"])
    if (d / "reading.json").exists():
        was, off = json.loads((d / "reading.json").read_text()), {}
        for k, p in tests.items():
            s, gate, g, name = k.split()
            q = was["by world"][s]["S1"][name]["p"] if gate == "world" else was["against closed"][s]["S1"][f"{was['plan']['purse']:.0e}"]["p"] if gate == "open" else (was["chains"][s][gate][g]["S1"] if gate == "R1" else was["chains"][s][gate][g])[name]["p"]
            if abs(p - q) > 1e-9 * max(p, q) + 1e-300:
                off[k] = [p, q]
        out["not the same as in the reading"] = off
        print(len(tests), "tests counted again;", len(off), "differ")
    if (d / "minds").exists():
        out["again"], out["texts"] = again(d), texts(d)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
