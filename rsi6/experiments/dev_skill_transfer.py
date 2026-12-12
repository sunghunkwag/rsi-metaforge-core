"""Fit all policies first, then evaluate the frozen checkpoints on fixed examples."""
import argparse
import hashlib
import json
from pathlib import Path
from time import process_time

import numpy as np

from rsi6.environments.forecasting import smape
from rsi6.experiments import transfer_panels, transfer_reading
from rsi6.experiments.resume_latent_stream import save_new
from rsi6.kernel.ledger import digest
from rsi6.learner import skill_transfer as policy


ROOT = transfer_panels.PACKAGE
STUDY = ROOT / "results/skill_transfer"
STEPS = transfer_reading.GENERATIONS
LEARNED = ("full", "isolated", "reset", "reversed", "batch")
ARMS = (*LEARNED, "uniform", "anchor")
SOURCES = ("learner/skill_transfer.py", "learner/skill_experts.py", "learner/design_t.py",
           "experiments/dev_skill_transfer.py", "experiments/transfer_panels.py",
           "experiments/transfer_reading.py", "experiments/paired.py", "environments/forecasting.py",
           "results/latent_stream/run.json", "results/skill_transfer/PLAN.md")


def fingerprints():
    return {name: hashlib.sha256((ROOT / name).read_text(encoding="utf-8").encode()).hexdigest()
            for name in SOURCES}


def rotated(arms, generation):
    offset = generation % len(arms)
    return arms[offset:] + arms[:offset]


def training_arrays(rows):
    features, rewards = [], []
    for row in rows:
        x, guesses = policy.describe(row.x, row.y, row.q, row.ordered)
        features.append(x)
        rewards.append(policy.evidence(guesses, row.target, row.ordered))
    return np.stack(features), np.stack(rewards)


def next_state(arm, parent, wave, prefix, g):
    if arm == "batch":
        state = policy.initial()
        for _ in range(g):
            state = policy.update(state, prefix)
        return state
    if arm == "isolated":
        return {str(k): policy.update(parent[str(k)], {k: v}) for k, v in wave.items()}
    if arm == "reset":
        parent = policy.initial()
    return policy.update(parent, wave, reverse=arm == "reversed")


def fit_panel(training):
    # Only labelled training rows enter this function. Evaluation is a separate invocation.
    start = process_time()
    arrays = {rows[0].ordered: training_arrays(rows) for rows in training.values()}
    if set(arrays) != {False, True}:
        raise ValueError("both prediction forms are required")
    chunks = {k: np.array_split(np.arange(len(x)), STEPS) for k, (x, _) in arrays.items()}
    shared_cpu = process_time() - start
    states = {arm: [policy.initial()] for arm in LEARNED}
    states["isolated"] = [{str(k): policy.initial() for k in arrays}]
    cpu = {arm: [] for arm in LEARNED}
    for g in range(1, STEPS + 1):
        wave, prefix = {}, {}
        for k, (features, rewards) in arrays.items():
            indices = chunks[k][g - 1]
            wave[k] = features[indices], rewards[indices]
            end = indices[-1] + 1
            prefix[k] = features[:end], rewards[:end]
        for arm in rotated(LEARNED, g):
            start = process_time()
            child = next_state(arm, states[arm][-1], wave, prefix, g)
            cpu[arm].append(process_time() - start)
            states[arm].append(child)
    return dict(states=states, shared_training_cpu=shared_cpu, update_cpu=cpu,
                wave_sizes={str(k): list(map(len, v)) for k, v in chunks.items()})


def fit(panels, provenance):
    fitted = {}
    for name, panel in panels.items():
        fitted[name] = fit_panel({d: sides["train"] for d, sides in panel.items()})
    payload = dict(source=provenance, code=fingerprints(), panels=fitted)
    return {**payload, "digest": digest(payload)}


def item_score(ordered, answer, truth):
    if answer.shape != truth.shape or not np.isfinite(answer).all() or not np.isfinite(truth).all():
        raise ValueError("invalid query outcome")
    if ordered:
        return 1.0 - min(smape(answer, truth), 200.0) / 200.0
    spread = float(np.sum((truth - truth.mean()) ** 2))
    if spread == 0:
        return 0.0
    return float(np.clip(1 - np.sum((answer - truth) ** 2) / spread, 0, 1))


def score_domain(tasks, states):
    start = process_time()
    ordered = tasks[0].ordered
    observations = [policy.describe(t.x, t.y, t.q, ordered) for t in tasks]
    features = np.stack([x for x, _ in observations])
    shared_cpu = process_time() - start
    scores = {arm: [] for arm in ARMS}
    cpu = {arm: [] for arm in ARMS}
    for g in range(STEPS + 1):
        for arm in rotated(ARMS, g):
            start = process_time()
            if arm == "anchor":
                answers = [p[0] for _, p in observations]
            elif arm == "uniform":
                answers = [p.mean(axis=0) for _, p in observations]
            else:
                state = states[arm][g]
                if arm == "isolated":
                    state = state[str(ordered)]
                weights = policy.probabilities(state, features, ordered)
                answers = [w @ p for w, (_, p) in zip(weights, observations)]
            cpu[arm].append(process_time() - start)
            scores[arm].append([item_score(ordered, a, t.target) for a, t in zip(answers, tasks)])
    return scores, dict(shared_observation_cpu=shared_cpu, prediction_cpu=cpu)


def evaluate(frozen, panels, provenance):
    if (frozen["digest"] != digest({k: v for k, v in frozen.items() if k != "digest"})
            or provenance != frozen["source"] or fingerprints() != frozen["code"]):
        raise ValueError("policy archive, inputs, or source changed since training")
    scores, times = {}, {}
    for name, panel in panels.items():
        scores[name], times[name] = {}, {}
        for domain, sides in panel.items():
            result, cpu = score_domain(sides["test"], frozen["panels"][name]["states"])
            scores[name][domain], times[name][domain] = result, cpu
    previous = json.loads((ROOT / "results/latent_stream/run.json").read_bytes())
    pvalues = {name: row["p"] for name, row in previous["holm"].items()}
    reading = transfer_reading.reading(scores, pvalues)
    return dict(fit_digest=frozen["digest"], scores=scores, cpu=times, reading=reading)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("fit", "score"))
    parser.add_argument("--frozen", type=Path, default=STUDY / "policies.json")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("choose an unused output file")
    panels, provenance = transfer_panels.load()
    if args.stage == "fit":
        result = fit(panels, provenance)
    else:
        result = evaluate(json.loads(args.frozen.read_bytes()), panels, provenance)
    save_new(args.out, result)


if __name__ == "__main__":
    main()
