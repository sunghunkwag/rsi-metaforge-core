"""How well an author foresees useful lines: it reads the record of another life and is asked for the
last 300 lines of it that were kept. Fewer bits a line: more of its search is already in its habits
(a line of b bits is found, on average, among 2^b lines the author writes).

    python -m rsi10.experiments.foresight --lives DIR --seeds 1 2 ... 16 --out FILE

The other life is that of the arm ``hand`` of the next seed, in which no learner wrote.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from rsi10 import engine as E
from rsi10.experiments.exams import AGES, BY_HAND, load
from rsi10.life import state, text

LAST = 300


def bits_a_line(author, kept, read: int) -> float:
    """``read``: how many of the lines before the last 300 the author has read."""
    learner = E.Learner(author, capacity=1 << 20)
    learner.read(text(kept[:-LAST][-read:]))
    return learner.read(text(kept[-LAST:])) / LAST


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lives", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = []
    for i, s in enumerate(a.seeds):
        kept = load(a.lives, "hand", a.seeds[(i + 1) % len(a.seeds)])["kept"]
        life = load(a.lives, "self", s)
        end = len(life["days"]) - 1
        authors = {f"self {d}": state(life, d)[0] for d in sorted({d for d in AGES if d < end} | {end})}
        authors["by hand"] = BY_HAND
        for name, g in authors.items():
            rows.append({"seed": s, "author": name, "all": bits_a_line(g, kept, len(kept))})
            if name in (f"self {end}", "self 0"):
                rows[-1]["after reading"] = {str(n): bits_a_line(g, kept, n) for n in (30, 100, 300, 1000, 3000)}
    Path(a.out).write_text(json.dumps({"seeds": a.seeds, "lines": LAST, "rows": rows}, indent=1))
    for name in dict.fromkeys(r["author"] for r in rows):
        print(f"{name:10s} {np.mean([r['all'] for r in rows if r['author'] == name]):.2f} bits a line")


if __name__ == "__main__":
    main()
