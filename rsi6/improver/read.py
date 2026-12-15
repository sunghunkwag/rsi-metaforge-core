"""Track R: readings of the runners' outputs (fixed machinery).

* ``margin``: the screening margin m of the registration (``rsi6/registry/track_r.json``, ``screening.beats_parent``):
  the 95th percentile, by nearest rank (the ceil(0.95 N)-th smallest of the N values), of |S(B0, salt i) - S(B0,
  salt j)| over every pair of the eight fold salts of B0 screened in phase 0, and at least 1.
* ``calibration``: the phase 0 plan's outputs read together: the reproduction on a hosted runner, the eight screened
  counts and m, and the two null calibrations of R1.

    python -m rsi6.improver.read calibration DIR
"""
from __future__ import annotations

import glob
import itertools
import json
import math
import os
import sys

from rsi6.improver import check


def margin(counts: list) -> dict:
    diffs = sorted(abs(a - b) for a, b in itertools.combinations(counts, 2))
    if not diffs:
        raise ValueError("no pairs")
    rank = math.ceil(0.95 * len(diffs))
    return {"pairs": len(diffs), "differences": diffs, "rank": rank, "m": max(1, diffs[rank - 1])}


def calibration(folder: str) -> dict:
    out = {}
    rep = glob.glob(os.path.join(folder, "**", "reproduce.json*"), recursive=True)
    if rep:
        r = check.load(rep[0])
        out["reproduce"] = {"identical": r["same_as_countermodels_arm_I"], "generation_proved": r["generation"]["proved"],
                            "test_proved": r["test"]["proved"], "generation_cpu_seconds": r["generation"]["cpu_seconds"],
                            "test_cpu_seconds": r["test"]["cpu_seconds"]}
    screens = sorted(glob.glob(os.path.join(folder, "**", "screen_*.json*"), recursive=True))
    rows = []
    for p in screens:
        r = check.load(p)
        rows.append({"builder": r["builder"], "proved": r["test"]["proved"], "of": r["test"]["of"],
                     "train": [g["proved"] for g in r["generations"]], "cpu_seconds": r["cpu_seconds"]})
    out["salts"] = rows
    if len(rows) >= 2:
        out["margin"] = margin([x["proved"] for x in rows])
    nulls = {}
    for p in sorted(glob.glob(os.path.join(folder, "**", "null_*.json*"), recursive=True)):
        r = check.load(p)
        nulls[os.path.basename(os.path.dirname(p))] = {
            "found": r["found"], "holds": r["holds"], "tests": r["tests"],
            "holm": {k: round(v["adjusted"], 6) for k, v in r["holm"].items()}, "void": r["void"],
            "cpu_seconds": {k: v["cpu_seconds"] for k, v in r["arms"].items()},
            "proved": {k: v["test"]["proved"] for k, v in r["arms"].items()},
            "controls": {k: {"tried": v.get("tried"), "void": v.get("void"), "proved": v["run"]["test"]["proved"],
                             "cpu_seconds": v["run"]["cpu_seconds"]} for k, v in r["controls"].items()},
            # the fixed procedure (2026-12-16) records, per comparison, the arm raised and both compared runs
            "compared": r.get("compared")}
    out["nulls"] = nulls
    return out


def score(folder: str, plan: str, run_id, m: int, archive_path: str = None) -> list:
    """Enter every screening output under ``folder`` in the archive: its screened count, its parent's (the parent's
    latest screen record in the archive, or one in the same folder), the gain and whether it beats the parent by more
    than ``m``. A builder already scored for this plan is skipped."""
    from rsi6.improver import archive as A
    book = A.open_archive(archive_path or A.PATH)
    parent_of = {r["hash"]: r["parent"] for r in book.records if r["type"] == "version"}
    done = {(r["hash"], r["plan"]) for r in book.records if r["type"] == "screen"}
    outs = {}
    for p in sorted(glob.glob(os.path.join(folder, "**", "screen_*.json*"), recursive=True)):
        r = check.load(p)
        outs[r["builder"]] = (r, os.path.relpath(p, folder))
    latest = {}
    for r in book.records:
        if r["type"] == "screen":
            latest[r["hash"]] = r["proved"]
    added = []
    order = sorted(outs, key=lambda h: parent_of.get(h) is not None)        # parents (no parent) first
    for h in order:
        r, rel = outs[h]
        if h not in parent_of:
            raise ValueError(f"{h[:16]} is not in the archive")
        if (h, plan) in done:
            continue
        par = parent_of[h]
        pp = latest.get(par) if par else None
        if par and par in outs and pp is None:
            pp = outs[par][0]["test"]["proved"]
        rec = A.add_screen(book, h, plan, run_id, r["test"]["proved"], r["test"]["of"], r["cpu_seconds"], m,
                           parent_proved=pp, raw=rel)
        latest[h] = r["test"]["proved"]
        added.append(rec)
    return added


if __name__ == "__main__":
    if sys.argv[1] == "calibration":
        print(json.dumps(calibration(sys.argv[2]), indent=1))
