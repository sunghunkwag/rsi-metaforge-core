"""Measure an append-only bank of verified proof templates across four cohorts."""
import argparse
import json
import sys
from pathlib import Path

from rsi6.experiments.dev_proof_m import World
from rsi6.experiments.dev_shape_transfer import PACKAGE
from rsi6.learner.proof_templates import TemplateBank


def run():
    world = World()
    archive = json.loads((PACKAGE / "results/anchored_generations/chain.json").read_text())
    if archive["corpus"] != world.sha or len(archive["generations"]) != 4:
        raise ValueError("corpus or generation count mismatch")
    aux, uniqueness, set_theory = world.theorems[1:4]
    cohorts, training_labels = [], []
    for i, generation in enumerate(archive["generations"]):
        expected = aux[80*i:80*i + 32]
        train = generation["train"]
        if len(expected) != 32 or [r["label"] for r in train] != expected:
            raise ValueError(f"unexpected training cohort {i + 1}")
        training_labels.extend(expected)
        cohort = []
        for row in train:
            label, proof = row["label"], row["arms"]["parent"]["proof"]
            if proof is not None:
                if not world.db.verify(label, proof):
                    raise ValueError(f"invalid training proof for {label}")
                cohort.append((label, proof))
        cohorts.append(cohort)

    panels = (("auxiliary", aux[272:]), ("uniqueness", uniqueness), ("set_theory", set_theory))
    rows = [dict(label=label, section=section, stages=[]) for section, labels in panels for label in labels]
    targets = {r["label"] for r in rows}
    order = world.db.assertions
    if (not rows or len(targets) != len(rows) or targets.intersection(training_labels)
            or min(order[l].index for l in targets) <= max(order[l].index for l in training_labels)):
        raise ValueError("target panel overlaps or precedes training")

    bank = TemplateBank(world.db)
    for stage in range(5):
        if stage:
            for label, proof in cohorts[stage - 1]:
                bank.add(label, proof)
        for row in rows:
            label = row["label"]
            proof, units = bank.try_prove(label, budget=3000)
            if not 0 <= units <= 3000:
                raise ValueError(f"budget violation for {label}")
            if proof is not None:
                if not world.db.verify(label, proof):
                    raise ValueError(f"invalid template proof for {label}")
                proof = list(proof)
            result = dict(proof=proof, units=units)
            prior = row["stages"]
            if prior and prior[-1]["proof"] is not None and prior[-1] != result:
                raise ValueError(f"previously solved {label} changed proof or cost at G{stage}")
            prior.append(result)
        print(f"Checked G{stage} on {len(rows)} targets", flush=True)
    return dict(corpus=world.sha, training=[{"labels": [l for l, _ in cohort]} for cohort in cohorts],
                rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    sys.setrecursionlimit(20000)
    if args.out.exists():
        parser.error(f"output exists: {args.out}")
    record = run()
    with args.out.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(record, out, separators=(",", ":"))
        out.write("\n")
