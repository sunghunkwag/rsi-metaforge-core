"""Evaluate one staged action selector on verified proof traces and M4 forecasts."""
import argparse
import json
import math
import sys
from pathlib import Path

from rsi6.experiments.audit_anchored_chain import check_panel
from rsi6.experiments.cross_domain_forecasts import build as build_forecast
from rsi6.experiments.dev_proof_m import World
from rsi6.experiments.dev_shape_transfer import PACKAGE
from rsi6.learner.conditional_policy import choose, learn


def proof_dataset():
    world = World()
    shadow = json.loads((PACKAGE / "results/anchored_generations/shadow.json").read_text())
    portfolio = json.loads((PACKAGE / "results/proof_portfolio/record.json").read_text())
    if shadow["corpus"] != world.sha or portfolio["corpus"] != world.sha:
        raise ValueError("proof archives have the wrong corpus")
    hashes = {"G0": shadow["seed_hash"]}
    for i, generation in enumerate(shadow["generations"]):
        if generation["parent_hash"] != hashes[f"G{i}"]:
            raise ValueError("broken expert lineage")
        hashes[f"G{i+1}"] = generation["candidate_hash"]
    labels = world.theorems[3]
    if len(labels) != len(set(labels)) or len(labels) != 157 or len(hashes) != 5:
        raise ValueError("unexpected set-theory panel or expert count")
    splits = []
    for source, expected in ((shadow["final"], labels[:48]), (portfolio["rows"], labels[48:])):
        check_panel(world, source, expected, hashes)
        rows = []
        for row in source:
            stmt = world.db.assertions[row["label"]]
            conclusion = stmt.stmt[1:]  # Exclude the assertion typecode.
            outcomes = [row["arms"][key] for key in hashes]
            loss = [int(a["proof"] is None) + min(a["units"], 3000) / 3000000 for a in outcomes]
            rows.append(dict(label=row["label"], x=[len(stmt.essentials), len(conclusion),
                                                    len(stmt.floats), len(set(conclusion))], loss=loss))
        splits.append(rows)
    return splits, world.sha


def evaluate(train, test, *, proof):
    policies = learn(train)
    test_labels = [row["label"] for row in test]
    decisions = [[choose(policy, row["x"]) for policy in policies] for row in test]
    values = [[row["loss"][action] for action in selected] for row, selected in zip(test, decisions)]
    if proof:
        # The secondary cost term is at most .001, so a success is unambiguous.
        values = [[int(loss < 1) for loss in row] for row in values]
    columns = list(zip(*values))
    scores = [sum(col) if proof else math.fsum(col) / len(col) for col in columns]
    adjacent = []
    for previous, current in zip(columns, columns[1:]):
        improved, regressed = [], []
        for label, old, new in zip(test_labels, previous, current):
            if old == new:
                continue
            better = new > old if proof else new < old
            (improved if better else regressed).append(label)
        adjacent.append(dict(improved=improved, regressed=regressed,
                             tied=len(test) - len(improved) - len(regressed)))
    return dict(train_labels=[row["label"] for row in train], test_labels=test_labels, policies=policies,
                decisions=decisions, scores=scores, adjacent=adjacent)


def run(forecast_path):
    forecast = json.loads(forecast_path.read_text(encoding="utf-8"))
    if forecast != build_forecast():
        raise ValueError("forecast traces differ from a rebuild of the pinned M4 files")
    train, test = forecast["train"], forecast["test"]
    labels = [row["label"] for row in train + test]
    if len(train) != 192 or len(test) != 128 or len(set(labels)) != 320:
        raise ValueError("forecast splits differ from protocol")
    if any(len(r["x"]) != 4 or len(r["loss"]) != 5 or
           not all(math.isfinite(v) for v in r["x"] + r["loss"]) for r in train + test):
        raise ValueError("invalid forecast feature or action losses")
    proof_splits, corpus = proof_dataset()
    proofs = evaluate(*proof_splits, proof=True)
    forecasts = evaluate(train, test, proof=False)
    p, f = proofs["scores"], forecasts["scores"]
    joint = [p[i+1] > p[i] and f[i+1] < f[i] for i in range(4)]
    return dict(proof=proofs, forecast=forecasts, proof_corpus=corpus,
                forecast_provenance=forecast["provenance"], joint_transitions=joint,
                success=p[-1] > p[0] and f[-1] < f[0] and any(a and b for a, b in zip(joint, joint[1:])))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forecast", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f"output exists: {args.out}")
    sys.setrecursionlimit(20000)
    result = run(args.forecast)
    with args.out.open("x", encoding="utf-8", newline="\n") as dest:
        json.dump(result, dest, separators=(",", ":"), allow_nan=False)
        dest.write("\n")
