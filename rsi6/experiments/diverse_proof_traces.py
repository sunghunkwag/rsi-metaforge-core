"""Measure five premise selectors on individually metered uniqueness theorems."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

from rsi6.experiments.dev_proof_m import World
from rsi6.experiments.dev_shape_transfer import PACKAGE
from rsi6.kernel.problem import Meter
from rsi6.learner.design_x import XModel
from rsi6.learner.shape_filter import ShapeFilteredProver


BUDGET = 1200
SALT = "cross-diverse-v1|"
WEIGHTS = {("fit3",): [0, 1, 2, 3, 4, 5, 6, -4],
           ("hyps",): [2, 0, -2, -4],
           ("age",): [4, 3, 2, 1, 0, -1, -2]}


def models(m3):
    experts = {"M3": m3}
    for key, weights in WEIGHTS.items():
        experts[key[0]] = XModel(specs=[key], weights={key: weights}, eps=m3.eps, floor=m3.floor)
    experts["mixed"] = XModel(specs=list(WEIGHTS), weights=WEIGHTS, eps=m3.eps, floor=m3.floor)
    return experts


def run():
    world = World()
    chain = json.loads((PACKAGE / "runs/dev-proof-p-chain.json").read_text(encoding="utf-8"))
    if chain["set.mm sha256"] != world.sha:
        raise ValueError("corpus does not match M3's training record")
    experts = models(XModel.from_state(chain["generations"]["M3"]["model_state"]))
    panel = sorted(world.theorems[2], key=lambda label: hashlib.sha256((SALT + label).encode()).digest())
    if len(panel) != 125 or len(set(panel)) != 125:
        raise ValueError("unexpected uniqueness panel")

    rows = []
    for i, label in enumerate(panel, 1):
        library = world.library(label)
        stmt = world.db.assertions[label]
        conclusion = stmt.stmt[1:]
        x = [len(stmt.essentials), len(conclusion), len(stmt.floats), len(set(conclusion))]
        arms = []
        for model in experts.values():
            meter = Meter(BUDGET)
            prover = ShapeFilteredProver(world.db, library, model, record=False)
            proof = prover.prove(label, meter)
            if proof is not None and not world.db.verify(label, proof):
                raise ValueError(f"kernel refused a proof of {label}")
            if not 0 <= meter.used <= BUDGET + (proof is None):
                raise ValueError(f"meter violated its limit on {label}")
            arms.append(dict(proof=proof, units=int(min(meter.used, BUDGET))))
        rows.append(dict(label=label, x=x, arms=arms))
        if i % 24 == 0:
            print(f"{i}/{len(panel)} targets checked", flush=True)
    return dict(corpus=world.sha, budget=BUDGET, selection_salt=SALT,
                actions=list(experts), models={name: model.state() for name, model in experts.items()},
                train=rows[:48], test=rows[48:])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f"output exists: {args.out}")
    sys.setrecursionlimit(20000)
    result = run()
    with args.out.open("x", encoding="utf-8", newline="\n") as dest:
        json.dump(result, dest, allow_nan=False, separators=(",", ":"))
        dest.write("\n")
