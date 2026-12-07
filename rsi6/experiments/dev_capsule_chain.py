"""Measure append-only proof search with learned micro-libraries on later statements."""
import argparse
import json
import sys
from pathlib import Path

from rsi6.experiments.dev_proof_m import World
from rsi6.experiments.dev_shape_transfer import PACKAGE
from rsi6.kernel.problem import Meter
from rsi6.learner.design_x import XModel
from rsi6.learner.proof_capsules import CapsuleBank
from rsi6.learner.shape_filter import ShapeFilteredProver


def build(world):
    archive = json.loads((PACKAGE / "results/anchored_generations/chain.json").read_text())
    if archive["corpus"] != world.sha or len(archive["generations"]) != 4:
        raise ValueError("unexpected training archive")
    bank, sizes, training = CapsuleBank(world), [0], []
    aux, uniqueness, set_theory = world.theorems[1:4]
    for i, generation in enumerate(archive["generations"]):
        expected = aux[i * 80:i * 80 + 32]
        if len(expected) != 32 or [r["label"] for r in generation["train"]] != expected:
            raise ValueError(f"wrong source cohort in round {i + 1}")
        training.extend(expected)
        for row in generation["train"]:
            proof = row["arms"]["parent"]["proof"]
            if proof is not None:
                bank.add(row["label"], proof)
        sizes.append(len(bank))
    sections = (("auxiliary", aux[272:]), ("uniqueness", uniqueness), ("set_theory", set_theory))
    panel = [(name, label) for name, labels in sections for label in labels]
    labels = {label for _, label in panel}
    order = world.db.assertions
    if (len(labels) != len(panel) or not panel or labels.intersection(training)
            or min(order[l].index for l in labels) <= max(order[l].index for l in training)):
        raise ValueError("target panel overlaps or precedes the training cohort")
    return bank, sizes, panel


def search(db, library, label, model, cap):
    meter = Meter(cap)
    proof = ShapeFilteredProver(db, library, model, record=False).prove(label, meter)
    if proof is not None and not db.verify(label, proof):
        raise ValueError(f"kernel rejected {label}")
    return dict(proof=proof, units=min(meter.used, cap))


def run():
    world = World()
    seed = json.loads((PACKAGE / "runs/dev-proof-p-chain.json").read_text())
    if seed["set.mm sha256"] != world.sha:
        raise ValueError("M3 training corpus mismatch")
    model = XModel.from_state(seed["generations"]["M3"]["model_state"])
    bank, sizes, panel = build(world)
    rows = []
    for i, (section, label) in enumerate(panel, 1):
        library = world.library(label)
        control = search(world.db, library, label, model, 3000)
        prefix = search(world.db, library, label, model, 1000)
        expected = dict(proof=control["proof"] if control["units"] <= 1000 else None,
                        units=min(1000, control["units"]))
        if prefix != expected:
            raise ValueError(f"live prefix disagrees with full-budget search for {label}")
        stages = [prefix]
        for start, stop in zip(sizes, sizes[1:]):
            prev = stages[-1]
            left = 3000 - prev["units"]
            if prev["proof"] is not None or left == 0:
                stages.append(prev)
                continue
            proof, used = bank.extend_search(label, start, stop, int(left))
            if not 0 <= used <= min(left, 25 * (stop - start)):
                raise ValueError(f"capsule budget exceeded for {label}")
            if proof is not None and not world.db.verify(label, proof):
                raise ValueError(f"kernel rejected capsule proof of {label}")
            stages.append(dict(proof=proof, units=prev["units"] + used))
        rows.append(dict(label=label, section=section, control=control, stages=stages))
        if i % 32 == 0:
            print(f"{i}/{len(panel)} targets", flush=True)
    return dict(corpus=world.sha, bank_sizes=sizes, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f"output exists: {args.out}")
    sys.setrecursionlimit(20000)
    result = run()
    with args.out.open("x", encoding="utf-8", newline="\n") as output:
        json.dump(result, output, separators=(",", ":"))
        output.write("\n")
