"""Measure fixed-task reacquisition at six checkpoints of the frozen development stream."""
import argparse
import hashlib
import json
from pathlib import Path

from rsi6.experiments.dev_latent_stream import (
    DOMAINS, EPISODES, FRESH, PACKAGE, SEED, SUPPORT, make_learner, measure,
)
from rsi6.experiments.resume_latent_stream import (
    checked_environment, checked_proposal, restore, save_new, select_ids,
)
from rsi6.kernel.environment import split
from rsi6.kernel.ledger import digest


EPSILON = 1e-12


def cohorts(env, history):
    """Assign disjoint, equally sized probes outside both original study panels."""
    ids = set(env.instance_ids())
    support, _ = split(env, len(ids), 2 * EPISODES * FRESH)
    pools = {"support": set(support), "fresh": ids.difference(support)}
    tasks = {"A": {}, "B": {}}
    for side, maximum in (("support", SUPPORT), ("fresh", FRESH)):
        remaining = sorted(pools[side] - set(history[side]))
        width = min(maximum, len(remaining) // 2)
        for i, panel in enumerate(tasks):
            tasks[panel][side] = remaining[i * width:(i + 1) * width]
    return {panel: select_ids(env, history, **parts) for panel, parts in tasks.items()}


def transitions(generations):
    changes = []
    current = longest = 0
    for i in range(1, len(generations)):
        delta = {d: generations[i][d]["mean"] - generations[i - 1][d]["mean"] for d in DOMAINS}
        positive = all(value > EPSILON for value in delta.values())
        current = current + 1 if positive else 0
        longest = max(longest, current)
        changes.append(dict(generation=i, delta=delta, joint_positive=positive))
    return changes, longest


def read_probes(envs, tasks, proposal, memory):
    results = {}
    for domain in DOMAINS:
        score, _ = measure(envs[domain], tasks[domain], make_learner("full", proposal), memory)
        results[domain] = {key: score[key] for key in ("mean", "scores")}
    return results


def replay(panel, tasks, envs, proposal):
    memory = None
    generations = [read_probes(envs, tasks, proposal, memory)]
    lineage = []
    episodes = panel["episodes"]
    if len(episodes) != 2 * EPISODES:
        raise ValueError("unexpected number of archived episodes")
    for cycle in range(EPISODES):
        pair = episodes[cycle * 2:(cycle + 1) * 2]
        if {row["task"]["domain"] for row in pair} != set(DOMAINS):
            raise ValueError("each generation requires one recorded episode per domain")
        for row in pair:
            task = row["task"]
            score, memory = measure(envs[task["domain"]], task, make_learner("full", proposal), memory)
            hashes = {key: score[key] for key in ("memory_in", "memory_out")}
            if any(value != row["arms"]["full"][key] for key, value in hashes.items()):
                raise ValueError(f"replayed memory differs from archive at seed {task['seed']}")
            lineage.append(hashes)
        generations.append(read_probes(envs, tasks, proposal, memory))
    if digest(memory) != digest(panel["checkpoint"]):
        raise ValueError("final checkpoint differs from archive")
    changes, longest = transitions(generations)
    return dict(tasks=tasks, generations=generations, transitions=changes,
                longest_joint_positive=longest, verified_lineage=lineage)


def load_study(archive):
    # Match the Git blob on systems that check text files out with CRLF.
    raw = archive.read_text(encoding="utf-8").encode("utf-8")
    record = json.loads(raw)
    proposal = checked_proposal(record)
    envs = {domain: checked_environment(record, domain) for domain in DOMAINS}
    return record, proposal, envs, hashlib.sha256(raw).hexdigest()


def evaluate(archive):
    record, proposal, envs, study_sha = load_study(archive)
    _, seen = restore(record, "A")
    probe_tasks = {"A": {}, "B": {}}
    for d, domain in enumerate(DOMAINS):
        for i, (panel, ids) in enumerate(cohorts(envs[domain], seen[domain]).items()):
            probe_tasks[panel][domain] = dict(**ids, domain=domain, seed=SEED + 2000 + 10 * i + d)
    panels = {name: replay(record["panels"][name], tasks, envs, proposal)
              for name, tasks in probe_tasks.items()}
    return dict(metric="fixed-cohort reacquisition with discarded probe updates",
                study_sha256=study_sha, epsilon=EPSILON, panels=panels)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, default=PACKAGE / "results/latent_stream/run.json")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f"output exists: {args.out}")
    save_new(args.out, evaluate(args.study))
