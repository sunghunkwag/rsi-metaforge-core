"""Track R: every proof in a run's records, checked again by both Metamath checkers in a fresh process (fixed
machinery).

The harness checks each proof with the kernel as it is found, in the process where a version of B runs. This check
runs in a process that never loads a version: every proof of every generation and every test in the given records
(``reproduce``, ``screen`` and ``null`` outputs of ``run.py``) is checked by the kernel's checker
(``rsi6/kernel/metamath.py``, on the text the harness read) and by the independently written checker
(``rsi6/experiments/independent_check.py``, on the whole of ``set.mm``). A count rests only on proofs both accept.

    python -m rsi6.improver.check FILE [FILE ...]
"""
from __future__ import annotations

import gzip
import json
import sys

from rsi6.experiments import independent_check as IC
from rsi6.experiments.pred_sections import dev_text
from rsi6.improver import panels
from rsi6.kernel.metamath import Database, Rejected


def load(path: str) -> dict:
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt") as f:
        return json.load(f)


def proofs_in(obj, out=None, where="") -> list:
    """Every (place, label, proof) under a ``proofs`` mapping anywhere in a record."""
    out = [] if out is None else out
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "proofs" and isinstance(v, dict) and all(isinstance(p, list) for p in v.values()):
                out += [(where, label, proof) for label, proof in v.items()]
            elif k != "model_state":
                proofs_in(v, out, f"{where}/{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            proofs_in(v, out, f"{where}[{i}]")
    return out


def check(paths) -> dict:
    kernel = Database.read(dev_text(panels.setmm_text()))
    second = IC.Database()
    report = {}
    for path in paths:
        items = proofs_in(load(path))
        refused = {"kernel": [], "independent": []}
        for where, label, proof in items:
            try:
                if not kernel.verify(label, proof):
                    refused["kernel"].append(f"{where}:{label}")
            except Rejected as e:
                refused["kernel"].append(f"{where}:{label}: {e}")
            try:
                second.verify(label, proof)
            except IC.Refused as e:
                refused["independent"].append(f"{where}:{label}: {e}")
        report[path] = {"proofs": len(items), "refused_kernel": refused["kernel"],
                        "refused_independent": refused["independent"]}
    return report


def main(argv) -> int:
    report = check(argv)
    bad = 0
    for path, r in report.items():
        print(f"{path}: {r['proofs']} proofs; refused by the kernel {len(r['refused_kernel'])}, by the independent "
              f"checker {len(r['refused_independent'])}")
        bad += len(r["refused_kernel"]) + len(r["refused_independent"])
    return 1 if bad else 0


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    sys.exit(main(sys.argv[1:]))
