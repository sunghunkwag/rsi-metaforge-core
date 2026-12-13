"""Train on quarterly histories, then measure frozen optimizers on unrelated tasks."""
import argparse
import hashlib
import json
from pathlib import Path
from time import process_time

import numpy as np

from rsi6.experiments import cold_allocation, cold_classes, optimizer_reading as stats
from rsi6.experiments import optimizer_stream as source
from rsi6.experiments.resume_latent_stream import save_new
from rsi6.kernel.ledger import digest
from rsi6.learner import recursive_optimizer as opt


ROOT = source.ROOT
FOLDER = ROOT / "results/recursive_optimizer"
PRIOR = "results/update_rule_fix3/confirmation.json"
FILES = ("learner/recursive_optimizer.py", "experiments/optimizer_stream.py",
         "experiments/dev_recursive_optimizer.py", "experiments/cold_allocation.py",
         "experiments/cold_classes.py", "experiments/optimizer_reading.py",
         "experiments/paired.py", "experiments/transfer_reading.py",
         "experiments/transfer_panels.py", "environments/knapsack.py",
         "results/recursive_optimizer/PLAN.md", PRIOR)
TRAIN = "2e46b634df1a88833d143d6bb0538807e0e61f6431c35b8776c87f03e6b2283b"
CLASSES = "1fbab13532ac39951af85742ea32a282ac2258ff8dd415573d5f6813093b2a33"
ALLOCATION = "0eecd988549f8e1885a76ff817e5f45dbc797bfeab7dd39a494b14a9a11e5000"
TRAINED = ("recursive", "ordinary", "linear", "reset", "reverse")
DECAY = .001


def fingerprints():
    return {name: hashlib.sha256((ROOT / name).read_text(encoding="utf-8").encode()).hexdigest()
            for name in FILES}


def rotate(arms, g):
    i = g % len(arms)
    return arms[i:] + arms[:i]


def timed(fn, repeats):
    start = process_time()
    for _ in range(repeats):
        result = fn()
    return result, (process_time() - start) / repeats


def skills_only(parent, batch, validation, guard):
    """Retain the learned lag weights without allowing any change to the rule."""
    theta, _ = opt.parameters(parent)
    start = parent.get("lags", [0.] * source.LAGS)
    fitted = batch.run(theta, start)[1].mean(axis=0)
    before, after = (validation.run(theta, x)[0] for x in (start, fitted))
    old, retained = (guard.run(theta, x)[0] for x in (start, fitted))
    keep = after < before - 1e-12 and retained <= old + 1e-12
    return (dict(**opt.initial(), lags=fitted.tolist() if keep else start),
            dict(accepted=keep, before=before, after=after, retention_before=old,
                 retention_after=retained))


def fit_panel(history, ids):
    if len(ids) != 2 * stats.GENERATIONS + 1 or len(set(sum(ids, []))) != sum(map(len, ids)):
        raise ValueError("invalid source partition")

    def tasks(keys):
        return source.Curve([history[key][-60:] for key in keys])

    states = {a: [opt.initial()] for a in stats.ARMS}
    logs = {a: [] for a in (*TRAINED, "skills")}
    cpu = {a: [] for a in logs}
    start = process_time()
    guard = tasks(ids[0])
    setup = process_time() - start
    for g in range(1, stats.GENERATIONS + 1):
        start = process_time()
        batch, validation = tasks(ids[2*g-1]), tasks(ids[2*g])
        setup += process_time() - start
        if g == 1:
            start = process_time()
            # Fixed for every trained arm and every later generation in this panel.
            scale = max(1e-8, float(np.linalg.norm(opt.derivative(batch, np.zeros(opt.WIDTH)))) / .09)
            calibration = process_time() - start
        for a in rotate(stats.ARMS, g):
            parent = states[a][-1]
            if a in logs:
                if a == "skills":
                    def run():
                        return skills_only(parent, batch, validation, guard)
                else:
                    def run():
                        return opt.advance(parent, batch, validation, guard, scale, arm=a)
                (child, report), elapsed = timed(run, 8)
                logs[a].append(report)
                cpu[a].append(elapsed)
            else:
                child = opt.initial()
            states[a].append(child)
    costs = {a: setup + sum(cpu[a]) + (calibration if a in TRAINED else 0.) if a in logs else 0.
             for a in stats.ARMS}
    return dict(states=states, logs=logs, scale=scale, cpu=cpu, setup=setup, calibration=calibration,
                costs=costs, trained_ratio=ratio([costs[a] for a in TRAINED]))


def fit():
    history, info = source.load(stats.GENERATIONS)
    if info["ids_sha256"] != TRAIN:
        raise ValueError("source changed")
    fitted = {p: fit_panel(history, ids) for p, ids in info["ids"].items()}
    body = dict(panels=fitted, source=info, code=fingerprints(), steps=source.STEPS)
    return dict(**body, digest=digest(body))


def ratio(values):
    return max(values) / min(values) if min(values) > 0 else None


def design(x, q):
    center, spread = x.mean(axis=0), x.std(axis=0)
    def transform(a):
        return np.column_stack(((a - center) / np.where(spread > 1e-12, spread, 1.), np.ones(len(a))))
    return transform(x), transform(q)


def log_probabilities(logits):
    shifted = logits - logits.max(axis=1, keepdims=True)
    return shifted - np.log(np.exp(shifted).sum(axis=1, keepdims=True))


class Classification:
    """A cold regularized multinomial fit. No query outcomes enter the objective."""
    def __init__(self, x, y, q):
        self.x, self.q = design(x, q)
        self.y = np.eye(int(y.max()) + 1)[y]
        self.start = np.zeros((self.x.shape[1], self.y.shape[1]))
        self.scale = float(.5 * np.linalg.norm(self.x, ord=2)**2 / len(x) + DECAY)

    def gradient(self, w):
        error = np.exp(log_probabilities(self.x @ w)) - self.y
        return self.x.T @ error / len(self.x) + DECAY * w

    def predict(self, state, accelerated, steps):
        w = opt.solve(state, self.start, self.gradient, self.scale, steps, accelerated=accelerated)
        return log_probabilities(self.q @ w)


def acquire(state, arm, tasks, allocations, steps):
    accelerated = arm == "accelerated"
    logits = {name: task.predict(state, accelerated, steps) for name, task in tasks.items()}
    prices = [opt.solve(state, p.start, p.gradient, p.scale, steps, p.project, accelerated=accelerated)
              for p in allocations]
    return logits, prices


def outcomes(predictions, classes, allocations):
    logits, prices = predictions
    scores, accuracy = {}, {}
    for domain, logs in logits.items():
        targets = classes[domain][3]
        scores[domain] = logs[np.arange(len(logs)), targets].tolist()
        accuracy[domain] = float(np.mean(logs.argmax(axis=1) == targets))
    results = [p.metrics(x) for p, x in zip(allocations, prices)]
    for key in ("bound", "feasible"):
        scores[key] = [row[key] for row in results]
    return scores, accuracy, results


def evaluate_panel(states, classes, allocations):
    tasks = {name: Classification(*raw[:3]) for name, raw in classes.items()}
    runs = stats.GENERATIONS + 1
    scores = {d: {a: [] for a in stats.ARMS} for d in stats.DOMAINS}
    accuracy = {d: {a: [] for a in stats.ARMS} for d in classes}
    times, details = ({a: [] for a in stats.ARMS} for _ in range(2))

    def work(a, g, steps):
        return acquire(states[a][g], a, tasks, allocations, steps)

    for g in range(runs):
        for a in rotate(stats.ARMS, g):
            result, seconds = timed(lambda: work(a, g, source.STEPS), 3)
            times[a].append(seconds)
            row, rates, decisions = outcomes(result, classes, allocations)
            for domain, values in row.items():
                scores[domain][a].append(values)
            for domain, value in rates.items():
                accuracy[domain][a].append(value)
            details[a].append(decisions)
    totals = {a: sum(times[a]) for a in times}
    matched = {}
    # If total acquisition CPU differs materially, increase only the cheaper
    # arm's useful gradient budget. No selection by outcome.
    for a in stats.CONTROLS + ("frozen",):
        low, high = sorted(("recursive", a), key=totals.get)
        if totals[high] <= 1.15 * totals[low]:
            continue
        attempts = []
        for steps in range(source.STEPS + 1, 2 * source.STEPS + 1):
            result, seconds = timed(lambda: [work(low, g, steps) for g in range(runs)], 3)
            attempts.append(dict(steps=steps, cpu=seconds))
            if abs(seconds / totals[high] - 1) <= .10:
                matched[a] = dict(arm=low, attempts=attempts, matched=True,
                                  scores=[outcomes(o, classes, allocations)[0] for o in result])
                break
        else:
            matched[a] = dict(arm=low, attempts=attempts, matched=False)
    return scores, accuracy, details, dict(times=times, totals=totals, ratio=ratio(list(totals.values())),
                                           matched=matched)


def evaluate(frozen):
    if (frozen["digest"] != digest({k: v for k, v in frozen.items() if k != "digest"})
            or frozen["code"] != fingerprints() or frozen["source"]["ids_sha256"] != TRAIN):
        raise ValueError("changed source, checkpoint or code")
    classes, class_info = cold_classes.load()
    allocations, allocation_info = cold_allocation.load()
    if digest(class_info) != CLASSES or digest(allocation_info) != ALLOCATION:
        raise ValueError("changed probe partitions")
    scores, accuracy, details, cpu = {}, {}, {}, {}
    for p in stats.PANELS:
        scores[p], accuracy[p], details[p], cpu[p] = evaluate_panel(
            frozen["panels"][p]["states"], classes[p], allocations[p])
    prior = json.loads((ROOT / PRIOR).read_bytes())["reading"]["holm"]
    return dict(fit_digest=frozen["digest"], classes=class_info, allocation=allocation_info,
                scores=scores, accuracy=accuracy, decisions=details, cpu=cpu,
                reading=stats.reading(scores, prior))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("fit", "score"))
    parser.add_argument("--frozen", type=Path, default=FOLDER / "rules.json")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("choose an unused output")
    save_new(args.out, fit() if args.stage == "fit" else evaluate(json.loads(args.frozen.read_bytes())))
