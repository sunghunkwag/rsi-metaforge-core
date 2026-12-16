"""Track R: readings of the runners' outputs (fixed machinery).

* ``margin``: the screening margin m of the registration (``rsi6/registry/track_r.json``, ``screening.beats_parent``):
  the 95th percentile, by nearest rank (the ceil(0.95 N)-th smallest of the N values), of |S(B0, salt i) - S(B0,
  salt j)| over every pair of the eight fold salts of B0 screened in phase 0, and at least 1.
* ``calibration``: the phase 0 plan's outputs read together: the reproduction on a hosted runner, the eight screened
  counts and m, and the two null calibrations of R1.

    python -m rsi6.improver.read calibration DIR

* ``r2_arms`` and ``r2_null`` (Track R run 6, written before any of the arms' candidates was screened): R2's null
  calibration read from the arms' proposal records, every proposal against its own parent's screened count in the
  snapshot, with ``gates.r2``.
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


def r2_arms(proposals: dict, book, m: int, plan: str) -> dict:
    """The arms of an R2 reading (``meta.propose_arm``'s records, as ``run06_20261216/r2_null_proposals.json`` keeps
    them): every proposal read against its own parent's screened count in the snapshot the arms proposed from; the child's
    count is its screen in ``plan`` or, for a builder screened before, its screen in the snapshot. An arm's meta-compute
    is the CPU-seconds of its proposals plus those of screening each distinct builder it proposed once (what that
    improver alone would have spent; screens of different jobs ran on different machines)."""
    snap = proposals["snapshot"]
    before = {r["hash"]: r for r in book.records[:snap] if r["type"] == "screen"}
    after = {r["hash"]: r for r in book.records[snap:] if r["type"] == "screen" and r["plan"] == plan}
    arms = {}
    for arm, rs in proposals["arms"].items():
        seeds, distinct = [], {}
        for r in rs:
            rows = []
            for c in r["children"]:
                child = after.get(c["hash"]) or before.get(c["hash"])
                if child is None:
                    raise ValueError(f"{c['hash'][:16]} has no screen")
                par = before[c["parent"]]
                gain = child["proved"] - par["proved"]
                rows.append({"hash": c["hash"], "parent": c["parent"], "proved": child["proved"],
                             "parent_proved": par["proved"], "gain": gain, "beats": gain > m,
                             "cpu_seconds": child["cpu_seconds"]})
                distinct[c["hash"]] = child["cpu_seconds"]
            seeds.append({"seed": r["seed"], "rows": rows, "propose_cpu_seconds": r["child_cpu_seconds"]})
        arms[arm] = {"seeds": seeds, "meta_cpu_seconds": round(sum(distinct.values()) +
                                                               sum(s["propose_cpu_seconds"] for s in seeds), 2)}
    return arms


def r2_null(proposals: dict, book, m: int, plan: str, base: str = "I", nulls=("null (i)", "null (ii)")) -> dict:
    """R2's null calibration (``rsi6/registry/track_r.json``, ``gates.null_calibration.R2``; main's ledger records 5
    and 6): R2's first part (``gates.r2``) for each null arm against arm I. The control is I itself when the null arm
    spent no more meta-compute than I; when it spent more, the first part cannot hold if I''s test against I alone has
    p > 0.05, and otherwise waits for the control's further candidates (``holds`` None). R2 is void if (i) holds."""
    from rsi6.improver.gates import r2
    arms = r2_arms(proposals, book, m, plan)
    outcomes = lambda a: [[x["beats"] for x in s["rows"]] for s in arms[a]["seeds"]]  # noqa: E731
    out = {"m": m, "plan": plan, "arms": arms}
    for name in nulls:
        res = r2(outcomes(name), outcomes(base))
        res["meta_cpu_seconds"] = {"Iprime": arms[name]["meta_cpu_seconds"], "I": arms[base]["meta_cpu_seconds"]}
        res["control"] = "I itself (I' spent no more meta-compute than I)"
        if arms[name]["meta_cpu_seconds"] > arms[base]["meta_cpu_seconds"]:
            if res["tests"]["Iprime_vs_I"] <= 0.05 and not res["void"]:
                res["holds"], res["control"] = None, "pending: I' spent more meta-compute than I, and I' against I has p <= 0.05"
            else:
                res["holds"], res["control"] = False, "not needed: I' against I has p > 0.05 (or the reading is void)"
        out[name] = res
    out["gate_void"] = bool(out[nulls[0]]["holds"])
    return out


if __name__ == "__main__":
    if sys.argv[1] == "calibration":
        print(json.dumps(calibration(sys.argv[2]), indent=1))
