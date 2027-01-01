"""How much of every kind does a rested chain find with the usual units, with ten and with a hundred times as many?  python -m rsi14.byhand.kinds KINDS.json SHUT.json [SHUT.json ..]

KINDS.json: of byhand/closed.py; SHUT.json: of byhand/shut.py. Levels by kind; quantities with a formula by whether an absolute value in them is of something that takes both signs.
"""
import collections
import json
import lzma
import sys

import numpy as np

from rsi14.byhand.common import world

OPS = {"exp": np.exp, "ln": np.log, "sqrt": np.sqrt, "sin": np.sin, "cos": np.cos, "tan": np.tan, "tanh": np.tanh, "asin": np.arcsin, "acos": np.arccos}


def load(f: str):
    """A .json or .json.xz file."""
    return json.loads((lzma.open if f.endswith(".xz") else open)(f, "rb").read())


def one_of(a: str, b: str) -> str:
    """Of two draws: what both say; if one failed, the other; if they differ, the harder one."""
    good = [v for v in (a, b) if v in ("1", "2", "power", "3+", "odd")]
    return max(good, key=["1", "2", "power", "3+", "odd"].index) if good else "unsorted"


def both_signs(q: dict, n: int = 400) -> bool:
    X, st, both = np.random.default_rng(5).uniform(q.get("low", .5), q.get("high", 3.), (n, q["d"])), [], False
    with np.errstate(all="ignore"):
        for t in q["text"].split():
            if t in "+-*/^":
                b, a = st.pop(), st.pop()
                st.append(a + b if t == "+" else a - b if t == "-" else a * b if t == "*" else np.divide(a, b) if t == "/" else np.power(a, b))
            elif t == "neg":
                st.append(-st.pop())
            elif t == "abs":
                a = np.broadcast_to(st.pop(), (n,))
                both |= bool((a > 1e-12).any() and (a < -1e-12).any())
                st.append(np.abs(a))
            else:
                st.append(OPS[t](st.pop()) if t in OPS else float(t[1:]) if t[0] == "#" else X[:, int(t)])
    return both


def kind_of(w: dict, K: list, k: int) -> str:
    base = len(w["rows"]) - len(K)
    if k >= base:
        return "level: " + {"1": "a straight line", "2": "quadratic", "power": "pure power", "3+": "polynomial of degree 3 or more", "odd": "other powers, exp, ln"}.get(one_of(*K[k - base]), "unsorted")
    q = w["rows"][k]
    return "formula with |..| of both signs" if " abs" in q["text"] and both_signs(q) else "formula"


if __name__ == "__main__":
    w, K = world(), load(sys.argv[1])
    runs = {f: {int(k): v for k, v in load(f).items()} for f in sys.argv[2:]}
    of = collections.defaultdict(list)
    for k in next(iter(runs.values())):
        of[kind_of(w, K, k)].append(k)
    for c, ks in sorted(of.items()):
        for f, r in runs.items():
            share = [round(100 * float(np.mean([r[k][0] == 1 and r[k][2] <= u for k in ks])), 1) for u in (1e5, 1e6, 1e7)]
            print(json.dumps({"kind": c, "chain": f.split("/")[-1].split(".")[0], "questions": len(ks), "models": len({w["rows"][k]["models"][0] for k in ks}), "variables": int(np.median([w["rows"][k]["d"] for k in ks])),
                              "found, % with 1e5, 1e6, 1e7": share, "how many with 1e7": sum(r[k][0] == 1 for k in ks)}))
