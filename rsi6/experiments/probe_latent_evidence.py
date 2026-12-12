"""Replay residual evidence on the fixed development panels, preserving the base lineage."""
import argparse
import hashlib
import json
from pathlib import Path

from rsi6.experiments.dev_latent_stream import DOMAINS, EPISODES, FIELDS, PACKAGE, measure, tasks
from rsi6.experiments.probe_latent_generations import EPSILON, load_study, transitions
from rsi6.experiments.probe_latent_panels import fixed_tasks
from rsi6.experiments.resume_latent_stream import save_new
from rsi6.kernel.ledger import digest
from rsi6.learner import plug


def base_digest(memory):
    if memory is None:
        return digest(None)
    return digest({key: value for key, value in memory.items() if key != "residual_evidence"})


def reading(generations, controls):
    changes, longest = transitions(generations)
    final = generations[-1]
    gain = {d: final[d]["mean"] - generations[0][d]["mean"] for d in DOMAINS}
    comparisons = {}
    for arm in ("full", "reset"):
        reference = controls[arm]["generations"]
        if any(generations[0][d]["scores"] != reference[0][d]["scores"] for d in DOMAINS):
            raise ValueError(f"cold probe scores differ from {arm}")
        comparisons[arm] = {d: final[d]["mean"] - reference[-1][d]["mean"] for d in DOMAINS}
    return dict(transitions=changes, longest_joint_positive=longest, final_minus_initial=gain,
                final_minus_control=comparisons, passed=longest >= 2 and min(gain.values()) > EPSILON)


def replay(episodes, probes, envs, proposal, controls):
    memory = None
    generations, training = [], []
    for cycle in range(EPISODES):
        generation = {}
        for domain, task in probes.items():
            generation[domain], _ = measure(envs[domain], task, plug.make(proposal), memory)
        generations.append(generation)
        if cycle == EPISODES - 1:
            break
        for row in episodes[2 * cycle:2 * cycle + 2]:
            task, expected = row["task"], row["arms"]["full"]
            parent = base_digest(memory)
            score, memory = measure(envs[task["domain"]], task, plug.make(proposal), memory)
            child = base_digest(memory)
            if parent != expected["memory_in"] or child != expected["memory_out"]:
                raise ValueError(f"base memory differs from archive at seed {task['seed']}")
            training.append(dict(task=task, measurement=score, base_in=parent, base_out=child))
    return dict(tasks=probes, generations=generations, training=training, checkpoint=memory,
                **reading(generations, controls))


def evaluate(archive, wider):
    record, _, envs, study_sha = load_study(archive)
    raw = wider.read_text(encoding="utf-8").encode("utf-8")
    reference = json.loads(raw)
    if reference["study_sha256"] != study_sha:
        raise ValueError("control panels belong to another study")
    pools = {d: tasks(envs[d]) for d in DOMAINS}
    proposal = plug.version("latent_evidence") | FIELDS
    source = Path(plug.file_of(proposal["design"])).read_text(encoding="utf-8").encode("utf-8")
    panels = {}
    for index, name in enumerate(("A", "B")):
        episodes = record["panels"][name]["episodes"]
        probes = fixed_tasks(episodes, pools, index)
        control = reference["panels"][name]
        if probes != control["tasks"]:
            raise ValueError("control tasks differ from the fixed probes")
        panels[name] = replay(episodes, probes, envs, proposal, control["arms"])
    return dict(metric="retrospective fixed-panel residual evidence", epsilon=EPSILON,
                study_sha256=study_sha, panels_sha256=hashlib.sha256(raw).hexdigest(),
                proposal=proposal, source_lf_sha256=hashlib.sha256(source).hexdigest(),
                panels=panels, passed=all(panel["passed"] for panel in panels.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    folder = PACKAGE / "results/latent_stream"
    parser.add_argument("--study", type=Path, default=folder / "run.json")
    parser.add_argument("--panels", type=Path, default=folder / "panels.json")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f"output exists: {args.out}")
    save_new(args.out, evaluate(args.study, args.panels))
