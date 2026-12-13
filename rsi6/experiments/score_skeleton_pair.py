"""Replay the literal proof bank and score the preregistered yearly/quarterly pairing."""
import argparse
import json
import sys
from pathlib import Path

from rsi6.experiments.audit_skeleton_transfer import audit
from rsi6.experiments.cross_domain_forecasts import build
from rsi6.experiments.dev_two_domain import evaluate


def run(proof_path, forecast_path):
    proof = audit(proof_path)
    if proof["targets"] != 256:
        raise ValueError("the literal-skeleton study requires its 256-target panel")
    forecast = json.loads(forecast_path.read_text(encoding="utf-8"))
    if forecast != build(slow_frequencies=True):
        raise ValueError("forecast traces differ from the pinned yearly and quarterly panel")
    result = evaluate(forecast["train"], forecast["test"], proof=False)
    p, f = proof["solved"], result["scores"]
    joint = [p[i + 1] > p[i] and f[i + 1] < f[i] for i in range(4)]
    # The empty bank at G0 makes the first transition ineligible under this protocol.
    consecutive = (joint[1] and joint[2]) or (joint[2] and joint[3])
    return dict(proof_solved=p, proof_targets=proof["targets"], control_solved=proof["control_solved"],
                forecast=result, forecast_provenance=forecast["provenance"], joint_transitions=joint,
                first_eligible_transition="G1->G2", success=consecutive and p[-1] > p[0] and f[-1] < f[0])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("--proof", "--forecast", "--out"):
        parser.add_argument(option, type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f"output exists: {args.out}")
    sys.setrecursionlimit(20000)
    record = run(args.proof, args.forecast)
    with args.out.open("x", encoding="utf-8", newline="\n") as output:
        json.dump(record, output, allow_nan=False, separators=(",", ":"))
        output.write("\n")
