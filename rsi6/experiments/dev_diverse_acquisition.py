"""Evaluate conditional overrides for fixed-budget guarded proof search and forecasting."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

from rsi6.experiments.cross_domain_forecasts import build as build_forecast
from rsi6.experiments.dev_proof_m import World
from rsi6.experiments.dev_two_domain import evaluate
from rsi6.experiments.diverse_proof_traces import BUDGET, SALT


def capped(arm, cap):
    return arm["proof"] is not None and arm["units"] <= cap, min(arm["units"], cap)


def scheduled(arms):
    """One full M3 action followed by four alternative independent restart schedules."""
    outcomes = [capped(arms[0], BUDGET)]
    prefix_solved, prefix_cost = capped(arms[0], 400)
    for specialist in arms[1:]:
        if prefix_solved:
            outcomes.append((True, prefix_cost))
        else:
            solved, units = capped(specialist, 800)
            outcomes.append((solved, prefix_cost + units))
    return outcomes


def proof_data(record):
    world = World()
    experts = ["M3", "fit3", "hyps", "age", "mixed"]
    if (record["corpus"] != world.sha or record["budget"] != BUDGET
            or record["actions"] != experts or record["selection_salt"] != SALT):
        raise ValueError("wrong diverse proof trace provenance")
    expected = sorted(world.theorems[2], key=lambda name: hashlib.sha256((SALT + name).encode()).digest())
    splits = []
    for rows, labels in ((record["train"], expected[:48]), (record["test"], expected[48:])):
        if [r["label"] for r in rows] != labels or len(expected) != 125:
            raise ValueError("incorrect uniqueness split or order")
        encoded = []
        for row in rows:
            label, arms = row["label"], row["arms"]
            stmt = world.db.assertions[label]
            conclusion = stmt.stmt[1:]
            features = [len(stmt.essentials), len(conclusion), len(stmt.floats), len(set(conclusion))]
            if row["x"] != features or len(arms) != len(experts):
                raise ValueError(f"features or arms differ for {label}")
            for arm in arms:
                if type(arm["units"]) is not int or not 0 <= arm["units"] <= BUDGET:
                    raise ValueError(f"invalid performed units for {label}")
                proof = arm["proof"]
                if proof is not None and (not proof or not world.db.verify(label, proof)):
                    raise ValueError(f"kernel rejected an explicit proof for {label}")
            choices = scheduled(arms)
            encoded.append(dict(label=label, x=features,
                                loss=[int(not ok) + used / 1200000 for ok, used in choices],
                                units=[used for _, used in choices]))
        splits.append(encoded)
    return splits


def run(proof_path, forecast_path):
    trace = json.loads(proof_path.read_text(encoding="utf-8"))
    training, testing = proof_data(trace)
    forecast = json.loads(forecast_path.read_text(encoding="utf-8"))
    if forecast != build_forecast(offset=160):
        raise ValueError("M4 traces differ from a rebuild on the follow-up split")
    proof_result = evaluate(training, testing, proof=True)
    forecast_result = evaluate(forecast["train"], forecast["test"], proof=False)
    ps, fs = proof_result["scores"], forecast_result["scores"]
    joint = [ps[i+1] > ps[i] and fs[i+1] < fs[i] for i in range(4)]

    proof_result["action_names"] = ["M3"] + ["M3_400_then_" + name for name in trace["actions"][1:]]
    proof_result["fixed_action_successes"] = [sum(row["loss"][i] < 1 for row in testing) for i in range(5)]
    proof_result["full_specialist_successes"] = {
        name: sum(row["arms"][i]["proof"] is not None for row in trace["test"])
        for i, name in enumerate(trace["actions"])}
    proof_result["units"] = [sum(row["units"][acts[i]] for row, acts in zip(testing, proof_result["decisions"]))
                             for i in range(5)]
    proof_result["section"] = "uniqueness"
    forecast_result["action_names"] = forecast["provenance"]["actions"]
    forecast_result["fixed_action_smape"] = [
        math.fsum(row["loss"][i] for row in forecast["test"]) / len(forecast["test"]) for i in range(5)]
    forecast_result["smape_by_frequency"] = {}
    for prefix, name in (("H", "Hourly"), ("W", "Weekly")):
        pairs = [(row, choices) for row, choices in zip(forecast["test"], forecast_result["decisions"])
                 if row["label"].startswith(prefix)]
        if len(pairs) != 64:
            raise ValueError(f"incorrect M4 follow-up sample size for {name}")
        forecast_result["smape_by_frequency"][name] = [
            math.fsum(row["loss"][choices[i]] for row, choices in pairs) / len(pairs) for i in range(5)]
    return dict(proof=proof_result, forecast=forecast_result, proof_corpus=trace["corpus"],
                proof_selection_salt=SALT, forecast_provenance=forecast["provenance"],
                joint_transitions=joint, success=ps[-1] > ps[0] and fs[-1] < fs[0]
                and any(a and b for a, b in zip(joint, joint[1:])))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("--forecast", "--proof", "--out"):
        parser.add_argument(flag, required=True, type=Path)
    args = parser.parse_args()
    sys.setrecursionlimit(20000)
    if args.out.exists():
        parser.error(f"output exists: {args.out}")
    result = run(args.proof, args.forecast)
    with args.out.open("x", encoding="utf-8", newline="\n") as output:
        json.dump(result, output, allow_nan=False, separators=(",", ":"))
        output.write("\n")
