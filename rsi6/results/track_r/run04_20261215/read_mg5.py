"""Track R, run 4: an independent reading of the parallel line's meta-generation 5, and the screening statistics of
run 3 brought up to date with it. It writes nothing to the archive, the ledger, the surface or the harness, and it loads
or runs no version of B or I.

Inputs (records only):

* ``--archive``: the parallel line's archive (``rsi6/results/track_r/archive.jsonl`` at commit ``04e8d86`` of branch
  ``rsi6/track-r-mg1``, draft pull request #82), read as data. It holds meta-generation 5's version records but not
  its screen records (that line had not collected meta-generation 5 when this run read it);
* ``--plan``: the frozen plan of meta-generation 5 (``rsi6/runs/track-r-mg5.json`` at ``04e8d86``);
* ``--screens``: folders holding the ``screen_*.json[.gz]`` outputs of every earlier screening (the eight fold salts of
  B0 of run 1 on ``main``; meta-generations 1 to 3 at ``04e8d86``; meta-generation 4 as run 3 collected it);
* ``--mg5``: the folder of meta-generation 5's outputs, collected by this run.

Meta-generation 5 is scored as ``rsi6/improver/read.py``'s ``score`` would score it against that archive (each parent's
latest screened count; m = 8, ledger record 9923), without writing. The rest is descriptive, as in run 3's
``diagnose.py`` (whose definitions are reused): no reading here is a gate, a registered test or a claim.

    python3 -I rsi6/results/track_r/run04_20261215/read_mg5.py --archive A --plan P --screens D1 D2 ... --mg5 D --out F
"""
from __future__ import annotations

import argparse
import collections
import importlib.util
import itertools
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..", "..")))
_spec = importlib.util.spec_from_file_location("run03_diagnose", os.path.join(HERE, "..", "run03_20261215",
                                                                             "diagnose.py"))
D3 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(D3)

M, B0 = D3.M, D3.B0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", required=True)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--screens", nargs="+", required=True)
    ap.add_argument("--mg5", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)

    book = [json.loads(line) for line in open(a.archive)]
    versions = {r["hash"]: r for r in book if r["type"] == "version"}
    recorded = {r["hash"]: r for r in book if r["type"] == "screen"}
    latest = {}
    for r in book:
        if r["type"] == "screen":
            latest[r["hash"]] = r["proved"]
    plan = json.load(open(a.plan))
    planned = [arg for job in plan["jobs"] for i, arg in enumerate(job["args"]) if job["args"][i - 1] == "--builder"]
    protocol = {job["id"]: {k: job["args"][job["args"].index(k) + 1] for k in ("--gens", "--gen-units", "--test-units",
                                                                             "--every")} for job in plan["jobs"]}
    earlier = D3.screen_outputs(a.screens)
    mg5 = D3.screen_outputs([a.mg5])
    outs = dict(earlier)
    outs.update(mg5)
    report = {"inputs": {"archive_records": len(book), "earlier_outputs": len(earlier), "mg5_outputs": len(mg5)}}

    # 0. The outputs are exactly the plan's builders, each run with the plan's protocol.
    report["plan_check"] = {
        "planned": len(planned), "outputs": len(mg5),
        "same_builders": sorted(planned) == sorted(mg5),
        "protocols": sorted({json.dumps(p, sort_keys=True) for p in protocol.values()}),
        "outputs_protocol": sorted({json.dumps(o["params"], sort_keys=True) for o in mg5.values()}),
    }

    # 1. Meta-generation 5, scored as read.score would score it (no write).
    rows = []
    for h, o in sorted(mg5.items(), key=lambda kv: (-kv[1]["proved"], kv[0])):
        v = versions[h]
        pp = latest[v["parent"]]
        gain = o["proved"] - pp
        rows.append({"builder": h[:16], "origin": v["origin"], "parent": v["parent"][:16], "edits": [
            f"{e.get('component')}.{e.get('field')}" for e in v.get("edits", [])], "proved": o["proved"],
            "of": o["of"], "parent_proved": pp, "gain": gain, "beats_parent": gain > M,
            "beats_B0": o["proved"] - latest[B0] > M, "train_proved": [g["proved"] for g in o["gens"]],
            "train_attempted": [g["theorems"] for g in o["gens"]], "cpu_seconds": o["cpu_seconds"]})
    report["mg5"] = {"candidates": rows, "beat_parent": sum(r["beats_parent"] for r in rows),
                     "beat_parent_internal": sum(r["beats_parent"] for r in rows if r["origin"] == "internal"),
                     "internal": sum(r["origin"] == "internal" for r in rows),
                     "lm": sum(r["origin"] == "lm" for r in rows), "best": rows[0]["proved"],
                     "best_internal": max(r["proved"] for r in rows if r["origin"] == "internal"),
                     "best_gain": max(r["gain"] for r in rows),
                     "best_gain_internal": max(r["gain"] for r in rows if r["origin"] == "internal"),
                     "qualifies": [r["builder"] for r in rows if r["beats_parent"] and r["beats_B0"]],
                     "screening_cpu_seconds": round(sum(r["cpu_seconds"] for r in rows), 2)}

    # 2. Gains over parents, meta-generations 1 to 5, against the spread of B0's fold salts (run 3's definitions).
    salts = [h for h, v in versions.items() if v["origin"] == "calibration"
             and any(e.get("field") == "fold_salt" for e in v.get("edits", [])) and h in outs] + [B0]
    salt_counts = sorted(outs[h]["proved"] for h in salts)
    ordered = [x - y for x, y in itertools.permutations(salt_counts, 2)]
    rate = sum(d > M for d in ordered) / len(ordered)
    cands, mismatches = [], []
    for h, v in versions.items():
        if v["origin"] in ("internal", "lm") and v.get("kind") == "B" and h in outs:
            if h in recorded:
                pp = recorded[h]["parent_proved"]
                if recorded[h]["proved"] != outs[h]["proved"]:
                    mismatches.append(h[:16])
            else:
                pp = latest[v["parent"]]
            cands.append({"h": h, "mg": v["meta_generation"], "origin": v["origin"], "proved": outs[h]["proved"],
                          "parent_proved": pp, "gain": outs[h]["proved"] - pp})
    report["archive_matches_raw_outputs"] = not mismatches
    report["archive_raw_mismatches"] = mismatches
    by_mg = collections.defaultdict(list)
    for c in cands:
        by_mg[c["mg"]].append(c)
    misses, run = [], 0
    for k in sorted(by_mg):
        run = 0 if any(c["gain"] > M for c in by_mg[k]) else run + 1
        misses.append({"meta_generation": k, "beat_parent": sum(c["gain"] > M for c in by_mg[k]),
                       "consecutive_misses": run})
    report["stop_rule"] = {"by_meta_generation": misses, "consecutive_misses_after_mg5": run,
                           "stops_at": 6}

    def summary(subset):
        gains = [c["gain"] for c in subset]
        hits = [c for c in subset if c["gain"] > M]
        return {"candidates": len(subset), "beat_parent": len(hits), "gain_mean": sum(gains) / len(gains),
                "gain_histogram": dict(sorted(collections.Counter(gains).items())),
                "expected_beats_if_no_edit_had_an_effect": rate * len(subset),
                "p_at_least_observed_if_no_edit_had_an_effect": D3.binom_tail(len(subset), len(hits), rate)}

    report["gains"] = {
        "salts": {"counts": salt_counts, "ordered_pairs": len(ordered), "share_of_ordered_differences_above_m": rate},
        "all": summary(cands), "internal": summary([c for c in cands if c["origin"] == "internal"]),
        "lm": summary([c for c in cands if c["origin"] == "lm"]),
        "beat_parent": [{"h": c["h"][:16], "mg": c["mg"], "origin": c["origin"], "gain": c["gain"]}
                        for c in cands if c["gain"] > M],
        "by_meta_generation": {str(k): {"n": len(v), "beat": sum(c["gain"] > M for c in v),
                                        "best": max(c["proved"] for c in v),
                                        "mean_proved": sum(c["proved"] for c in v) / len(v),
                                        "mean_parent": sum(c["parent_proved"] for c in v) / len(v),
                                        "mean_gain": sum(c["gain"] for c in v) / len(v)}
                               for k, v in sorted(by_mg.items())},
    }

    # 3. Headroom on the screened 252: which theorems any builder has proved, and what meta-generation 5 needed.
    labels = sorted(next(iter(outs.values()))["test"])
    n = len(outs)
    freq = {lab: sum(o["test"][lab] for o in outs.values()) for lab in labels}
    union_before = {lab for h, o in earlier.items() for lab in labels if o["test"][lab]}
    union_after = union_before | {lab for o in mg5.values() for lab in labels if o["test"][lab]}
    report["headroom"] = {"builders": n, "panel": len(labels),
                          "proved_by_some_before_mg5": len(union_before), "proved_by_some": len(union_after),
                          "proved_by_all": sum(f == n for f in freq.values()),
                          "proved_by_none": len(labels) - len(union_after),
                          "new_to_the_union_in_mg5": sorted(union_after - union_before),
                          "needed_by_mg5_candidates": sorted({latest[versions[h]["parent"]] + M + 1 for h in mg5})}

    with open(a.out, "w") as f:
        json.dump(report, f, indent=1, sort_keys=True)
    return report


if __name__ == "__main__":
    r = main()
    print(json.dumps(r, indent=1, sort_keys=True)[:20000])
