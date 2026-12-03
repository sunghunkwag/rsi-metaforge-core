"""Paired next-generation ablation for the two filter-only development proofs."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

from rsi6.experiments.dev_proof_m import World
from rsi6.experiments.dev_shape_filter import PACKAGE
from rsi6.kernel.problem import Meter
from rsi6.learner.design_x import XModel, make
from rsi6.learner.shape_filter import ShapeFilteredProver


def attempt(world, label, model, record):
    meter = Meter(3000)
    prover = ShapeFilteredProver(world.db, world.library(label), model, record=record)
    proof = prover.prove(label, meter)
    if proof is not None and not world.db.verify(label, proof):
        raise ValueError(f"kernel rejected {label}")
    return proof, meter.used, prover.events


def run(output):
    world = World()
    chain = json.loads((PACKAGE / "runs/dev-proof-p-chain.json").read_text())
    archive = json.loads((PACKAGE / "results/shape_filter_dev/forward.json").read_text())
    if world.sha != chain["set.mm sha256"]:
        raise ValueError("corpus hash mismatch")
    parent = XModel.from_state(chain["generations"]["M3"]["model_state"])
    train, test = world.theorems[1][:64], world.theorems[1][64:]
    if not test or set(train) & set(test) or len(set(test)) != len(test):
        raise ValueError("invalid evaluation split")
    for arm in ("baseline", "filtered"):
        if [row["label"] for row in archive[arm]["rows"]] != train:
            raise ValueError(f"{arm} archive does not match training labels")

    shared, all_events, extra_labels = [], [], []
    for label, old, new in zip(train, archive["baseline"]["rows"], archive["filtered"]["rows"]):
        proof, units, events = attempt(world, label, parent, record=True)
        if proof != new["proof"] or units != new["units"]:
            raise ValueError(f"failed to replay archived filtered attempt for {label}")
        if old["proof"] is not None and proof is None:
            raise ValueError(f"baseline-only proof for {label}")
        if proof is None:
            continue
        rows = [(codes, index, label) for codes, index in events]
        all_events.extend(rows)
        if old["proof"] is None:
            extra_labels.append(label)
        else:
            shared.extend(rows)
    if set(extra_labels) != {"alrot3", "excom"}:
        raise ValueError(f"unexpected additional proofs: {extra_labels}")

    states = {"parent": parent.state()}
    for key, events in (("control", shared), ("augmented", all_events)):
        states[key] = make(events, start=parent.specs).state()
    models = {key: XModel.from_state(state) for key, state in states.items()}
    keys = list(models)
    meta = dict(corpus=world.sha, arms=keys, budget=3000, test_targets=len(test),
                extra_labels=extra_labels, control_events=len(shared), augmented_events=len(all_events),
                model_sha256={k: hashlib.sha256(json.dumps(v, sort_keys=True).encode()).hexdigest()
                              for k, v in states.items()})
    print(json.dumps(meta), flush=True)
    output.write(json.dumps(meta) + "\n")
    for i, label in enumerate(test):
        offset = i % len(keys)
        proofs, arms = [], {}
        for key in keys[offset:] + keys[:offset]:
            proof, units, _ = attempt(world, label, models[key], record=False)
            index = None
            if proof is not None:
                if proof not in proofs:
                    proofs.append(proof)
                index = proofs.index(proof)
            arms[key] = dict(units=units, proof_index=index)
        output.write(json.dumps(dict(label=label, arms=arms, proofs=proofs)) + "\n")
        if (i + 1) % 32 == 0:
            output.flush()
            print(f"{i + 1}/{len(test)} evaluated", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    sys.setrecursionlimit(20000)
    with args.out.open("x", encoding="utf-8", newline="\n") as out:
        run(out)
