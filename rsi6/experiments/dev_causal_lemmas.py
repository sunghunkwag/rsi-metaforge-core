"""Grow a closed library from verified proofs and test the cost of removing its lemmas."""
import argparse
import json
import sys
from pathlib import Path
from time import process_time

from rsi6.experiments.dev_proof_m import World
from rsi6.experiments.dev_proof_p import earlier
from rsi6.experiments.dev_shape_filter import PACKAGE
from rsi6.kernel.problem import Meter
from rsi6.learner.design_x import XModel
from rsi6.learner.lemma_join import try_lemmas
from rsi6.learner.shape_filter import ShapeFilteredProver


BUDGET = 1000
JOIN_LIMIT = 100


class FrozenLibrary:
    """The public background plus the verified acquisitions of finished blocks."""

    def __init__(self, world, background, bank):
        self.world = world
        self.bank = dict(bank)
        self.library = earlier(background, len(world.db.order))
        for entry in self.bank.values():
            self.library.add(entry)

    def attempt(self, label, model):
        db = self.world.db
        start = process_time()
        limit = db.assertions[label].index
        allowed = earlier(self.library, limit)
        rules = [e for e in self.bank.values() if e.index < limit]
        proof, join_units = try_lemmas(db, label, rules, limit=JOIN_LIMIT)
        if not 0 <= join_units <= JOIN_LIMIT:
            raise ValueError(f"invalid join meter for {label}")
        source = "join" if proof is not None else None
        remaining = BUDGET - join_units
        search_units = 0
        if proof is None:
            meter = Meter(remaining)
            proof = ShapeFilteredProver(db, allowed, model, record=False).prove(label, meter)
            search_units = int(min(meter.used, remaining))
            if proof is not None:
                source = "search"
        deps = []
        if proof is not None:
            if not db.verify(label, proof):
                raise ValueError(f"kernel rejected {label}")
            for token in proof:
                assertion = db.assertions.get(token)
                if assertion and assertion.typecode == "|-" and token not in allowed.entries:
                    raise ValueError(f"{label} cited ineligible statement {token}")
            deps = sorted(self.bank.keys() & set(proof))
        return dict(proof=proof, dependencies=deps, source=source, join_units=join_units,
                    units=join_units + search_units, cpu_seconds=process_time() - start)


def run():
    world = World()
    seed = json.loads((PACKAGE / "runs/dev-proof-p-chain.json").read_text(encoding="utf-8"))
    if seed["set.mm sha256"] != world.sha:
        raise ValueError("M3 training corpus mismatch")
    model = XModel.from_state(seed["generations"]["M3"]["model_state"])
    panel = world.theorems[1][:192]
    if len(set(panel)) != 192:
        raise ValueError("expected 192 distinct auxiliary targets")
    cutoff = world.db.assertions[panel[0]].index
    background = earlier(world.full, cutoff)
    for entry in world.full.entries.values():
        if entry.index >= cutoff and world.db.assertions[entry.label].kind == "a":
            background.add(entry)
    generations = [FrozenLibrary(world, background, {})]
    training = []
    for first in range(0, 128, 32):
        parent = generations[-1]
        cohort = [dict(label=l, **parent.attempt(l, model)) for l in panel[first:first + 32]]
        admitted = {row["label"]: world.full.entries[row["label"]]
                    for row in cohort if row["proof"] is not None}
        generations.append(FrozenLibrary(world, background, parent.bank | admitted))
        training.append(cohort)
        print(f"G{len(training)} admitted {len(admitted)} proofs", flush=True)

    rows = []
    final = generations[-1]
    for i, label in enumerate(panel[128:], 1):
        arms = {f"G{g}": lib.attempt(label, model) for g, lib in enumerate(generations)}
        mask = arms["G4"]["dependencies"]
        reduced = final
        if mask:
            reduced = FrozenLibrary(world, background, {k: v for k, v in final.bank.items() if k not in mask})
        masked = reduced.attempt(label, model)
        if not mask and (masked["units"], masked["proof"]) != (arms["G4"]["units"], arms["G4"]["proof"]):
            raise ValueError(f"empty-mask replay differs for {label}")
        rows.append(dict(label=label, arms=arms, mask=mask, masked=masked))
        if i % 16 == 0:
            print(f"{i}/64 evaluation targets", flush=True)
    return dict(corpus=world.sha, budget=BUDGET, join_limit=JOIN_LIMIT, background_cutoff=cutoff,
                bank_sizes=[len(g.bank) for g in generations], train=training, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f"output exists: {args.out}")
    sys.setrecursionlimit(20000)
    result = run()
    with args.out.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, separators=(",", ":"))
        out.write("\n")
