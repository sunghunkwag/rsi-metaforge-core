"""Independently replay the G8 continuation from its archived optimizer states."""
import json

import numpy as np

from rsi6.experiments import audit_optimizer as primary, cold_allocation, cold_classes
from rsi6.experiments.audit_optimizer import CLASSES, FOLDER, PANELS, TOLERANCE, check, discrepancy
from rsi6.kernel.ledger import digest


ORIGINAL = "2e46b634df1a88833d143d6bb0538807e0e61f6431c35b8776c87f03e6b2283b"
EXTENDED = "7068f20eb4f0ea70da4e2f673aece1da60ddd796b60c78c0be48cd1b3f5ad9a7"
SCHEDULE = {"recursive": range(9, 17), "ordinary": range(9, 17), "length": (8, 16)}


def checkpoint(filename, expected):
    record = json.loads((FOLDER / filename).read_bytes())
    signature = record.pop("digest")
    check(digest(record) == signature, f"changed checkpoint in {filename}")
    source = record["source"]
    check(source["ids_sha256"] == digest(source["ids"]) == expected, "changed training IDs")
    check(set(record["panels"]) == set(source["ids"]) == set(PANELS), "wrong checkpoint panels")
    return record, signature


def verify_decisions(extended):
    """Reapply both gates to the logged losses, including rejected proposals."""
    logs, states = extended["logs"], extended["states"]
    check(set(logs) == set(SCHEDULE) and all(len(seq) == 16 for seq in logs.values()),
          "incomplete proposal logs")
    distances = {}
    for arm in SCHEDULE:
        distances[arm] = []
        for i, entry in enumerate(logs[arm]):
            a, b, old, retained = (entry[k] for k in ("before", "after", "retention_before",
                                                       "retention_after"))
            check(np.isfinite([a, b, old, retained]).all(), "invalid validation losses")
            accept = b < a - 1e-12 and retained <= old + 1e-12
            check(entry["accepted"] == accept, "gate disagrees with validation and retention")
            parent, child = states[arm][i:i + 2]
            delta = np.subtract(entry["proposed"], parent["theta"])
            check(delta.shape == (5,) and np.isfinite(delta).all(), "invalid proposal")
            distances[arm].append(float(np.linalg.norm(delta)))
            if accept:
                check(child["theta"] == entry["proposed"] and discrepancy(child["velocity"], delta) < 1e-12,
                      "accepted update or velocity mismatch")
            else:
                check(child == parent, "rejection changed the checkpoint")
    requested = [entry["requested_length"] for entry in logs["length"]]
    for lengths in (requested, distances["length"]):
        check(discrepancy(lengths, distances["recursive"]) < 1e-12, "proposal length mismatch")


def verify_prefix(old, new):
    previous, current = old["source"], new["source"]
    for field in ("manifest", "salt"):
        check(previous[field] == current[field], f"source {field} changed")
    seen = set()
    for panel in PANELS:
        blocks = current["ids"][panel]
        check(len(blocks) == 33 and blocks[:17] == previous["ids"][panel], "wrong source prefix")
        for block in blocks:
            check(len(block) == len(set(block)) == 64 and not seen.intersection(block),
                  "duplicate or incomplete history block")
            seen.update(block)
        original, extended = old["panels"][panel], new["panels"][panel]
        check(extended["scale"] == original["scale"] > 0, "calibration changed")
        states = extended["states"]
        check(set(states) == set(SCHEDULE) and all(len(v) == 17 for v in states.values()),
              "incomplete optimizer history")
        for arm in ("recursive", "ordinary"):
            check(states[arm][:9] == original["states"][arm], f"{panel}/{arm} prefix changed")
            check(extended["logs"][arm][:8] == original["logs"][arm], "proposal prefix changed")
        check(states["length"][0] == original["states"]["ordinary"][0],
              "length control did not start at G0")
        for trajectory in states.values():
            for point in trajectory:
                data = np.asarray([point["theta"], point["velocity"]], dtype=float)
                check(point["version"] == 1 and data.shape == (2, 5) and np.isfinite(data).all(),
                      "invalid state")
        verify_decisions(extended)
    return len(seen)


def audit():
    old, parent_signature = checkpoint("rules.json", ORIGINAL)
    fit, signature = checkpoint("continuation.json", EXTENDED)
    cases = verify_prefix(old, fit)
    early = json.loads((FOLDER / "scores.json").read_bytes())
    scores = json.loads((FOLDER / "late_scores.json").read_bytes())
    check(early["fit_digest"] == parent_signature == fit["parent_digest"] and old["steps"] == 12
          and scores["primary_digest"] == digest(early), "continuation lineage changed")
    check(signature == scores["fit_digest"], "wrong score linkage")
    check(set(scores["scores"]) == set(scores["accuracy"]) == set(PANELS), "incomplete panel")
    classes, ci = cold_classes.load()
    problems, ai = cold_allocation.load()
    check(digest(ci) == "1fbab13532ac39951af85742ea32a282ac2258ff8dd415573d5f6813093b2a33",
          "classification split changed")
    check(digest(ai) == "0eecd988549f8e1885a76ff817e5f45dbc797bfeab7dd39a494b14a9a11e5000",
          "allocation split changed")
    count, summaries = 0, 0
    errors = dict.fromkeys((*CLASSES, "bound", "feasible", "accuracy"), 0.0)
    for panel in PANELS:
        states = fit["panels"][panel]["states"]
        values, accuracies = scores["scores"][panel], scores["accuracy"][panel]
        check(set(values) == {*CLASSES, "bound", "feasible"} and set(accuracies) == set(CLASSES),
              "unexpected domain")
        for group in (*values.values(), *accuracies.values()):
            check(set(group) == set(SCHEDULE) and all(len(group[a]) == len(g) for a, g in SCHEDULE.items()),
                  "incomplete score schedule")
        evaluate = {domain: primary.classifier(classes[panel][domain]) for domain in CLASSES}
        for arm, generations in SCHEDULE.items():
            for index, g in enumerate(generations):
                theta = np.asarray(states[arm][g]["theta"], dtype=float)
                actual = {}
                for domain in CLASSES:
                    actual[domain], accuracy = evaluate[domain](theta, False)
                    err = discrepancy(accuracies[domain][arm][index], accuracy)
                    errors["accuracy"] = max(errors["accuracy"], err)
                    summaries += 1
                actual["bound"], actual["feasible"] = zip(
                    *(primary.allocation(p, theta, False) for p in problems[panel]))
                for domain, expected in actual.items():
                    err = discrepancy(values[domain][arm][index], expected)
                    errors[domain] = max(errors[domain], err)
                    count += len(expected)
    return dict(passed=count == 36414 and summaries == 72 and max(errors.values()) <= TOLERANCE,
                checked=count, accuracy_summaries=summaries, max_abs_error=max(errors.values()),
                errors=errors, tolerance=TOLERANCE, fit_digest=signature, prefix_verified=True,
                distinct_histories=cases, logged_gates_checked=96, matched_proposal_norms=32)


if __name__ == "__main__":
    report = audit()
    print(json.dumps(report, sort_keys=True, allow_nan=False))
    if not report["passed"]:
        raise ValueError("independent continuation replay failed")
