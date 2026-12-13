"""Retrospective fixed-query probes on each development panel's original examples."""
import argparse
from pathlib import Path

from rsi6.experiments.dev_latent_stream import (
    DOMAINS, EPISODES, PACKAGE, SEED, make_learner, measure, tasks,
)
from rsi6.experiments.probe_latent_generations import EPSILON, load_study, transitions
from rsi6.experiments.resume_latent_stream import save_new


ARMS = ("full", "weights_only", "meta_only", "reset")


def fixed_tasks(episodes, pools, index):
    """Check the original split, then reserve the last pair's support for probing."""
    order = DOMAINS if index == 0 else DOMAINS[::-1]
    expected = [pools[d][cycle] for cycle in range(index * EPISODES, (index + 1) * EPISODES)
                for d in order]
    if len(episodes) != len(expected):
        raise ValueError("unexpected number of archived episodes")
    for step, (row, task) in enumerate(zip(episodes, expected)):
        if row["task"] != dict(task, seed=SEED + 100 * index + step):
            raise ValueError("archived tasks differ from the original split or seed order")
    probes = {}
    for domain in DOMAINS:
        selected = [row["task"] for row in episodes if row["task"]["domain"] == domain]
        probes[domain] = dict(selected[-1], fresh=[i for task in selected for i in task["fresh"]])
    return probes


def replay(episodes, probes, envs, proposal, arm):
    memory = None
    generations, lineage = [], []
    for cycle in range(EPISODES):
        if cycle:
            for row in episodes[2 * (cycle - 1):2 * cycle]:
                task = row["task"]
                score, child = measure(envs[task["domain"]], task, make_learner(arm, proposal), memory)
                hashes = {key: score[key] for key in ("memory_in", "memory_out")}
                if any(value != row["arms"][arm][key] for key, value in hashes.items()):
                    raise ValueError(f"{arm} memory differs from archive at seed {task['seed']}")
                lineage.append(hashes)
                memory = None if arm == "reset" else child
        generation = {}
        for domain, probe in probes.items():
            # Both domains read the same checkpoint. Neither probe can alter the lineage.
            score, _ = measure(envs[domain], probe, make_learner(arm, proposal), memory)
            generation[domain] = {key: score[key] for key in ("scores", "mean")}
        generations.append(generation)
    changes, longest = transitions(generations)
    return dict(generations=generations, transitions=changes, longest_joint_positive=longest,
                verified_lineage=lineage)


def evaluate(archive):
    record, proposal, envs, study_sha256 = load_study(archive)
    pools = {d: tasks(envs[d]) for d in DOMAINS}
    panels = {}
    for index, name in enumerate(("A", "B")):
        episodes = record["panels"][name]["episodes"]
        probes = fixed_tasks(episodes, pools, index)
        arms = {arm: replay(episodes, probes, envs, proposal, arm) for arm in ARMS}
        panels[name] = dict(tasks=probes, arms=arms)
    return dict(metric="retrospective reacquisition on the original panel queries",
                study_sha256=study_sha256, epsilon=EPSILON, panels=panels)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, default=PACKAGE / "results/latent_stream/run.json")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f"output exists: {args.out}")
    save_new(args.out, evaluate(args.study))
