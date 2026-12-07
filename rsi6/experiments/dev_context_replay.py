"""Development-only premise ordering from a chain's own checked proofs."""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import json
from pathlib import Path
from time import process_time

from rsi6.experiments.dev_proof_m import World
from rsi6.kernel.problem import Meter
from rsi6.learner.design_x import XModel
from rsi6.learner.typed import TypedXProver


def shape(tree):
    if not isinstance(tree, tuple):
        return ()
    return (tree[0], *(child[0] if isinstance(child, tuple) else None for child in tree[1:]))


class Memory:
    def __init__(self):
        self.global_counts = Counter()
        self.context_counts = defaultdict(Counter)
        self.accepted = set()

    def accept(self, db, label, proof):
        if label in self.accepted:
            raise ValueError("duplicate proof")
        if not db.verify(label, proof):
            raise ValueError("unverified proof")
        key = shape(db.parse("wff", db.assertions[label].stmt[1:]))
        premises = {p for p in proof if p in db.assertions and db.assertions[p].typecode == "|-"}
        self.global_counts.update(premises)
        self.context_counts[key].update(premises)
        self.accepted.add(label)


class ReplayProver(TypedXProver):
    """One target per instance. The empty model gives all premises equal cost."""

    def __init__(self, db, library, memory, key, contextual):
        super().__init__(db, library, XModel(), record=False)
        self.global_counts = memory.global_counts
        self.local_counts = memory.context_counts.get(key, {}) if contextual else {}
        self.orders = {}

    def _ordered(self, g, substitutions, ctx):
        cands, costs, order, codes = super()._ordered(g, substitutions, ctx)
        head = g[0] if isinstance(g, tuple) else None
        if head not in self.orders:
            self.orders[head] = sorted(order, key=lambda i: (
                -self.local_counts.get(cands[i].label, 0), -self.global_counts[cands[i].label]))
        return cands, costs, self.orders[head], codes


def attempt(world, label, memory, arm, budget):
    db = world.db
    key = shape(db.parse("wff", db.assertions[label].stmt[1:]))
    library = world.library(label)
    prover = (TypedXProver(db, library, XModel(), record=False) if arm == "warmup"
              else ReplayProver(db, library, memory, key, arm != "global"))
    meter = Meter(budget)
    before = len(memory.accepted)
    proof = prover.prove(label, meter)
    if proof is not None:
        if arm == "frozen":
            if not db.verify(label, proof):
                raise ValueError("unverified proof")
        else:
            memory.accept(db, label, proof)
    return dict(label=label, proved=proof is not None, units=meter.used,
                prior_proofs=before, proof=proof)


def run():
    world = World()
    if world.sha != "6fe2ae61cb7ef74da2be30b3fbfc64f144c4e09bf502ff7570d6975d28290293":
        raise ValueError("unexpected set.mm digest")
    memory = Memory()
    warm = [attempt(world, label, memory, "warmup", 3000) for label in world.theorems[0][:24]]
    result = dict(setmm_sha256=world.sha, budget=3000, warmup=warm, arms={})
    for arm in ("global", "context", "frozen"):
        state = deepcopy(memory)
        start = process_time()
        rows = [attempt(world, label, state, arm, 3000) for label in world.theorems[1][:32]]
        result["arms"][arm] = dict(rows=rows, proved=sum(r["proved"] for r in rows),
                                   units=sum(r["units"] for r in rows),
                                   cpu_seconds=process_time() - start)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    result = run()
    with args.out.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
