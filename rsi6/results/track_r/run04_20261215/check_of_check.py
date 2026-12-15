"""Track R, run 4: a check of the check. The longest test proof of one collected output, altered two ways (its last
step dropped; its steps reversed), must be refused by both Metamath checkers, and the proof as found accepted.

    python -I rsi6/results/track_r/run04_20261215/check_of_check.py OUTPUT
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))
from rsi6.experiments import independent_check as IC  # noqa: E402
from rsi6.experiments.pred_sections import dev_text  # noqa: E402
from rsi6.improver import panels  # noqa: E402
from rsi6.improver.check import load  # noqa: E402
from rsi6.kernel.metamath import Database, Rejected  # noqa: E402


def verdicts(kernel, second, label, proof):
    out = []
    try:
        out.append("accepted" if kernel.verify(label, proof) else "refused")
    except Rejected:
        out.append("refused")
    try:
        second.verify(label, proof)
        out.append("accepted")
    except IC.Refused:
        out.append("refused")
    return out


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    rec = load(sys.argv[1])
    label, proof = max(rec["test"]["proofs"].items(), key=lambda kv: (len(kv[1]), kv[0]))
    kernel, second = Database.read(dev_text(panels.setmm_text())), IC.Database()
    for name, p in (("as found", proof), ("last step dropped", proof[:-1]), ("steps reversed", proof[::-1])):
        print(f"{label} ({len(p)} steps), {name}: kernel {verdicts(kernel, second, label, p)[0]}, independent "
              f"{verdicts(kernel, second, label, p)[1]}")
