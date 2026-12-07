"""Verify the proof archive and independently reconstruct the four adoption decisions."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from rsi6.experiments.dev_proof_m import World
from rsi6.experiments.dev_shape_transfer import attempt
from rsi6.learner.anchored_update import fit_child
from rsi6.learner.design_x import XModel


def check_panel(world, rows, expected, hashes):
    if [row["label"] for row in rows] != expected:
        raise ValueError("target count, membership or order differs from plan")
    solved = {arm: set() for arm in hashes}
    units = dict.fromkeys(hashes, 0)
    for row in rows:
        label, arms = row["label"], row["arms"]
        if set(arms) != set(hashes):
            raise ValueError(f"wrong model arms on {label}")
        observations = {}
        for arm, digest in hashes.items():
            proof, used = arms[arm]["proof"], arms[arm]["units"]
            if type(used) not in (int, float) or not 0 <= used <= 3000 + (proof is None) or used != int(used):
                raise ValueError(f"bad meter reading for {arm} on {label}")
            if digest in observations and observations[digest] != (proof, used):
                raise ValueError(f"identical models disagree on {label}")
            observations[digest] = (proof, used)
            units[arm] += int(used)
            if proof is not None:
                if not isinstance(proof, list) or not proof or not all(isinstance(t, str) for t in proof):
                    raise ValueError(f"malformed proof for {arm} on {label}")
                if not world.db.verify(label, proof):
                    raise ValueError(f"rejected proof for {arm} on {label}")
                solved[arm].add(label)
    return solved, units


def tally(solved):
    return {arm: len(labels) for arm, labels in solved.items()}


def paired(solved, before, after):
    gained = len(solved[after] - solved[before])
    lost = len(solved[before] - solved[after])
    return dict(gained=gained, lost=lost, net=gained - lost)


def digest(model):
    return hashlib.sha256(json.dumps(model.state(), sort_keys=True).encode()).hexdigest()


def replay_candidate(world, rows, parent, candidate_hash):
    events = []
    for row in rows:
        label = row["label"]
        proof, used, observed = attempt(world, label, parent, record=True)
        if row != {"label": label, "arms": {"parent": {"proof": proof, "units": used}}}:
            raise ValueError(f"training replay differs at {label}")
        if proof is not None:
            events.extend((codes, k, label) for codes, k in observed)
    candidate = fit_child(parent, events)
    if digest(candidate) != candidate_hash:
        raise ValueError("refitted candidate differs from the archived hash")
    return candidate, len(events)


def consecutive_gains(deltas):
    return any(a > 0 and b > 0 for a, b in zip(deltas, deltas[1:]))


def audit(path, replay_training=False):
    world = World()
    with path.open(encoding="utf-8") as source:
        record = json.load(source)
    seed_path = Path(__file__).resolve().parents[1] / "runs/dev-proof-p-chain.json"
    seed_record = json.loads(seed_path.read_text(encoding="utf-8"))
    replay_parent = XModel.from_state(seed_record["generations"]["M3"]["model_state"])
    seed_hash = digest(replay_parent)
    if record["corpus"] != world.sha or seed_record["set.mm sha256"] != world.sha or record["seed_hash"] != seed_hash:
        raise ValueError("corpus or seed mismatch")
    development, final = world.theorems[1][:320], world.theorems[2][:48]
    if len(set(development + final)) != 368 or len(record["generations"]) != 4:
        raise ValueError("expected four rounds and 368 distinct targets")

    lineage, report = {"G0": seed_hash}, []
    for i, generation in enumerate(record["generations"]):
        parent, candidate = generation["parent_hash"], generation["candidate_hash"]
        if parent != lineage[f"G{i}"] or not re.fullmatch(r"[0-9a-f]{64}", candidate):
            raise ValueError(f"invalid lineage in round {i + 1}")
        start = 80 * i
        parent_arm = {"parent": parent}
        pair = {**parent_arm, "candidate": candidate}
        train, _ = check_panel(world, generation["train"], development[start:start + 32], parent_arm)
        gate, units = check_panel(world, generation["gate"], development[start + 32:start + 48], pair)
        delta = len(gate["candidate"]) - len(gate["parent"])
        adopted = delta > 0 or (delta == 0 and units["candidate"] * 100 <= units["parent"] * 95)
        if generation["adopted"] is not adopted:
            raise ValueError(f"adoption disagrees with the gate in round {i + 1}")
        selected = "candidate" if adopted else "parent"
        lineage[f"G{i + 1}"] = pair[selected]
        solved, _ = check_panel(world, generation["audit"], development[start + 48:start + 80],
                                {**pair, "seed": seed_hash})
        report.append(dict(generation=i + 1, adopted=adopted, train=tally(train), gate=tally(gate),
                           gate_units=units, audit=tally(solved), selected_vs_parent=paired(solved, "parent", selected),
                           candidate_vs_parent=paired(solved, "parent", "candidate"),
                           selected_vs_seed=paired(solved, "seed", selected)))
        if replay_training:
            rebuilt, event_count = replay_candidate(world, generation["train"], replay_parent, candidate)
            report[-1]["training_events"] = event_count
            if adopted:
                replay_parent = rebuilt
    solved, units = check_panel(world, record["final"], final, lineage)
    adjacent = {f"G{i + 1}-G{i}": paired(solved, f"G{i}", f"G{i + 1}") for i in range(4)}
    final_vs_seed = paired(solved, "G0", "G4")
    return dict(rounds=report, final=tally(solved), final_units=units,
                final_adjacent=adjacent, final_vs_seed=final_vs_seed,
                primary_success=consecutive_gains([r["selected_vs_parent"]["net"] for r in report]),
                secondary_success=(consecutive_gains([p["net"] for p in adjacent.values()])
                                   and final_vs_seed["net"] > 0))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("--replay-training", action="store_true",
                        help="repeat the 128 training searches and refit all four candidate models")
    sys.setrecursionlimit(20000)
    args = parser.parse_args()
    print(json.dumps(audit(args.record, args.replay_training), indent=2))
