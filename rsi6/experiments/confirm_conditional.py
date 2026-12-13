"""A single fixed-window replication of the conditional update rule."""
import argparse
import json
from pathlib import Path

from rsi6.experiments import conditional_update as study, rule_confirmation as inputs
from rsi6.experiments.replay_update import fingerprint
from rsi6.experiments.resume_latent_stream import save_new


FOLDER = study.FOLDER
STEPS = (1, 2, 3, 4, 5)


def passes(reading, key):
    transitions = reading["transitions"]
    if [t["generation"] for t in transitions] != list(range(1, 7)):
        raise ValueError("invalid checkpoint order")
    return reading["endpoint"][key] and all(transitions[i - 1][key] for i in STEPS)


def confirm():
    fit = json.loads((FOLDER / "rules.json").read_bytes())
    primary = json.loads((FOLDER / "scores.json").read_bytes())
    first = primary["reading"]
    if (primary["fit_digest"] != fit["digest"] or not passes(first, "joint_positive")
            or first["longest_common_streak"] != len(STEPS)):
        raise ValueError("original finding changed")
    code = fingerprint(["experiments/confirm_conditional.py", "experiments/rule_confirmation.py",
                        "results/update_rule_fix3/CONFIRMATION.md", "results/update_rule_fix3/scores.json"])
    result = study.evaluate(fit, inputs.load, inputs.IDS, inputs.INDICES, FOLDER, 308)
    new = result["reading"]
    keys = [f"{panel}/{domain}/{label}" for panel in ("A", "B")
            for domain in ("forecasting", "regression")
            for label in ("endpoint", *(f"G{i}-G{i - 1}" for i in STEPS))]
    corrected = all(new["holm"][prefix + k]["rejected"] for prefix in ("", "prior/") for k in keys)
    positive = passes(new, "joint_positive")
    return {**result, "confirmation_code": code, "fixed_window": {
        "from_generation": 0, "through_generation": 5, "passed": positive,
        "both_practical": all(passes(r, "joint_practical") for r in (first, new)),
        "both_significant": corrected and positive,
        "both_leave_one_out": all(passes(r, "joint_loo_positive") for r in (first, new))}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("choose an unused output file")
    save_new(args.out, confirm())
