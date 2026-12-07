"""Rebuild the four shadow generations and recheck their paired proof outcomes."""
import argparse
import json
import sys
from pathlib import Path

from rsi6.experiments.audit_anchored_chain import (
    check_panel, consecutive_gains, digest, paired, replay_candidate, tally,
)
from rsi6.experiments.dev_proof_m import World
from rsi6.learner.design_x import XModel


def audit(path):
    world = World()
    with path.open(encoding="utf-8") as source:
        record = json.load(source)
    seed_path = Path(__file__).resolve().parents[1] / "runs/dev-proof-p-chain.json"
    seed = json.loads(seed_path.read_text(encoding="utf-8"))
    parent = XModel.from_state(seed["generations"]["M3"]["model_state"])
    seed_hash = digest(parent)
    if seed["set.mm sha256"] != world.sha or record["corpus"] != world.sha or record["seed_hash"] != seed_hash:
        raise ValueError("corpus or M3 hash mismatch")

    aux, uniqueness, set_theory = world.theorems[1:4]
    development = (aux[320:] + uniqueness[48:])[:128]
    final = set_theory[:48]
    used = set(development + final)
    if (len(development) != 128 or len(final) != 48 or len(used) != 176
            or used.intersection(aux[:320] + uniqueness[:48]) or len(record["generations"]) != 4):
        raise ValueError("wrong panel size, round count, or overlap with the gated study")

    lineage, rounds = {"G0": seed_hash}, []
    for i, generation in enumerate(record["generations"]):
        start = 32 * i
        parent_hash = digest(parent)
        if generation["parent_hash"] != parent_hash:
            raise ValueError(f"parent hash mismatch in round {i + 1}")
        training, _ = check_panel(world, generation["train"], development[start:start + 16],
                                  {"parent": parent_hash})
        candidate_hash = generation["candidate_hash"]
        parent, event_count = replay_candidate(world, generation["train"], parent, candidate_hash)
        lineage[f"G{i + 1}"] = candidate_hash
        solved, units = check_panel(world, generation["audit"], development[start + 16:start + 32],
                                    {"parent": parent_hash, "candidate": candidate_hash, "seed": seed_hash})
        rounds.append(dict(generation=i + 1, train=tally(training), training_events=event_count,
                           audit=tally(solved), audit_units=units, candidate_vs_parent=paired(solved, "parent", "candidate"),
                           candidate_vs_seed=paired(solved, "seed", "candidate")))

    solved, units = check_panel(world, record["final"], final, lineage)
    adjacent = {f"G{i + 1}-G{i}": paired(solved, f"G{i}", f"G{i + 1}") for i in range(4)}
    final_vs_seed = paired(solved, "G0", "G4")
    return dict(rounds=rounds, final=tally(solved), final_units=units, final_adjacent=adjacent,
                final_vs_seed=final_vs_seed,
                primary_success=consecutive_gains([r["candidate_vs_parent"]["net"] for r in rounds]),
                secondary_success=consecutive_gains([p["net"] for p in adjacent.values()]) and final_vs_seed["net"] > 0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    sys.setrecursionlimit(20000)
    print(json.dumps(audit(parser.parse_args().record), indent=2))
