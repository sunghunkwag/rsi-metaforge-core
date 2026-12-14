"""Track R, run 2: readings made without any version of B or I running (orchestration, not part of the surface).

* ``nulls DIR``: R1's two null calibrations launched by run 1 (plan ``track-r-p0-calibration``, workflow run
  49178056959), read as recorded and held against the compute rule of the registration (``rsi6/registry/track_r.json``,
  ``gates.R1.compute``): where an opponent's CPU differs from F's by more than 10%, the cheaper arm's units are raised
  until its CPU lies inside the band, and the first run inside it is the one compared. Also used on the two null
  calibrations that draft pull request 82 redid with its repaired procedure (commit 06ad486,
  ``rsi6/results/track_r/mg01_20261214/raw/track-r-mg1-null-*/``), giving ``null_audit_pr82.json``.
* ``development FILE``: the first development comparison of the parallel Track R line (draft pull request 82, commit
  06ad486, ``rsi6/results/track_r/mg03_20261214/raw/track-r-mg3-development-0/development_90f599109240ec73.json.gz``),
  recomputed from its rows with ``rsi6/experiments/paired.py`` and held against R1's decision rule.

Both check every proof the counts rest on again with both Metamath checkers (``rsi6/improver/check.py``).

    python -m rsi6.results.track_r.run02_20261215.audit nulls DIR > null_reading.json
    python -m rsi6.results.track_r.run02_20261215.audit development FILE > development_audit.json
"""
from __future__ import annotations

import glob
import hashlib
import json
import math
import os
import sys

from rsi6.experiments.paired import holm, mcnemar
from rsi6.improver import check

BAND = 0.10


def sha256(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def solved(run: dict) -> list:
    return [x["label"] for x in run["test"]["rows"] if x["proved"]]


def decide(rec: dict) -> dict:
    """R1's decision recomputed from the rows of one output of ``gates.r1``, with each comparison's compute."""
    arms, controls = rec["arms"], rec.get("controls", {})
    items = [x["label"] for x in arms["F"]["test"]["rows"]]
    f_cpu = arms["F"]["cpu_seconds"]
    tests, compute = {}, {}
    for n in ("B0", "QF"):
        ctl = controls.get(n)
        rerun = ctl.get("arm", n) if ctl else None
        a = ctl["run"] if (ctl and rerun == "F") else arms["F"]
        b = ctl["run"] if (ctl and rerun != "F") else arms[n]
        for run in (a, b):
            if [x["label"] for x in run["test"]["rows"]] != items:
                raise ValueError(f"{n}: the compared runs do not read the same items in the same order")
        tests[f"F_vs_{n}"] = mcnemar(solved(a), solved(b), items)
        first = (arms[n]["cpu_seconds"] - f_cpu) / f_cpu
        compared = (b["cpu_seconds"] - a["cpu_seconds"]) / a["cpu_seconds"]
        needs_match = abs(first) > BAND
        cheaper = None if not needs_match else ("F" if first > 0 else n)
        matched = (ctl is not None and bool(ctl.get("tried")) and abs(compared) <= BAND and not ctl.get("void"))
        compute[n] = {"cpu_F": f_cpu, "cpu_opponent_as_run": arms[n]["cpu_seconds"],
                      "relative_as_run": round(first, 4), "needs_match": needs_match, "cheaper_arm": cheaper,
                      "rerun_arm": rerun if (ctl and ctl.get("tried")) else None,
                      "cpu_compared": [a["cpu_seconds"], b["cpu_seconds"]], "relative_compared": round(compared, 4),
                      "as_registered": (not needs_match) or matched}
    adj = holm({k: v["p"] for k, v in tests.items()})
    need = math.ceil(0.01 * len(items))
    holds = (all(adj[k]["rejected"] and tests[k]["gained"] > tests[k]["lost"] for k in tests)
             and tests["F_vs_B0"]["difference"] >= need and all(c["as_registered"] for c in compute.values()))
    return {"n": len(items), "proved": {k: v["test"]["proved"] for k, v in arms.items()}, "tests": tests,
            "holm": {k: {"adjusted": round(v["adjusted"], 6), "rejected": v["rejected"]} for k, v in adj.items()},
            "need": need, "compute": compute, "holds_recomputed": holds, "holds_recorded": rec.get("holds"),
            "train_proved": {k: [g["proved"] for g in v["generations"]] for k, v in arms.items()}}


def audit(paths: list) -> dict:
    checked = check.check(paths)
    out = {}
    for p in paths:
        rec = check.load(p)
        out[os.path.basename(p)] = {"sha256": sha256(p), "found": rec.get("found"), "base": rec.get("base"),
                                    "decision": decide(rec), "checkers": checked[p]}
    return out


def main(argv) -> int:
    mode, target = argv[0], argv[1]
    if mode == "nulls":
        paths = sorted(glob.glob(os.path.join(target, "**", "null_*.json*"), recursive=True))
    elif mode == "development":
        paths = [target]
    else:
        raise SystemExit(f"unknown mode {mode}")
    print(json.dumps(audit(paths), indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    sys.exit(main(sys.argv[1:]))
