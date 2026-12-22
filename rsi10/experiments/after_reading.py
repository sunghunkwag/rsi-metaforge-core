"""Comparisons that were not registered, made after the reading from the same records, to find out what
lies behind it. Nothing here is a result of the test; p-values are not corrected.

    python -m rsi10.experiments.after_reading --root rsi10/results/registered --out rsi10/results/registered/after_reading.json

With ``--lives DIR`` (the lives themselves, which the repository does not hold but their seeds give back bit for bit) it
also says how varied the record of each arm is; without it the numbers already in ``--out`` are kept.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

from rsi10.experiments.reading import Awake, tested

PAIRS128 = {
    "the author of day 128 with the record of a hand-written life, against itself with its own record": ("author last", "improver self 128"),
    "the same against hand-written variation with its own record": ("author last", "improver hand 128"),
    "a quarter more computing: birth": ("birth+", "birth"),
    "a quarter more computing: author of birth": ("author birth+", "author birth"),
    "a quarter more computing: the frozen system": ("system frozen 128+", "system frozen 128"),
    "A1 against the control with more computing": ("system self 128", "birth+"),
    "B1 against the control with more computing": ("author last", "author birth+"),
    "C1 against the control with more computing": ("system self 128", "system frozen 128+"),
    "G1 against the control with more computing": ("system self 128", "system fixed 128+"),
}


def variety(lives: Path, seeds: list[int], last: int = 3000) -> dict:
    """The last ``last`` useful lines of a life's record: how many differ, how long they are, the entropy of their distribution."""
    out = {}
    for arm in ("self", "fixed", "frozen", "hand"):
        rows = []
        for s in seeds:
            kept = json.loads((lives / f"life_{arm}_{s}.json").read_text())["kept"][-last:]
            share = np.array(list(Counter(kept).values())) / len(kept)
            rows.append((len(share) / len(kept), float(np.mean([len(x) for x in kept])), float(-(share * np.log2(share)).sum())))
        out[arm] = dict(zip(("share of different lines", "length", "entropy (bits)"), (round(float(v), 3) for v in np.mean(rows, axis=0))))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--lives")
    a = ap.parse_args()
    root = Path(a.root)
    reading = json.loads((root / "reading.json").read_text())
    W, out = Awake(root, reading["seeds"]), {}
    end = str(reading["days"])
    PAIRS = {w.replace("128", end): (x.replace("128", end), y.replace("128", end)) for w, (x, y) in PAIRS128.items()}
    for what, (x, y) in PAIRS.items():
        t = tested(100 * np.log(W.table(y) / W.table(x)), W.kinds)
        out[what] = {"first": x, "second": y, "cpu": float(W.table(x, "cpu").sum() / W.table(y, "cpu").sum()), **t}
        print(f"{what}: {t['advantage']:+.2f}%  kinds {t['kinds_positive']}/{t['n_kinds']} p {t['p_kinds']:.4f}  lives {t['lives_positive']}/{t['n_lives']} p {t['p_lives']:.5f}")
    rows = {}
    for n in ("A1", "B1", "B2", "C1", "G1", "C2", "E1", "E2"):
        v = np.sort(list(reading["readings"][n]["kinds"].values()))
        rows[n] = {"mean": float(v.mean()), "median": float(np.median(v)), "without the three kinds most in favour": float(v[:-3].mean()),
                   "without the kind most against": float(v[1:].mean())}
        print(n, {k: round(x, 2) for k, x in rows[n].items()})
    if a.lives:
        records = variety(Path(a.lives), reading["seeds"])
    else:
        records = json.loads(Path(a.out).read_text()).get("the records of the lives") if Path(a.out).exists() else None
    for arm, v in (records or {}).items():
        print(arm, v)
    Path(a.out).write_text(json.dumps({"comparisons": out, "how the kinds lie": rows, "the records of the lives": records}, indent=1))


if __name__ == "__main__":
    main()
