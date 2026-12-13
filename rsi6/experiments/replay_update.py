"""Re-estimate the rule derivative on the observed prefix of the stream."""
import argparse
import hashlib
import json
from pathlib import Path

from rsi6.experiments import dev_update_rule as base, paired, transfer_reading
from rsi6.experiments import update_reading as stats
from rsi6.experiments.resume_latent_stream import save_new
from rsi6.kernel.ledger import digest
from rsi6.learner import update_rule as rule


FOLDER = base.ROOT / "results/update_rule_fix1"


def fingerprint(paths):
    return {f: hashlib.sha256((base.ROOT / f).read_text(encoding="utf-8").encode()).hexdigest()
            for f in paths}


def code():
    return {**base.fingerprints(), **fingerprint(["experiments/replay_update.py",
            "results/update_rule_fix1/PLAN.md", "results/update_rule/scores.json"])}


def replay(training, evolve=base.evolve):
    waves, reserved = base.partition(training)
    rules = {a: [rule.initial()] for a in base.LEARNED}
    meta_cpu = {a: [] for a in base.LEARNED}
    prefix = {k: [] for k in rule.FORMS}
    features = []
    for g, tasks in enumerate(waves, 1):
        examples, seconds = base.timed(lambda: base.encode(tasks), 1)
        features.append(seconds)
        for k in prefix:
            prefix[k].extend(examples[k])
        for a in base.rotated(base.LEARNED, g):
            child, seconds = base.timed(lambda: evolve(a, rules[a][-1], prefix), 8)
            rules[a].append(child)
            meta_cpu[a].append(seconds)
    support, shared_cpu = base.timed(lambda: base.encode(reserved), 1)
    states = {a: [] for a in base.ARMS}
    probe_cpu = {a: [] for a in base.ARMS}
    for g in range(base.STEPS + 1):
        for a in base.rotated(base.ARMS, g):
            parent = rules[a][g] if a in base.LEARNED else rule.initial()
            state, seconds = base.timed(lambda: base.probe(a, parent, support), 128)
            states[a].append(state)
            probe_cpu[a].append(seconds)
    ids = [{str(k): [t.key for t in rows] for k, rows in part.items()} for part in waves + [reserved]]
    return dict(wave_ids=ids[:-1], probe_ids=ids[-1], rules=rules, states=states,
                cpu=dict(meta_features=features, meta=meta_cpu, probe_features=shared_cpu,
                         probe=probe_cpu))


def fit(fingerprints=code, evolve=base.evolve):
    panels, source = base.transfer_panels.load()
    if source != json.loads((base.FOLDER / "rules.json").read_bytes())["source"]:
        raise ValueError("changed development stream")
    fitted = {name: replay({d: sides["train"] for d, sides in panel.items()}, evolve)
              for name, panel in panels.items()}
    payload = dict(source=source, code=fingerprints(), panels=fitted)
    return {**payload, "digest": digest(payload)}


def reading(scores, prior, expected):
    """Carry every earlier raw test forward when pricing a new attempt."""
    if (len(prior) != expected or any(not 0 <= v["p"] <= 1 for v in prior.values())
            or set(scores) != set(stats.PANELS)
            or any(set(p) != set(stats.FLOORS) for p in scores.values())):
        raise ValueError("wrong prior family or panel coverage")
    tests, panels = {}, {}
    for name, panel in scores.items():
        panels[name] = {}
        for domain, arms in panel.items():
            label = f"{name}/{domain}"
            panels[name][domain] = stats._compare(stats._validate(arms, label), label, tests)
    raw = {"prior/" + k: v["p"] for k, v in prior.items()}
    adjusted = paired.holm({**raw, **{k: v["p"] for k, v in tests.items()}})
    for k, row in tests.items():
        row.update(adjusted[k])
    cells = [(d, c) for panel in panels.values() for d, c in panel.items()]
    transitions = [dict(generation=i + 1, **stats._joint([(d, c["steps"][i]) for d, c in cells]))
                   for i in range(base.STEPS)]
    endpoint = stats._joint([(d, c["endpoint"]) for d, c in cells])
    controls = {a: stats._joint([(d, c["controls"][a]) for d, c in cells]) for a in stats.CONTROLS}
    result = dict(panels=panels, transitions=transitions, endpoint=endpoint, controls=controls,
                  holm=adjusted, method=dict(family_size=len(adjusted), seed=transfer_reading.SEED,
                                             resamples=transfer_reading.RESAMPLES))
    for key, streak, gate in (("positive", "common", "descriptive"),
                              ("practical", "practical", "practical"),
                              ("significant", "significant", "inferential"),
                              ("practical_significant", "practical_significant", "practical_inferential"),
                              ("loo_positive", "loo", "loo")):
        count = transfer_reading._longest(transitions, "joint_" + key)
        result[f"longest_{streak}_streak"] = count
        result[f"{gate}_passed"] = endpoint["joint_" + key] and count >= 2
    for gate, arm in (("recurrence", "batch"), ("transfer", "isolated")):
        result[gate + "_positive"] = controls[arm]["joint_positive"]
        result[gate + "_passed"] = controls[arm]["joint_significant"]
    return result


def evaluate(frozen, fingerprints=code, prior_folder=base.FOLDER, expected=164,
             loader=base.meta_holdout.load, ids=base.IDS, indices=base.INDICES):
    if (frozen["digest"] != digest({k: v for k, v in frozen.items() if k != "digest"})
            or frozen["code"] != fingerprints()):
        raise ValueError("training record or code changed")
    panels, info = loader(frozen["source"])
    if info["ids_sha256"] != ids or info["index_sha256"] != indices:
        raise ValueError("changed evaluation items")
    prior = json.loads((prior_folder / "scores.json").read_bytes())["reading"]["holm"]
    scores, times, budget = {}, {}, {}
    for name, panel in panels.items():
        scores[name], times[name] = {}, {}
        fitted = frozen["panels"][name]
        for domain, rows in panel.items():
            scores[name][domain], times[name][domain] = base.score_domain(rows, fitted["states"])
        budget[name] = base.costs(fitted["cpu"], times[name])
    return dict(fit_digest=frozen["digest"], source=info, scores=scores, cpu=times,
                budget=budget, reading=reading(scores, prior, expected))


def run(folder=FOLDER, fingerprints=code, evolve=base.evolve, prior=base.FOLDER, family=164):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("fit", "score"))
    parser.add_argument("--frozen", type=Path, default=folder / "rules.json")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("choose an unused output file")
    result = (fit(fingerprints, evolve) if args.stage == "fit"
              else evaluate(json.loads(args.frozen.read_bytes()), fingerprints, prior, family))
    save_new(args.out, result)


if __name__ == "__main__":
    run()
