"""Rebuild the template archive from checked training proofs and replay each stage."""
import argparse
import json
import sys
from pathlib import Path

from rsi6.experiments.audit_anchored_chain import consecutive_gains
from rsi6.experiments.dev_proof_m import World
from rsi6.learner.proof_templates import TemplateBank


def audit(path):
    world = World()
    record = json.loads(path.read_text(encoding="utf-8"))
    chain_path = Path(__file__).resolve().parents[1] / "results/anchored_generations/chain.json"
    chain = json.loads(chain_path.read_text(encoding="utf-8"))
    if record["corpus"] != world.sha or chain["corpus"] != world.sha:
        raise ValueError("corpus does not match the training archive")
    if len(chain["generations"]) != 4 or len(record["training"]) != 4:
        raise ValueError("expected four generations of source proofs")

    aux, unique, sets = world.theorems[1:4]
    sections = {"auxiliary": aux[272:], "uniqueness": unique, "set_theory": sets}
    targets = [(label, section) for section, labels in sections.items() for label in labels]
    rows = record["rows"]
    if [(r["label"], r["section"]) for r in rows] != targets or len({x for x, _ in targets}) != len(targets):
        raise ValueError("wrong evaluation panel or ordering")
    earliest = min(world.db.assertions[label].index for label, _ in targets)
    training_blocks = []
    for i, generation in enumerate(chain["generations"]):
        training = generation["train"]
        if [r["label"] for r in training] != aux[80*i:80*i + 32]:
            raise ValueError(f"incorrect source block for G{i + 1}")
        block = []
        for row in training:
            label = row["label"]
            if world.db.assertions[label].index >= earliest:
                raise ValueError(f"training target {label} is not strictly earlier than the evaluation panel")
            proof = row["arms"]["parent"]["proof"]
            if proof is not None:
                if not world.db.verify(label, proof):
                    raise ValueError(f"invalid archived training proof for {label}")
                block.append((label, proof))
        if record["training"][i]["labels"] != [label for label, _ in block]:
            raise ValueError(f"source proof labels differ in G{i + 1}")
        training_blocks.append(block)

    bank = TemplateBank(world.db)
    counts = {section: [] for section in sections}
    costs = {section: [] for section in sections}
    previous = set()
    new_labels, bank_sizes = [], []
    for stage in range(5):
        if stage:
            for source, proof in training_blocks[stage - 1]:
                bank.add(source, proof)
        bank_sizes.append(len(bank))
        solved = set()
        units = dict.fromkeys(sections, 0)
        for row in rows:
            label = row["label"]
            if len(row["stages"]) != 5:
                raise ValueError(f"missing stage for {label}")
            observation = row["stages"][stage]
            proof, used = observation["proof"], observation["units"]
            if type(used) is not int or not 0 <= used <= 3000:
                raise ValueError(f"invalid template cost at {label}, G{stage}")
            if label in previous and observation != row["stages"][stage - 1]:
                raise ValueError(f"previously accepted proof or its cost changed at {label}, G{stage}")
            if proof is not None:
                if not isinstance(proof, list) or not proof or not world.db.verify(label, proof):
                    raise ValueError(f"invalid stored template proof at {label}, G{stage}")
                solved.add(label)
            if bank.try_prove(label, budget=3000) != (proof, used):
                raise ValueError(f"replay differs for {label}, G{stage}")
            units[row["section"]] += used
        for section, labels in sections.items():
            counts[section].append(len(solved.intersection(labels)))
            costs[section].append(units[section])
        new_labels.append(sorted(solved - previous))
        previous = solved
    totals = [sum(by_section) for by_section in zip(*counts.values())]
    later = set(unique + sets)
    return dict(targets={s: len(v) for s, v in sections.items()}, training_proofs=list(map(len, training_blocks)),
                templates=bank_sizes, solved_by_section=counts, solved=totals, units_by_section=costs,
                units=[sum(by_section) for by_section in zip(*costs.values())], new_labels=new_labels,
                later_section_labels=sorted(previous & later),
                success=consecutive_gains([totals[i] - totals[i-1] for i in (2, 3, 4)]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    args = parser.parse_args()
    sys.setrecursionlimit(20000)
    print(json.dumps(audit(args.record), indent=2))
