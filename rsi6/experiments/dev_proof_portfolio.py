"""Fit proof-search schedules on archived traces, then run them on later targets."""
import argparse
import json
import sys
from pathlib import Path

from rsi6.experiments.audit_anchored_chain import check_panel, digest, replay_candidate
from rsi6.experiments.dev_proof_m import World
from rsi6.experiments.dev_shape_transfer import PACKAGE, attempt
from rsi6.learner.design_x import XModel
from rsi6.learner.proof_portfolio import fit_schedule, outcome, prove


def rebuild(world, shadow):
    seed = json.loads((PACKAGE / "runs/dev-proof-p-chain.json").read_text())
    parent = XModel.from_state(seed["generations"]["M3"]["model_state"])
    if seed["set.mm sha256"] != world.sha or shadow["corpus"] != world.sha or digest(parent) != shadow["seed_hash"]:
        raise ValueError("corpus or seed mismatch")
    train = (world.theorems[1][320:] + world.theorems[2][48:])[:128]
    models = {"G0": parent}
    if len(shadow["generations"]) != 4:
        raise ValueError("expected four generations")
    for i, generation in enumerate(shadow["generations"]):
        if generation["parent_hash"] != digest(parent):
            raise ValueError("broken shadow lineage")
        rows = generation["train"]
        if [r["label"] for r in rows] != train[32*i:32*i + 16]:
            raise ValueError("unexpected training panel")
        parent, _ = replay_candidate(world, rows, parent, generation["candidate_hash"])
        models[f"G{i+1}"] = parent
    return models


def group_for(world, label):
    return "with_hyp" if world.db.assertions[label].essentials else "no_hyp"


def calibrate(world, rows):
    groups = {r["label"]: group_for(world, r["label"]) for r in rows}
    if any(sum(v == key for v in groups.values()) < 8 for key in ("no_hyp", "with_hyp")):
        groups = dict.fromkeys(groups, "all")
    by_group = {key: [] for key in sorted(set(groups.values()))}
    for row in rows:
        by_group[groups[row["label"]]].append(row["arms"])
    all_rows = [r["arms"] for r in rows]
    initial = (("G0", 3000),)
    policies = [{"by_group": dict.fromkeys(by_group, initial), "global": initial}]
    for g in range(1, 5):
        parent = policies[-1]
        policies.append({
            "by_group": {k: fit_schedule(v, parent["by_group"][k], g) for k, v in by_group.items()},
            "global": fit_schedule(all_rows, parent["global"], g),
        })
    return groups, policies


def run():
    world = World()
    shadow = json.loads((PACKAGE / "results/anchored_generations/shadow.json").read_text())
    models = rebuild(world, shadow)
    calibration = shadow["final"]
    check_panel(world, calibration, world.theorems[3][:48], {k: digest(v) for k, v in models.items()})
    groups, policies = calibrate(world, calibration)
    test = world.theorems[3][48:]
    if not test or len(set(test)) != len(test) or set(test).intersection(groups):
        raise ValueError("invalid portfolio evaluation panel")
    rows = []
    for i, label in enumerate(test):
        group = "all" if "all" in policies[0]["by_group"] else group_for(world, label)
        arms, executed, live = {}, {}, []
        for key, model in models.items():
            proof, units, _ = attempt(world, label, model, record=False)
            arms[key] = {"proof": proof, "units": units}
        for policy in policies:
            schedule = tuple(map(tuple, policy["by_group"][group]))
            if schedule not in executed:
                result = prove(world.db, world.library(label), label, models, schedule)
                if result != outcome(arms, schedule):
                    raise ValueError(f"live and reconstructed schedules differ at {label}: {schedule}")
                executed[schedule] = {"proof": result[0], "units": result[1]}
            live.append(executed[schedule])
        rows.append({"label": label, "group": group, "arms": arms, "live": live})
        if (i + 1) % 16 == 0:
            print(f"{i + 1}/{len(test)} targets verified", flush=True)
    return dict(corpus=world.sha, policies=policies, calibration_groups=groups, rows=rows)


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
