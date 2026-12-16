"""Track R, run 6: read plan track-r-main-mg1 (workflow run 49675739338) from its committed copies.

* R1's null calibration (``read.calibration``): both nulls, with the fixed procedure of run 5;
* meta-generation 1 of main's line: every candidate's screened count, its parent's, the gain and whether it beats its
  parent by more than m = 8 (ledger record 9923), over all candidates and over internal edits only.

    python -I rsi6/results/track_r/run06_20261216/read_mg1.py rsi6/results/track_r/run06_20261216/reading_mg1.json
"""
from __future__ import annotations

import json
import os
import statistics
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))
from rsi6.improver import archive as A  # noqa: E402
from rsi6.improver import read  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw", "track-r-main-mg1")
PLAN = "track-r-main-mg1"


def main(out_path: str) -> dict:
    cal = read.calibration(RAW)
    nulls = cal["nulls"]
    book = A.open_archive()
    versions = {r["hash"]: r for r in book.records if r["type"] == "version"}
    rows = []
    for r in book.records:
        if r["type"] == "screen" and r["plan"] == PLAN:
            v = versions[r["hash"]]
            rows.append({"hash": r["hash"], "origin": v["origin"], "parent": v["parent"],
                         "edits": [{k: e.get(k) for k in ("component", "field", "old", "new")} for e in v["edits"]],
                         "proved": r["proved"], "of": r["of"], "parent_proved": r["parent_proved"], "gain": r["gain"],
                         "beats_parent": r["beats_parent"], "cpu_seconds": r["cpu_seconds"]})

    def summary(sel):
        gains = [x["gain"] for x in sel]
        return {"candidates": len(sel), "beat_parent": sum(bool(x["beats_parent"]) for x in sel),
                "best_gain": max(gains), "mean_gain": round(statistics.mean(gains), 3),
                "gains": sorted(gains, reverse=True)}

    out = {"plan": PLAN, "run": 49675739338, "m": 8,
           "r1_null_calibration": {
               "nulls": nulls,
               "verdict": {k: ("R1 fails (the gate can fail)" if not v["holds"] else "R1 holds")
                           + ("; a comparison is void" if any(v["void"].values()) else "; no comparison is void")
                           for k, v in nulls.items()},
               "gate_void": bool(nulls.get("null-salt", {}).get("holds")),
               "rule": "rsi6/registry/track_r.json, gates.null_calibration.R1: the gate is void if (i) (F = B0 under "
                       "another fold salt) passes"},
           "meta_generation_1": {"all": summary(rows), "internal": summary([x for x in rows if x["origin"] == "internal"]),
                                 "lm": summary([x for x in rows if x["origin"] == "lm"]), "rows": rows},
           "archive": {"records": len(book.records), "head": book.records[-1]["h"]}}
    with open(out_path, "w") as f:
        json.dump(out, f, indent=1)
    return out


if __name__ == "__main__":
    res = main(sys.argv[1])
    print(json.dumps({k: res[k] for k in ("r1_null_calibration",)}, indent=1)[:1500])
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk != "gains"} for k, v in
                      res["meta_generation_1"].items() if k != "rows"}, indent=1))
