"""Packs the outputs of a run for the repository: ``python -m rsi11.pack FROM TO``. The same outputs give the same files."""
from __future__ import annotations

import gzip
import sys
from pathlib import Path


def main():
    source, target = Path(sys.argv[1]), Path(sys.argv[2])
    for f in sorted(source.rglob("*.json")):
        name = next((p for p in f.parts if p.startswith("seed_")), "")
        out = target / name / (f.name + ".gz")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(gzip.compress(f.read_bytes(), 9, mtime=0))


if __name__ == "__main__":
    main()
