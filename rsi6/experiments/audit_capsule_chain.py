"""Rebuild the capsule bank and replay each committed search extension."""
import argparse
import json
import sys
from pathlib import Path

from rsi6.experiments.audit_anchored_chain import consecutive_gains
from rsi6.experiments.dev_proof_m import World
from rsi6.learner.proof_capsules import CapsuleBank


def check_observation(db, label, observation):
    proof, used = observation["proof"], observation["units"]
    if type(used) not in (int, float) or not 0 <= used <= 3000 or int(used) != used:
        raise ValueError(f"invalid meter reading for {label}")
    if proof is not None and (not isinstance(proof, list) or not proof or not db.verify(label, proof)):
        raise ValueError(f"invalid proof of {label}")
    return proof, int(used)


def audit(path):
    world = World()
    record = json.loads(path.read_text(encoding="utf-8"))
    archive = Path(__file__).resolve().parents[1] / "results/anchored_generations/chain.json"
    chain = json.loads(archive.read_text(encoding="utf-8"))
    if record["corpus"] != world.sha or chain["corpus"] != world.sha or len(chain["generations"]) != 4:
        raise ValueError("corpus or number of training rounds differs")

    aux, uniqueness, sets = world.theorems[1:4]
    sections = {"auxiliary": aux[272:], "uniqueness": uniqueness, "set_theory": sets}
    targets = [(label, section) for section, labels in sections.items() for label in labels]
    if (len({label for label, _ in targets}) != 389 or len(targets) != 389
            or targets != [(r["label"], r["section"]) for r in record["rows"]]):
        raise ValueError("wrong target set, partition or order")
    earliest = min(world.db.assertions[label].index for label, _ in targets)
    bank = CapsuleBank(world)
    sizes = [len(bank)]
    for i, generation in enumerate(chain["generations"]):
        training = generation["train"]
        if [r["label"] for r in training] != aux[80 * i:80 * i + 32]:
            raise ValueError(f"unexpected training block in round {i + 1}")
        for row in training:
            label = row["label"]
            if world.db.assertions[label].index >= earliest:
                raise ValueError(f"training label {label} is not earlier than evaluation")
            proof = row["arms"]["parent"]["proof"]
            if proof is not None:
                if not world.db.verify(label, proof):
                    raise ValueError(f"invalid training proof of {label}")
                bank.add(label, proof)
        sizes.append(len(bank))
    if record["bank_sizes"] != sizes:
        raise ValueError("capsule counts differ from the rebuilt bank")

    solved = [set() for _ in sizes]
    stage_caps = [min(3000, 1000 + 25 * n) for n in sizes]
    control_at_stage_cap = [0] * len(sizes)
    costs = {name: [0] * len(sizes) for name in sections}
    control, control_units = set(), 0
    for row in record["rows"]:
        label, stages = row["label"], row["stages"]
        if len(stages) != len(sizes):
            raise ValueError(f"missing stages for {label}")
        full, full_used = check_observation(world.db, label, row["control"])
        if full is not None:
            control.add(label)
        control_units += full_used
        proof, spent = (full if full_used <= 1000 else None), min(full_used, 1000)
        for i, stage in enumerate(stages):
            if full is not None and full_used <= stage_caps[i]:
                control_at_stage_cap[i] += 1
            if i and proof is None and spent < 3000:
                proof, additional = bank.extend_search(label, sizes[i - 1], sizes[i], 3000 - spent)
                if not 0 <= additional <= 3000 - spent:
                    raise ValueError(f"invalid replay cost at {label}, G{i}")
                spent += additional
            if check_observation(world.db, label, stage) != (proof, spent):
                raise ValueError(f"search replay or retention mismatch at {label}, G{i}")
            if proof is not None:
                solved[i].add(label)
            costs[row["section"]][i] += int(spent)

    counts = [len(s) for s in solved]
    return dict(targets={name: len(labels) for name, labels in sections.items()}, bank_sizes=sizes,
                solved=counts, solved_by_section={name: [len(s.intersection(labels)) for s in solved]
                                                  for name, labels in sections.items()},
                units=[sum(col) for col in zip(*costs.values())], units_by_section=costs,
                new_labels=[sorted(solved[i] - solved[i - 1]) for i in range(1, len(solved))],
                control_solved=len(control), control_units=control_units,
                stage_caps=stage_caps, control_at_stage_cap=control_at_stage_cap,
                control_by_section={name: len(control.intersection(labels)) for name, labels in sections.items()},
                final_vs_control=dict(gained=sorted(solved[-1] - control), lost=sorted(control - solved[-1]),
                                      net=len(solved[-1]) - len(control)),
                success=consecutive_gains([counts[i] - counts[i - 1] for i in (2, 3, 4)]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    sys.setrecursionlimit(20000)
    print(json.dumps(audit(parser.parse_args().record), indent=2))
