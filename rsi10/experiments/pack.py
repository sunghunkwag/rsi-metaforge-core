"""Make the records of a run small enough to commit.

    python -m rsi10.experiments.pack --lives DIR --exams DIR --out DIR

Exams are kept whole (``*.json.gz``; ``reading`` reads them as they are). Of the lives, which follow from
their seeds bit for bit and take 60 MB, ``lives.json.gz`` keeps the SHA-256 of every file, the learner after
every sleep that changed it, what every day's waking brought and the sizes of the record.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np


def write(path: Path, d) -> None:
    raw = json.dumps(d, separators=(",", ":")).encode()
    path.write_bytes(gzip.compress(raw, 9, mtime=0))


def life(path: Path) -> dict:
    raw = path.read_bytes()
    d = json.loads(raw)
    out = {"arm": d["arm"], "seed": d["seed"], "sha256": hashlib.sha256(raw).hexdigest(), "days": len(d["days"]) - 1, "learner": {}, "awake": [],
           "kept": [x["kept"] for x in d["days"]], "dropped": [x["dropped"] for x in d["days"]],
           "cpu": round(d["days"][-1]["cpu"], 1), "work": round(d["days"][-1]["work"])}
    before = None
    for x in d["days"]:
        if x["learner"] != before:
            out["learner"][x["day"]] = before = x["learner"]
        if x["day"]:
            out["awake"].append(round(float(np.mean([100 * np.log(a / b) for _, a, b, _, _ in x["wakes"]])), 3))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lives", required=True)
    ap.add_argument("--exams", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    lives = [life(p) for p in sorted(Path(a.lives).glob("life_*.json"))]
    write(out / "lives.json.gz", sorted(lives, key=lambda d: (d["seed"], d["arm"])))
    for p in sorted(Path(a.exams).glob("*.json")):
        write(out / (p.name + ".gz"), json.loads(p.read_text()))
    print(len(lives), "lives;", sum(p.stat().st_size for p in out.glob("*.gz")) / 1e6, "MB")


if __name__ == "__main__":
    main()
