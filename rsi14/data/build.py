"""The quantities of the CellML models that ``gather`` fetched, without every one that is also in a curated model of BioModels:  python -m rsi14.data.build CELLML.zip OUT.json.xz

The rules are those of rsi12/data/build.py, whose code does the work: 2 to 300 variables, no more than 4,000 symbols, a value at 64 points; of quantities that are the same function one is kept. Only counts are printed."""
from __future__ import annotations

import io
import json
import lzma
import sys
import zipfile
from pathlib import Path

import numpy as np

from rsi12.data import build as B
from rsi14.data import cellml


def main(source: str, out: str) -> None:
    sys.setrecursionlimit(20000)
    np.seterr(all="ignore")
    had = {B.signature_of(q["text"], q["d"]) for q in B.load("curated.json.xz")}
    was, B.quantities = B.quantities, cellml.quantities
    try:
        with zipfile.ZipFile(source) as z:
            names = sorted(n for n in z.namelist() if n != "sources.csv")
            print(len(names), "files,", len({n.split("/")[0] for n in names}), "workspaces")
            rows = B.build(((n.split("/")[0], io.BytesIO(z.read(n))) for n in names), had)
    finally:
        B.quantities = was
    Path(out).write_bytes(lzma.compress(json.dumps(rows, separators=(",", ":")).encode(), preset=6))
    print(out, Path(out).stat().st_size, "bytes")


if __name__ == "__main__":
    main(*sys.argv[1:3])
