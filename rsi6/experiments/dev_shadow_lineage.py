"""Advance four proof-learning candidates and measure every parent-child transition."""
import argparse
import json
import sys
from pathlib import Path

from rsi6.experiments.dev_anchored_chain import evaluate, model_hash
from rsi6.experiments.dev_proof_m import World
from rsi6.experiments.dev_shape_transfer import PACKAGE, attempt
from rsi6.learner.anchored_update import fit_child
from rsi6.learner.design_x import XModel


def run():
    world = World()
    chain = json.loads((PACKAGE / "runs/dev-proof-p-chain.json").read_text())
    if chain["set.mm sha256"] != world.sha:
        raise ValueError("corpus hash mismatch")
    seed = XModel.from_state(chain["generations"]["M3"]["model_state"])
    auxiliary, uniqueness, set_theory = world.theorems[1:4]
    panel = (auxiliary[320:] + uniqueness[48:])[:128]
    final = set_theory[:48]
    earlier = set(auxiliary[:320] + uniqueness[:48])
    if len(set(panel + final)) != 176 or earlier.intersection(panel + final):
        raise ValueError("incomplete or overlapping shadow panels")

    lineage = [seed]
    result = {"corpus": world.sha, "seed_hash": model_hash(seed), "generations": []}
    for start in range(0, 128, 32):
        parent = lineage[-1]
        train, events = [], []
        for label in panel[start:start + 16]:
            proof, units, observed = attempt(world, label, parent, record=True)
            train.append({"label": label, "arms": {"parent": {"units": units, "proof": proof}}})
            if proof is not None:
                events.extend((codes, index, label) for codes, index in observed)
        candidate = fit_child(parent, events)
        lineage.append(candidate)
        audit = evaluate(world, panel[start + 16:start + 32],
                         {"parent": parent, "candidate": candidate, "seed": seed})
        result["generations"].append(dict(train=train, audit=audit, parent_hash=model_hash(parent),
                                          candidate_hash=model_hash(candidate)))
        print(f"Finished G{len(lineage) - 1} with {len(events)} training events.", flush=True)

    result["final"] = evaluate(world, final, {f"G{i}": model for i, model in enumerate(lineage)})
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    sys.setrecursionlimit(20000)
    if args.out.exists():
        parser.error(f"output exists: {args.out}")
    result = run()
    with args.out.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, separators=(",", ":"))
        out.write("\n")
