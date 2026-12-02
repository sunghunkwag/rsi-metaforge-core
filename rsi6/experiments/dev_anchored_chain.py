"""Four gated generations of parent-anchored learning from kernel-verified proofs."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

from rsi6.experiments.dev_proof_m import World
from rsi6.experiments.dev_shape_transfer import PACKAGE, attempt
from rsi6.learner.anchored_update import fit_child
from rsi6.learner.design_x import XModel


def model_hash(model):
    return hashlib.sha256(json.dumps(model.state(), sort_keys=True).encode()).hexdigest()


def evaluate(world, labels, models):
    # Rejected proposals can leave two generations with the same incumbent.
    unique = {model_hash(model): model for model in models.values()}
    aliases = {k: model_hash(model) for k, model in models.items()}
    rows = []
    for label in labels:
        outcomes = {}
        for key, model in unique.items():
            proof, units, _ = attempt(world, label, model, record=False)
            outcomes[key] = {"units": units, "proof": proof}
        rows.append({"label": label, "arms": {k: outcomes[v] for k, v in aliases.items()}})
    return rows


def passes_gate(rows):
    def tally(key):
        attempts = [r["arms"][key] for r in rows]
        return sum(a["proof"] is not None for a in attempts), sum(a["units"] for a in attempts)

    old, old_units = tally("parent")
    new, new_units = tally("candidate")
    return new > old or (old == new and 100 * new_units <= 95 * old_units)


def run():
    world = World()
    chain = json.loads((PACKAGE / "runs/dev-proof-p-chain.json").read_text())
    if chain["set.mm sha256"] != world.sha:
        raise ValueError("corpus hash mismatch")
    seed = XModel.from_state(chain["generations"]["M3"]["model_state"])
    panel, final = world.theorems[1][:320], world.theorems[2][:48]
    if len(set(panel)) != 320 or len(set(final)) != 48 or set(panel) & set(final):
        raise ValueError("incomplete or overlapping evaluation panel")

    lineage = [seed]
    result = {"corpus": world.sha, "seed_hash": model_hash(seed), "generations": []}
    for generation in range(4):
        parent = lineage[-1]
        start = 80 * generation
        train, events = [], []
        for label in panel[start:start + 32]:
            proof, units, observed = attempt(world, label, parent, record=True)
            train.append({"label": label, "arms": {"parent": {"units": units, "proof": proof}}})
            if proof is not None:
                events.extend((codes, index, label) for codes, index in observed)
        candidate = fit_child(parent, events)
        models = {"parent": parent, "candidate": candidate}
        gate = evaluate(world, panel[start + 32:start + 48], models)
        adopted = passes_gate(gate)
        lineage.append(candidate if adopted else parent)
        audit = evaluate(world, panel[start + 48:start + 80], {**models, "seed": seed})
        result["generations"].append(dict(train=train, gate=gate, audit=audit, adopted=adopted,
                                          parent_hash=model_hash(parent), candidate_hash=model_hash(candidate)))
        print(f"Round {generation + 1} finished. Training events {len(events)}, adopted {adopted}.", flush=True)

    result["final"] = evaluate(world, final, {f"G{i}": m for i, m in enumerate(lineage)})
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    sys.setrecursionlimit(20000)
    if args.out.exists():
        parser.error(f"output exists: {args.out}")
    result = run()
    with args.out.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, separators=(",", ":"))
        out.write("\n")
