"""Fit a sequence of update rules and freeze all cold probes before scoring."""
import argparse
import hashlib
import json
from pathlib import Path
from time import process_time

import numpy as np

from rsi6.experiments import meta_holdout, transfer_panels, update_reading
from rsi6.experiments.dev_skill_transfer import ROOT, STUDY, STEPS, SOURCES, item_score, rotated
from rsi6.experiments.resume_latent_stream import save_new
from rsi6.kernel.ledger import digest
from rsi6.learner import skill_transfer as policy, update_rule as rule


FOLDER = ROOT / "results/update_rule"
ARMS = update_reading.ARMS
LEARNED = tuple(a for a in ARMS if a not in ("fixed", "shared"))
FILES = (*SOURCES, "learner/update_rule.py", "experiments/dev_update_rule.py",
         "experiments/update_reading.py", "experiments/meta_holdout.py",
         "experiments/transfer_confirmation.py", "results/update_rule/PLAN.md",
         "results/skill_transfer/policies.json", "results/skill_transfer/confirmation.json")
IDS = "bdd4ef1d5b1e789a3de44d070036cd40c917ac8832f0a656e79a4ef4362ff8fd"
INDICES = "904cdf2c1d68c7f9f0645d7de3098751448205afc90bd007f627e1151349e15e"


def fingerprints():
    return {f: hashlib.sha256((ROOT / f).read_text(encoding="utf-8").encode()).hexdigest()
            for f in FILES}


def timed(fn, repeats):
    # Fresh calls from the same parent, never additional updates or selection.
    start = process_time()
    for _ in range(repeats):
        value = fn()
    return value, (process_time() - start) / repeats


def partition(training):
    groups = [{} for _ in range(STEPS + 1)]
    for rows in training.values():
        form = rows[0].ordered
        if (len(rows) < 2 * (STEPS + 1) or form in groups[0]
                or any(t.ordered != form for t in rows) or len(set(t.key for t in rows)) != len(rows)):
            raise ValueError("invalid training stream")
        for part, indices in zip(groups, np.array_split(np.arange(len(rows)), len(groups))):
            part[form] = [rows[i] for i in indices]
    if set(groups[0]) != set(rule.FORMS):
        raise ValueError("both forms required")
    return groups[:-1], groups[-1]


def encode(part):
    return {k: [rule.example(t.x, t.y, t.q, t.target, k) for t in tasks]
            for k, tasks in part.items()}


def evolve(arm, parent, wave):
    if arm not in LEARNED:
        raise ValueError("unknown learned arm")
    return rule.learn(rule.initial() if arm == "reset" else parent, wave,
                      isolated=arm == "isolated", reverse=arm == "reversed",
                      linearize=arm == "batch")


def probe(arm, parent, support):
    if arm == "shared":
        state = policy.update(policy.initial(), {k: rule.batch(v) for k, v in support.items()})
        return {str(k): state for k in rule.FORMS}
    return rule.adapt(parent, rule.support(support), isolated=arm == "isolated")


def fit_panel(training):
    waves, reserved = partition(training)
    rules = {a: [rule.initial()] for a in LEARNED}
    meta_cpu = {a: [] for a in LEARNED}
    wave_cpu = []
    for g, tasks in enumerate(waves, 1):
        wave, elapsed = timed(lambda: encode(tasks), 1)
        wave_cpu.append(elapsed)
        for a in rotated(LEARNED, g):
            child, elapsed = timed(lambda: evolve(a, rules[a][-1], wave), 16)
            rules[a].append(child)
            meta_cpu[a].append(elapsed)
    # Probe only after every meta-update. No adaptation state survives to the next probe.
    support, shared_cpu = timed(lambda: encode(reserved), 1)
    states = {a: [] for a in ARMS}
    probe_cpu = {a: [] for a in ARMS}
    for g in range(STEPS + 1):
        for a in rotated(ARMS, g):
            parent = rules[a][g] if a in LEARNED else rule.initial()
            state, elapsed = timed(lambda: probe(a, parent, support), 128)
            states[a].append(state)
            probe_cpu[a].append(elapsed)
    ids = [{str(k): [t.key for t in rows] for k, rows in part.items()} for part in waves + [reserved]]
    return dict(wave_ids=ids[:-1], probe_ids=ids[-1], rules=rules, states=states,
                cpu=dict(meta_features=wave_cpu, meta=meta_cpu, probe_features=shared_cpu,
                         probe=probe_cpu))


def fit():
    panels, source = transfer_panels.load()
    previous = json.loads((STUDY / "policies.json").read_bytes())
    if source != previous["source"]:
        raise ValueError("training provenance changed")
    fitted = {name: fit_panel({d: sides["train"] for d, sides in panel.items()})
              for name, panel in panels.items()}
    payload = dict(source=source, code=fingerprints(), panels=fitted)
    return {**payload, "digest": digest(payload)}


def score_domain(rows, states):
    form = rows[0].ordered
    start = process_time()
    obs = [policy.describe(t.x, t.y, t.q, form) for t in rows]
    features = np.stack([x for x, _ in obs])
    obs_cpu = process_time() - start

    def answers(state):
        weights = policy.probabilities(state, features, form)
        return [w @ p for w, (_, p) in zip(weights, obs)]

    scores = {a: [] for a in ARMS}
    cpu = {a: [] for a in ARMS}
    for g in range(STEPS + 1):
        for a in rotated(ARMS, g):
            values, elapsed = timed(lambda: answers(states[a][g][str(form)]), 16 if form else 128)
            cpu[a].append(elapsed)
            scores[a].append([item_score(form, v, row.target) for v, row in zip(values, rows)])
    return scores, dict(observation=obs_cpu, prediction=cpu)


def costs(fit_times, times):
    # Price one new acquisition, including the shared work required to run it alone.
    cold, offline = {}, {}
    for a in ARMS:
        cold[a] = [fit_times["probe_features"] + t + sum(
            d["observation"] + d["prediction"][a][g] for d in times.values())
                   for g, t in enumerate(fit_times["probe"][a])]
        offline[a] = (sum(fit_times["meta_features"]) + sum(fit_times["meta"][a])
                      if a in LEARNED else 0.0)
    values = [v for row in cold.values() for v in row]
    trained = [offline[a] for a in LEARNED]
    return dict(acquisition=cold, offline=offline,
                acquisition_ratio=max(values) / min(values),
                learned_training_ratio=max(trained) / min(trained))


def evaluate(frozen):
    if (frozen["digest"] != digest({k: v for k, v in frozen.items() if k != "digest"})
            or frozen["code"] != fingerprints()):
        raise ValueError("training record or code changed")
    panels, info = meta_holdout.load(frozen["source"])
    if info["ids_sha256"] != IDS or info["index_sha256"] != INDICES:
        raise ValueError("evaluation panel changed")
    scores, times, budget = {}, {}, {}
    for name, panel in panels.items():
        scores[name], times[name] = {}, {}
        fitted = frozen["panels"][name]
        for domain, rows in panel.items():
            scores[name][domain], times[name][domain] = score_domain(rows, fitted["states"])
        budget[name] = costs(fitted["cpu"], times[name])
    previous = json.loads((STUDY / "confirmation.json").read_bytes())["holm_116"]
    reading = update_reading.reading(scores, {k: v["p"] for k, v in previous.items()})
    return dict(fit_digest=frozen["digest"], source=info, scores=scores, cpu=times,
                budget=budget, reading=reading)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("fit", "score"))
    parser.add_argument("--frozen", type=Path, default=FOLDER / "rules.json")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("choose an unused output file")
    result = fit() if args.stage == "fit" else evaluate(json.loads(args.frozen.read_bytes()))
    save_new(args.out, result)


if __name__ == "__main__":
    main()
