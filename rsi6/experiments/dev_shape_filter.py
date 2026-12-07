"""Paired, first-sight proof search on an already opened development section."""
import argparse
import json
import sys
from pathlib import Path
from time import process_time

from rsi6.experiments.dev_proof_m import World
from rsi6.kernel.problem import Meter
from rsi6.learner.design_x import XModel
from rsi6.learner.shape_filter import ShapeFilteredProver
from rsi6.learner.typed import TypedXProver


PACKAGE = Path(__file__).resolve().parents[1]


def run(reverse=False):
    world = World()
    with (PACKAGE / "runs" / "dev-proof-p-chain.json").open() as source:
        chain = json.load(source)
    if chain["set.mm sha256"] != world.sha:
        raise ValueError("development corpus does not match the training record")
    model_state = chain["generations"]["M3"]["model_state"]
    arms = [("baseline", TypedXProver), ("filtered", ShapeFilteredProver)]
    results = {}
    for arm, prover_type in (reversed(arms) if reverse else arms):
        model = XModel.from_state(model_state)
        rows = []
        start = process_time()
        for label in world.theorems[1][:64]:
            meter = Meter(3000)
            prover = prover_type(world.db, world.library(label), model, record=False)
            proof = prover.prove(label, meter)
            if proof is not None and not world.db.verify(label, proof):
                raise ValueError(f"kernel rejected {label}")
            rows.append(dict(label=label, units=meter.used, proof=proof))
        results[arm] = dict(rows=rows, cpu_seconds=process_time() - start)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reverse", action="store_true")
    args = parser.parse_args()
    sys.setrecursionlimit(20000)
    results = run(args.reverse)
    with args.out.open("x", encoding="utf-8") as dest:
        json.dump(results, dest, indent=1)
        dest.write("\n")
