"""Fix 3. An observation-dependent direction for an equal-length policy step."""
import argparse
import json
from pathlib import Path
from time import process_time

import numpy as np

from rsi6.experiments import dev_update_rule as base, exchangeable_update as prior
from rsi6.experiments import replay_update as replay
from rsi6.experiments.resume_latent_stream import save_new
from rsi6.kernel.ledger import digest
from rsi6.learner import conditional_rule as local, update_rule as rule


FOLDER = base.ROOT / "results/update_rule_fix3"


def code():
    return {**prior.code(), **replay.fingerprint(["experiments/conditional_update.py",
            "learner/conditional_rule.py", "results/update_rule_fix3/PLAN.md",
            "results/update_rule_fix2/scores.json"])}


def fit_panel(training):
    waves, reserved = base.partition(training)
    prefix = {k: [] for k in rule.FORMS}
    history = {a: [local.initial()] for a in base.LEARNED}
    meta_cpu = {a: [] for a in base.LEARNED}
    feature_cpu = []
    for g, tasks in enumerate(waves, 1):
        examples, elapsed = base.timed(lambda: base.encode(tasks), 1)
        feature_cpu.append(elapsed)
        for k in prefix:
            prefix[k].extend(examples[k])
        for a in base.rotated(base.LEARNED, g):
            parent = history[a][0 if a == "reset" else -1]
            child, elapsed = base.timed(lambda: local.learn(
                parent, prefix, isolated=a == "isolated", reverse=a == "reversed",
                linearize=a == "batch"), 8)
            history[a].append(child)
            meta_cpu[a].append(elapsed)

    support, shared_cpu = base.timed(lambda: base.encode(reserved), 1)
    states = {a: [] for a in base.ARMS}
    probe_cpu = {a: [] for a in base.ARMS}

    def probe(arm, generation):
        if arm in history:
            return local.adapt(history[arm][generation], rule.support(support),
                               isolated=arm == "isolated")
        return base.probe(arm, rule.initial(), support)

    for g in range(base.STEPS + 1):
        for a in base.rotated(base.ARMS, g):
            state, elapsed = base.timed(lambda: probe(a, g), 128)
            states[a].append(state)
            probe_cpu[a].append(elapsed)
    ids = [{str(k): [t.key for t in rows] for k, rows in part.items()} for part in waves + [reserved]]
    return dict(wave_ids=ids[:-1], probe_ids=ids[-1], rules=history, states=states,
                cpu=dict(meta_features=feature_cpu, meta=meta_cpu, probe_features=shared_cpu,
                         probe=probe_cpu))


def fit():
    panels, source = base.transfer_panels.load()
    if source != json.loads((prior.FOLDER / "rules.json").read_bytes())["source"]:
        raise ValueError("training panel changed")
    fitted = {name: fit_panel({d: sides["train"] for d, sides in panel.items()})
              for name, panel in panels.items()}
    data = dict(source=source, code=code(), panels=fitted)
    return {**data, "digest": digest(data)}


def score_domain(rows, states):
    form = rows[0].ordered
    start = process_time()
    obs = [base.policy.describe(t.x, t.y, t.q, form) for t in rows]
    features = np.stack([x for x, _ in obs])
    obs_cpu = process_time() - start

    def predict(state):
        weights = local.probabilities(state, features, form)
        return [w @ p for w, (_, p) in zip(weights, obs)]

    scores = {a: [] for a in base.ARMS}
    times = {a: [] for a in base.ARMS}
    for g in range(base.STEPS + 1):
        for a in base.rotated(base.ARMS, g):
            values, elapsed = base.timed(lambda: predict(states[a][g][str(form)]), 16 if form else 128)
            times[a].append(elapsed)
            scores[a].append([base.item_score(form, v, row.target) for v, row in zip(values, rows)])
    return scores, dict(observation=obs_cpu, prediction=times)


def evaluate(frozen, loader=base.meta_holdout.load, ids=base.IDS, indices=base.INDICES,
             previous=prior.FOLDER, family=260):
    if (frozen["digest"] != digest({k: v for k, v in frozen.items() if k != "digest"})
            or frozen["code"] != code()):
        raise ValueError("training record or code changed")
    panels, info = loader(frozen["source"])
    if info["ids_sha256"] != ids or info["index_sha256"] != indices:
        raise ValueError("changed evaluation items")
    history = json.loads((previous / "scores.json").read_bytes())["reading"]["holm"]
    scores, times, budget = {}, {}, {}
    for name, panel in panels.items():
        scores[name], times[name] = {}, {}
        fitted = frozen["panels"][name]
        for domain, rows in panel.items():
            scores[name][domain], times[name][domain] = score_domain(rows, fitted["states"])
        budget[name] = base.costs(fitted["cpu"], times[name])
    return dict(fit_digest=frozen["digest"], source=info, scores=scores, cpu=times,
                budget=budget, reading=replay.reading(scores, history, family))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("fit", "score"))
    parser.add_argument("--frozen", type=Path, default=FOLDER / "rules.json")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("choose an unused output file")
    save_new(args.out, fit() if args.stage == "fit" else evaluate(json.loads(args.frozen.read_bytes())))
