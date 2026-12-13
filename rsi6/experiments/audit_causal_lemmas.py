"""Verify closed-library certificates and rerun nonempty deletion counterfactuals."""
import argparse
import json
import math
import sys
from pathlib import Path

from rsi6.experiments.dev_proof_m import World
from rsi6.experiments.dev_proof_p import earlier
from rsi6.experiments.dev_shape_filter import PACKAGE
from rsi6.kernel.problem import Meter
from rsi6.learner.design_x import XModel
from rsi6.learner.lemma_join import try_lemmas
from rsi6.learner.shape_filter import ShapeFilteredProver


def verify_row(world, label, row, bank, background, model=None):
    db = world.db
    proof, spent, joined = row["proof"], row["units"], row["join_units"]
    if (type(spent) is not int or type(joined) is not int or not 0 <= joined <= min(100, spent)
            or spent > 1000 or not math.isfinite(row["cpu_seconds"]) or row["cpu_seconds"] < 0):
        raise ValueError(f"invalid measured cost at {label}")
    if proof is not None:
        if not isinstance(proof, list) or not proof or not all(isinstance(t, str) and t != "(" for t in proof):
            raise ValueError(f"missing explicit normal proof at {label}")
        logical = {t for t in proof if t in db.assertions and db.assertions[t].typecode == "|-"}
        if logical - background - bank or any(db.assertions[t].index >= db.assertions[label].index for t in logical):
            raise ValueError(f"ineligible reference in {label}")
        if not db.verify(label, proof):
            raise ValueError(f"kernel rejected {label}")
    dependencies = sorted(bank.intersection(proof or []))
    if row["dependencies"] != dependencies:
        raise ValueError(f"incorrect dependencies for {label}")
    expected, cost = try_lemmas(db, label, (world.full.entries[t] for t in bank), limit=100)
    source = "join" if expected is not None else ("search" if proof is not None else None)
    if (source != row["source"] or cost != joined
            or (expected is not None and (proof != expected or spent != cost))):
        raise ValueError(f"join replay differs for {label}")
    if model is not None and expected is None:
        lib = earlier(world.full, db.assertions[label].index)
        # Rebuild the restricted library via its public insertion paths.
        restricted = type(lib)()
        for name, entry in lib.entries.items():
            if name in background or name in bank:
                restricted.add(entry)
        meter = Meter(1000 - cost)
        expected = ShapeFilteredProver(db, restricted, model, record=False).prove(label, meter)
        if expected != proof or cost + min(meter.used, meter.limit) != spent:
            raise ValueError(f"deletion search replay differs for {label}")


def longest_chain(paths, label, dependencies):
    return max((paths[t] for t in dependencies), key=len, default=[]) + [label]


def audit(path):
    world = World()
    data = json.loads(path.read_text(encoding="utf-8"))
    seed = json.loads((PACKAGE / "runs/dev-proof-p-chain.json").read_text(encoding="utf-8"))
    model = XModel.from_state(seed["generations"]["M3"]["model_state"])
    panel = world.theorems[1][:192]
    cutoff = world.db.assertions[panel[0]].index
    if (world.sha != data["corpus"] or world.sha != seed["set.mm sha256"] or data["background_cutoff"] != cutoff
            or data["budget"] != 1000 or data["join_limit"] != 100 or len(set(panel)) != 192
            or len(data["train"]) != 4 or [r["label"] for r in data["rows"]] != panel[128:]):
        raise ValueError("wrong corpus, split or budget")
    background = {k for k, e in world.full.entries.items() if e.index < cutoff or world.db.assertions[k].kind == "a"}
    banks, paths, training_dependencies = [set()], {}, []
    for i, rows in enumerate(data["train"]):
        if [r["label"] for r in rows] != panel[i * 32:(i + 1) * 32]:
            raise ValueError(f"wrong training cohort {i + 1}")
        admitted, dependent = set(), []
        for row in rows:
            label = row["label"]
            verify_row(world, label, row, banks[-1], background)
            if row["proof"] is not None:
                admitted.add(label)
                paths[label] = longest_chain(paths, label, row["dependencies"])
                if row["dependencies"]:
                    dependent.append(label)
        training_dependencies.append(dependent)
        banks.append(banks[-1] | admitted)
    if data["bank_sizes"] != list(map(len, banks)):
        raise ValueError("incorrect admission counts")
    stages = [f"G{i}" for i in range(5)]
    solved = [set() for _ in stages]
    units = [0] * len(stages)
    longest_test = []
    masked_lost, masked_survived = {}, []
    for row in data["rows"]:
        label = row["label"]
        if set(row["arms"]) != set(stages):
            raise ValueError(f"incomplete model panel for {label}")
        for i, stage in enumerate(stages):
            arm = row["arms"][stage]
            verify_row(world, label, arm, banks[i], background)
            units[i] += arm["units"]
            if arm["proof"] is not None:
                solved[i].add(label)
        final = row["arms"]["G4"]
        mask = row["mask"]
        if mask != final["dependencies"]:
            raise ValueError(f"incorrect deletion at {label}")
        reduced = banks[-1].difference(mask)
        masked = row["masked"]
        verify_row(world, label, masked, reduced, background, model if mask else None)
        if not mask:
            if any(masked[k] != final[k] for k in ("units", "join_units", "proof", "source", "dependencies")):
                raise ValueError(f"empty deletion changed result for {label}")
        else:
            chain = longest_chain(paths, label, mask)
            if len(chain) > len(longest_test):
                longest_test = chain
            if masked["proof"] is None:
                masked_lost[label] = dict(removed=mask, chain=chain)
            else:
                masked_survived.append(label)
    return dict(bank_sizes=data["bank_sizes"], training_dependent=training_dependencies,
                longest_training_chain=max(paths.values(), key=len, default=[]), longest_target_chain=longest_test,
                successes=list(map(len, solved)), units=units,
                adjacent=[dict(gained=sorted(b - a), lost=sorted(a - b)) for a, b in zip(solved, solved[1:])],
                final_vs_seed=dict(gained=sorted(solved[4] - solved[0]), lost=sorted(solved[0] - solved[4])),
                nonempty_masks=len(masked_lost) + len(masked_survived), lost_after_deletion=masked_lost,
                survived_after_deletion=masked_survived)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    sys.setrecursionlimit(20000)
    print(json.dumps(audit(parser.parse_args().record), indent=2))
