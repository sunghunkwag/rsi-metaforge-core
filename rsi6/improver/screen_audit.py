"""Recheck Track R development screens without loading a version or changing the archive."""
import argparse
import hashlib
from itertools import islice
import json
import math
from pathlib import Path
import re
import sys

from rsi6.improver import archive, check
from rsi6.kernel.ledger import canon


B0 = "14800b2871168d6cd3f3caa9b1dfedbb0f515addb358a05131f7dd47f98eae53"
BASELINE = (Path(archive.PATH).parent / "run01_20261214/raw/track-r-p0-calibration"
            / "track-r-p0-calibration-salts-a/salts-a" / f"screen_{B0[:16]}.json")
LEDGER = Path(__file__).resolve().parents[1] / "ledger" / "main.jsonl"
REGISTRATION = "bd21a5e3b1b7aad9b4f8a01c4250f5b452fb42037bdd558d81c148eaede1b675"
UNITS = 20_000
PANEL = 252


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _registered_margin(path):
    with path.open(encoding="utf-8") as handle:
        row = json.loads(next(islice(handle, 9923, 9924), "{}"))
    _require(row.pop("h", None) == REGISTRATION
             and hashlib.sha256((row["prev"] + canon(row)).encode()).hexdigest() == REGISTRATION
             and row["type"] == "track_r_screening_margin" and row["of"] == PANEL,
             "invalid screening margin registration")
    return row["m"]


MARGIN = _registered_margin(LEDGER)


def _rows(block, test):
    rows, witnesses = block["rows"], block["proofs"]
    labels = [r["label"] for r in rows]
    _require(labels and all(isinstance(k, str) and k for k in labels), "missing theorem labels")
    _require(all(type(r["proved"]) is bool and 0 <= r["units"] < math.inf for r in rows), "invalid row")
    _require(sum(r["units"] for r in rows) == block["units"], "unit total mismatch")
    solved = [r["label"] for r in rows if r["proved"]]
    _require(len(solved) == block["proved"] == len(witnesses) and set(solved) == set(witnesses),
             "proofs disagree with rows or count")
    _require(all(isinstance(p, list) and p and all(isinstance(s, str) and s for s in p)
                 for p in witnesses.values()), "empty or malformed proof")
    if test:
        _require(len(labels) == len(set(labels)) == block["of"] == PANEL, "incomplete or repeated test labels")
        # A failed charge can overshoot the search limit by one unit.
        _require(all(r["units"] <= UNITS + int(not r["proved"]) for r in rows), "test budget exceeded")
    else:
        _require(len(set(labels)) == block["theorems"], "wrong training count")
        _require(block["allowance"] == UNITS * 354 and block["units"] <= block["allowance"] + 1,
                 "invalid training allowance")
    return labels


def _screen(run):
    _require(re.fullmatch("[0-9a-f]{64}", run["builder"]), "invalid builder hash")
    _require(run["gens"] == len(run["generations"]) == run["every"] == 2
             and run["gen_units"] == run["test_units"] == UNITS, "wrong screening protocol")
    _require(0 < run["cpu_seconds"] < math.inf, "missing screening CPU")
    labels = _rows(run["test"], True)
    for generation in run["generations"]:
        _require(set(labels).isdisjoint(_rows(generation, False)), "training and test labels overlap")
    return labels


def audit(paths, *, baseline=None, archive_path=None):
    """Summarize checked screens against B0. CPU is a cost total, never a cross-job comparison."""
    paths = [str(p) for p in paths]
    _require(paths and len(set(paths)) == len(paths), "expected distinct screen paths")
    base = str(baseline or BASELINE)
    records = {p: check.load(p) for p in dict.fromkeys([base, *paths])}
    ref = records[base]
    _require(ref["builder"] == B0 and ref["test"]["proved"] == 160, "wrong B0 calibration")
    labels = _screen(ref)
    if baseline is not None:
        _require(ref == check.load(str(BASELINE)), "baseline differs from committed B0 screen")
    original = set(ref["test"]["proofs"])
    submissions = {records[p]["builder"]: records[p] for p in paths}
    _require(len(submissions) == len(paths), "duplicate builder")
    for run in submissions.values():
        _require(_screen(run) == labels, "test labels differ from B0")
    checks = check.check(list(records))
    for path, run in records.items():
        total = sum(part["proved"] for part in [*run["generations"], run["test"]])
        result = checks[path]
        _require(result["proofs"] == total and not result["refused_kernel"] and not result["refused_independent"],
                 f"proof verification failed for {path}")

    book = archive.open_archive(archive_path or archive.PATH)
    info = {r["hash"]: r for r in book.records if r["type"] == "version"}
    scores = {r["hash"]: r["proved"] for r in book.records if r["type"] == "screen" and r["of"] == PANEL}
    scores.update({h: run["test"]["proved"] for h, run in submissions.items()})
    scores[B0] = len(original)
    versions = {}
    for h, run in submissions.items():
        entry = info.get(h, {})
        parent = entry.get("parent")
        prior = scores.get(parent)
        solved = set(run["test"]["proofs"])
        gain = len(solved) - len(original)
        training = [g["proved"] for g in run["generations"]]
        versions[h] = dict(proved=len(solved), gain=gain, gained=sorted(solved - original),
                           lost=sorted(original - solved), beats_baseline=gain > MARGIN,
                           origin=entry.get("origin"), parent=parent, parent_proved=prior,
                           beats_parent=None if prior is None else len(solved) - prior > MARGIN,
                           cpu_seconds=run["cpu_seconds"], proofs=sum(training) + len(solved),
                           training_proved=training)
    return dict(baseline=B0, margin=MARGIN, of=PANEL, versions=versions,
                proofs_checked=sum(v["proofs"] for v in checks.values()),
                cpu_seconds=round(sum(r["cpu_seconds"] for r in submissions.values()), 2))


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+")
    parser.add_argument("--baseline")
    parser.add_argument("--archive")
    args = parser.parse_args()
    print(json.dumps(audit(args.files, baseline=args.baseline, archive_path=args.archive), indent=2))
