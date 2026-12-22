"""Writes ``laws.json``: published collections of equations, as formulas over named variables with their ranges.

    python -m rsi11.data.build PMLB_CHECKOUT DSO_CHECKOUT BIOMODELS_CHECKOUT

* ``biology``: the rate laws of the curated models of BioModels (``rsi11/data/biology.py`` says how they are read).
* ``physics``: the AI Feynman data base (Udrescu and Tegmark 2019), formulas and ranges as written in the metadata of the Penn
  Machine Learning Benchmarks (``datasets/feynman_*/metadata.yaml``).
* ``dynamics``: the Strogatz equations (La Cava et al. 2016), from the same place (``datasets/strogatz_*``).
* ``formulas``: the regression benchmarks gathered by Petersen et al. (``dso/task/regression/benchmarks.csv``).

Nothing is chosen by hand: an equation is left out only if it cannot be sampled (the reason is recorded). The half a law
belongs to (``open`` or ``sealed``) follows from a hash of its collection and name.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from pathlib import Path

from rsi11.data import biology

HERE = Path(__file__).resolve().parent


def half(collection: str, name: str) -> str:
    return "sealed" if hashlib.sha256(f"rsi11/{collection}/{name}".encode()).digest()[0] & 1 else "open"


def pmlb(root: Path, prefix: str, collection: str) -> list:
    out = []
    for f in sorted((root / "datasets").glob(f"{prefix}_*/metadata.yaml")):
        text, name = f.read_text(), f.parent.name
        body = text.split("description:", 1)[1].split("source:", 1)[0]
        lines = [re.sub(r"\s+", " ", x).strip() for x in body.split("\n")]
        ranges = {}
        for x in lines:
            m = re.fullmatch(r"([A-Za-z_]\w*) in \[\s*([-\d.eE+]+)\s*,\s*([-\d.eE+]+)\s*\]", x)
            if m:
                ranges[m[1]] = [float(m[2]), float(m[3])]
        eqs = [x for x in lines if re.match(r"[A-Za-z_]\w*'? ?= ?\S", x) and " in [" not in x]
        out.append({"collection": collection, "name": name, "lines": eqs, "ranges": ranges})
    return out


def dso(root: Path) -> list:
    out = []
    with open(root / "dso/dso/task/regression/benchmarks.csv", newline="") as fh:
        for row in csv.DictReader(fh):
            spec = json.loads(row["train_spec"]) if row["train_spec"] else {}
            n = int(row["variables"])
            ranges = {}
            for j in range(1, n + 1):
                s = spec.get(f"x{j}", spec.get("all"))
                if s:
                    lo, hi = next(iter(s.values()))[:2]
                    ranges[f"x{j}"] = [float(lo), float(hi)]
            out.append({"collection": "formulas", "name": row["name"], "lines": ["y = " + row["expression"]], "ranges": ranges})
    return out


def main():
    root_pmlb, root_dso, root_bio = map(Path, sys.argv[1:4])
    laws = pmlb(root_pmlb, "feynman", "physics") + pmlb(root_pmlb, "strogatz", "dynamics") + dso(root_dso) + biology.read(root_bio)
    for law in laws:
        law["half"] = half(law["collection"], law["name"])
    (HERE / "laws.json").write_text(json.dumps(laws, indent=0, sort_keys=True) + "\n")
    from collections import Counter
    print(Counter((x["collection"], x["half"]) for x in laws))


if __name__ == "__main__":
    main()
