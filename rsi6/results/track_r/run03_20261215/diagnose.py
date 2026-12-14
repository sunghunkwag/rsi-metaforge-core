"""Track R, run 3: an independent reading of the parallel line's meta-generation 4, and a description of the screening
signal over every builder screened so far. It writes nothing to the archive, the ledger, the surface or the harness.

Inputs are records only (no version of B or I is loaded or run):

* ``--archive``: the parallel line's archive (``rsi6/results/track_r/archive.jsonl`` at commit ``06ad486`` of branch
  ``rsi6/track-r-mg1``, draft pull request #82), read as data;
* ``--screens``: folders holding ``screen_*.json[.gz]`` outputs of ``rsi6/improver/run.py`` (the eight fold salts of
  B0 of run 1 on ``main``; meta-generations 1 to 3 at ``06ad486``; meta-generation 4 collected by this run);
* ``--mg4``: the folder of meta-generation 4's outputs (scored against the archive as ``rsi6/improver/read.py``'s
  ``score`` would, without writing);
* ``--development``: the development qualification output of ``90f59910`` (meta-generation 3, at ``06ad486``).

    python rsi6/results/track_r/run03_20261215/diagnose.py --archive A --screens D1 D2 ... --mg4 D --development F

Everything below is descriptive: no reading here is a gate, a registered test or a claim.
"""
from __future__ import annotations

import argparse
import collections
import glob
import gzip
import itertools
import json
import math
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))
from rsi6.experiments.paired import mcnemar  # noqa: E402

M = 8              # the screening margin (ledger record 9923)
B0 = "14800b2871168d6cd3f3caa9b1dfedbb0f515addb358a05131f7dd47f98eae53"


def load(path):
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt") as f:
        return json.load(f)


def screen_outputs(folders):
    out = {}
    for folder in folders:
        for p in sorted(glob.glob(os.path.join(folder, "**", "screen_*.json*"), recursive=True)):
            r = load(p)
            out[r["builder"]] = {
                "path": p,
                "test": {row["label"]: bool(row["proved"]) for row in r["test"]["rows"]},
                "proved": r["test"]["proved"], "of": r["test"]["of"], "cpu_seconds": r["cpu_seconds"],
                "params": {k: r[k] for k in ("gens", "gen_units", "test_units", "every")},
                "gens": [{"theorems": g["theorems"], "proved": g["proved"], "units": g["units"],
                          "allowance": g["allowance"],
                          "rows": {row["label"]: bool(row["proved"]) for row in g["rows"]}}
                         for g in r["generations"]],
            }
    return out


def binom_tail(n, k, p):
    """P(X >= k) for X ~ Binomial(n, p)."""
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", required=True)
    ap.add_argument("--screens", nargs="+", required=True)
    ap.add_argument("--mg4", required=True)
    ap.add_argument("--development", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)

    book = [json.loads(line) for line in open(a.archive)]
    versions = {r["hash"]: r for r in book if r["type"] == "version"}
    latest = {}
    for r in book:
        if r["type"] == "screen":
            latest[r["hash"]] = r["proved"]
    outs = screen_outputs(a.screens + [a.mg4])
    mg4 = screen_outputs([a.mg4])
    report = {"inputs": {"archive_records": len(book), "screen_outputs": len(outs)}}

    # 1. Meta-generation 4, scored as read.score would score it (no write).
    rows = []
    for h, o in sorted(mg4.items(), key=lambda kv: -kv[1]["proved"]):
        v = versions[h]
        par = v["parent"]
        pp = latest.get(par)
        gain = o["proved"] - pp
        rows.append({"builder": h[:16], "origin": v["origin"], "parent": par[:16], "edits": [
            f"{e.get('component')}.{e.get('field')}" for e in v.get("edits", [])], "proved": o["proved"],
            "of": o["of"], "parent_proved": pp, "gain": gain, "beats_parent": gain > M,
            "beats_B0": o["proved"] - latest[B0] > M, "train_proved": [g["proved"] for g in o["gens"]],
            "train_attempted": [g["theorems"] for g in o["gens"]], "cpu_seconds": o["cpu_seconds"],
            "params": o["params"]})
    report["mg4"] = {"candidates": rows, "beat_parent": sum(r["beats_parent"] for r in rows),
                     "beat_parent_internal": sum(r["beats_parent"] for r in rows if r["origin"] == "internal"),
                     "internal": sum(r["origin"] == "internal" for r in rows),
                     "lm": sum(r["origin"] == "lm" for r in rows), "best": rows[0]["proved"],
                     "qualifies": [r["builder"] for r in rows if r["beats_parent"] and r["beats_B0"]]}

    # 2. Gains over parents, every meta-generation, against the spread of B0's fold salts.
    salts = [h for h, v in versions.items() if v["origin"] == "calibration"
             and any(e.get("field") == "fold_salt" for e in v.get("edits", [])) and h in outs] + [B0]
    salt_counts = sorted(outs[h]["proved"] for h in salts)
    ordered = [x - y for x, y in itertools.permutations(salt_counts, 2)]
    rate = sum(d > M for d in ordered) / len(ordered)
    recorded = {r["hash"]: r for r in book if r["type"] == "screen"}
    cands, mismatches = [], []
    for h, v in versions.items():
        if v["origin"] in ("internal", "lm") and v.get("kind") == "B" and h in outs:
            if h in recorded:                           # the archive's own reading (meta-generations 1 to 3)
                pp = recorded[h]["parent_proved"]
                if recorded[h]["proved"] != outs[h]["proved"]:
                    mismatches.append(h[:16])
            else:                                       # meta-generation 4, as read.score would score it
                pp = latest.get(v["parent"])
            cands.append({"h": h, "mg": v["meta_generation"], "origin": v["origin"], "proved": outs[h]["proved"],
                          "parent_proved": pp, "gain": outs[h]["proved"] - pp})
    report["archive_matches_raw_outputs"] = not mismatches
    report["archive_raw_mismatches"] = mismatches
    gains = [c["gain"] for c in cands]
    hits = [c for c in cands if c["gain"] > M]
    by_mg = collections.defaultdict(list)
    for c in cands:
        by_mg[c["mg"]].append(c)
    report["gains"] = {
        "salts": {"counts": salt_counts, "mean": sum(salt_counts) / len(salt_counts),
                  "sd": (sum((x - sum(salt_counts) / len(salt_counts)) ** 2 for x in salt_counts)
                         / (len(salt_counts) - 1)) ** 0.5,
                  "ordered_pairs": len(ordered), "share_of_ordered_differences_above_m": rate},
        "candidates": len(cands), "internal": sum(c["origin"] == "internal" for c in cands),
        "gain_mean": sum(gains) / len(gains), "gain_histogram": dict(sorted(collections.Counter(gains).items())),
        "beat_parent": [{"h": c["h"][:16], "mg": c["mg"], "origin": c["origin"], "gain": c["gain"]} for c in hits],
        "expected_beats_if_no_edit_had_an_effect": rate * len(cands),
        "p_at_least_observed_if_no_edit_had_an_effect": binom_tail(len(cands), len(hits), rate),
        "by_meta_generation": {str(k): {"n": len(v), "beat": sum(c["gain"] > M for c in v),
                                        "best": max(c["proved"] for c in v),
                                        "mean_proved": sum(c["proved"] for c in v) / len(v),
                                        "mean_parent": sum(c["parent_proved"] for c in v) / len(v)}
                               for k, v in sorted(by_mg.items())},
        "candidates_above_every_salt": sum(c["proved"] > max(salt_counts) for c in cands),
    }

    # 3. Headroom on the screened 252: which theorems any builder has proved.
    labels = sorted(next(iter(outs.values()))["test"])
    freq = {lab: sum(o["test"][lab] for o in outs.values()) for lab in labels}
    n = len(outs)
    union = sum(f > 0 for f in freq.values())
    core = sum(f == n for f in freq.values())
    hist = collections.Counter()
    for f in freq.values():
        hist["0" if f == 0 else "all" if f == n else "1-5" if f <= 5 else f"6-{n // 2}" if f <= n // 2
             else f"{n // 2 + 1}-{n - 1}"] += 1
    expected = sum(freq.values()) / n
    report["headroom"] = {"builders": n, "panel": len(labels), "proved_by_some": union, "proved_by_all": core,
                          "proved_by_none": len(labels) - union, "frequency_bins": dict(hist),
                          "mean_count": expected,
                          "needed_by_mg4_candidates": sorted({latest[versions[h]["parent"]] + M + 1 for h in mg4}),
                          "highest_parent_mg4": max(latest[versions[h]["parent"]] for h in mg4)}
    report["headroom"]["union_growth_by_meta_generation"] = {}
    acc = set(lab for h in salts for lab in labels if outs[h]["test"][lab])
    report["headroom"]["union_growth_by_meta_generation"]["salts"] = len(acc)
    for k, v in sorted(by_mg.items()):
        acc |= {lab for c in v for lab in labels if outs[c["h"]]["test"][lab]}
        report["headroom"]["union_growth_by_meta_generation"][str(k)] = len(acc)

    # 4. Do a builder's two generations add to each other? Train-part theorems attempted in both passes.
    train = set(outs[B0]["gens"][0]["rows"])
    comp = []
    for h, o in outs.items():
        g1, g2 = o["gens"][0]["rows"], o["gens"][1]["rows"]
        both = [lab for lab in train if lab in g1 and lab in g2]
        new = sum((not g1[lab]) and g2[lab] for lab in both)
        lost = sum(g1[lab] and (not g2[lab]) for lab in both)
        pool1 = sum(v for lab, v in g1.items() if lab not in train)
        pool2 = sum(v for lab, v in g2.items() if lab not in train)
        comp.append({"h": h[:16], "origin": versions[h]["origin"] if h in versions else "?",
                     "train_proved": [sum(g1[lab] for lab in train if lab in g1), sum(g2[lab] for lab in train if lab in g2)],
                     "pool_proved": [pool1, pool2], "new_in_second": new, "lost_in_second": lost,
                     "attempted": [len(g1), len(g2)], "screened": o["proved"]})
    nets = [c["new_in_second"] - c["lost_in_second"] for c in comp]
    report["compounding"] = {
        "train_part": len(train),
        "builders": len(comp),
        "net_new_train_proofs_in_second_pass": dict(sorted(collections.Counter(nets).items())),
        "max_net": max(nets), "mean_net": sum(nets) / len(nets),
        "train_proved_first_pass_range": [min(c["train_proved"][0] for c in comp), max(c["train_proved"][0] for c in comp)],
        "train_proved_by_any_builder_in_any_pass": len({lab for o in outs.values() for g in o["gens"]
                                                        for lab, v in g["rows"].items() if v and lab in train}),
        "rows": sorted(comp, key=lambda c: -c["screened"]),
    }

    # 5. The development qualification of 90f59910, split into the screened half and the other half.
    d = load(a.development)
    screened = set(labels)
    arms = {k: {row["label"]: bool(row["proved"]) for row in v["test"]["rows"]} for k, v in d["arms"].items()}
    arms["B0 matched"] = {row["label"]: bool(row["proved"]) for row in d["controls"]["B0"]["run"]["test"]["rows"]}
    halves = {}
    for name, part in (("screened half (252)", screened), ("other half (252)", set(arms["F"]) - screened)):
        res = {}
        for opp in ("B0 matched", "QF", "B0"):
            res[f"F vs {opp}"] = mcnemar({x for x in part if arms["F"][x]}, {x for x in part if arms[opp][x]}, part)
        res["proved"] = {k: sum(v[x] for x in part) for k, v in arms.items()}
        halves[name] = res
    report["development_90f59910"] = {"halves": halves, "train_proved_by_generation": {
        k: [g["proved"] for g in v["generations"]] for k, v in d["arms"].items()}}

    with open(a.out, "w") as f:
        json.dump(report, f, indent=1, sort_keys=True)
    return report


if __name__ == "__main__":
    r = main()
    print(json.dumps({k: v for k, v in r.items() if k not in ("compounding",)}, indent=1)[:12000])
    c = r["compounding"]
    print(json.dumps({k: v for k, v in c.items() if k != "rows"}, indent=1))
