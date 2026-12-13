"""Replay all cold tasks from the archived rules without importing the optimizer."""
import json
from pathlib import Path

import numpy as np

from rsi6.experiments import cold_allocation, cold_classes
from rsi6.kernel.ledger import digest


FOLDER = Path(__file__).resolve().parents[1] / "results/recursive_optimizer"
ARMS = ("recursive", "ordinary", "linear", "reset", "frozen", "skills", "accelerated", "reverse")
PANELS = ("A", "B")
CLASSES = ("digits", "chess")
GENERATIONS = 9  # Includes G0.
TOLERANCE = 1e-10


def check(ok, message):
    if not ok:
        raise ValueError(message)


def solve(theta, accelerated, start, scale, gradient, project):
    """Rebuild each trajectory from a cold start. No test outcomes enter these steps."""
    a, b, c, d, e = theta
    x = np.array(start, dtype=float, copy=True)
    previous = x.copy()
    for i in range(12):
        displacement = x - previous
        look = i / (i + 3) if accelerated else 0.45 * np.tanh(e)
        descent = -gradient(x + look * displacement) / scale
        if accelerated:
            rate, momentum = 1.0, look
        else:
            size = np.linalg.norm(displacement) * np.linalg.norm(descent)
            alignment = np.sum(displacement * descent) / size if size > 1e-30 else 0.0
            rate = 1 + 0.30 * np.tanh(a + b * alignment)
            momentum = 0.90 * np.tanh(c + d * alignment)
        previous, x = x, project(x + rate * descent + momentum * displacement)
    check(np.isfinite(x).all(), "non-finite iterate")
    return x


def classifier(task):
    x, y, q, labels, _ = task
    center, std = x.mean(axis=0), x.std(axis=0)
    std = np.where(std > 1e-12, std, 1.0)
    design, query = [np.column_stack(((z - center) / std, np.ones(len(z)))) for z in (x, q)]
    onehot = np.eye(int(y.max()) + 1)[y]
    start = np.zeros((design.shape[1], onehot.shape[1]))
    scale = 0.5 * np.linalg.norm(design, ord=2) ** 2 / len(design) + 0.001

    def gradient(w):
        z = design @ w
        p = np.exp(z - z.max(axis=1, keepdims=True))
        p /= p.sum(axis=1, keepdims=True)
        return design.T @ (p - onehot) / len(design) + 0.001 * w

    def evaluate(theta, accelerated):
        w = solve(theta, accelerated, start, scale, gradient, lambda z: z)
        logits = query @ w
        log_scores = logits[np.arange(len(labels)), labels] - np.logaddexp.reduce(logits, axis=1)
        return log_scores, np.mean(np.argmax(logits, axis=1) == labels)

    return evaluate


def allocation(problem, theta, accelerated):
    prices = solve(theta, accelerated, problem.start, problem.scale,
                   problem.gradient, problem.project)
    # Derive prices and payoffs in the original units. Reconstruct the two
    # scores independently of Problem.metrics and the environment scorer.
    p, r, limits = problem._profit, problem._use, problem._limit
    unit = p.mean()
    row_units = r.mean(axis=1)
    reduced = p / unit - (r / row_units[:, None]).T @ prices
    upper = unit * (np.dot(limits / row_units, prices) + reduced[reduced > 0].sum())
    load = np.zeros_like(limits)
    profit = 0.0
    for item in np.argsort(-reduced, kind="stable"):
        candidate = load + r[:, item]
        if np.all(candidate <= limits):
            load = candidate
            profit += p[item]
    best = problem._reference(problem.key)
    check(np.all(prices >= 0) and upper >= max(profit, best) - 1e-10 * upper,
          f"invalid dual bound for {problem.key}")
    return min(1.0, best / upper), min(1.0, profit / best)


def discrepancy(observed, expected):
    expected = np.asarray(expected, dtype=float)
    recorded = np.asarray(observed, dtype=float)
    check(recorded.shape == expected.shape and np.isfinite(recorded).all()
          and np.isfinite(expected).all(), "misaligned or non-finite score")
    return float(np.max(np.abs(recorded - expected)))


def audit():
    fit = json.loads((FOLDER / "rules.json").read_bytes())
    scores = json.loads((FOLDER / "scores.json").read_bytes())
    check(fit.pop("digest") == digest(fit) == scores["fit_digest"], "changed fit or linkage")
    classes, ci = cold_classes.load()
    problems, ai = cold_allocation.load()
    check(digest(ci) == "1fbab13532ac39951af85742ea32a282ac2258ff8dd415573d5f6813093b2a33",
          "classification split changed")
    check(digest(ai) == "0eecd988549f8e1885a76ff817e5f45dbc797bfeab7dd39a494b14a9a11e5000",
          "allocation split changed")
    check(set(fit["panels"]) == set(scores["scores"]) == set(scores["accuracy"]) == set(PANELS),
          "missing or unexpected panel")
    count, summaries = 0, 0
    errors = dict.fromkeys((*CLASSES, "bound", "feasible", "accuracy"), 0.0)
    for panel in PANELS:
        states = fit["panels"][panel]["states"]
        values, accuracies = scores["scores"][panel], scores["accuracy"][panel]
        check(set(values) == {*CLASSES, "bound", "feasible"} and set(accuracies) == set(CLASSES),
              "unexpected domain")
        for group in (states, *values.values(), *accuracies.values()):
            check(set(group) == set(ARMS) and all(len(seq) == GENERATIONS for seq in group.values()),
                  "incomplete trajectory")
        evaluate = {name: classifier(classes[panel][name]) for name in CLASSES}
        for arm in ARMS:
            accelerated = arm == "accelerated"
            for g, state in enumerate(states[arm]):
                theta = np.asarray(state["theta"], dtype=float)
                check(theta.shape == (5,) and np.isfinite(theta).all(), "damaged optimizer state")
                actual = {}
                for domain in CLASSES:
                    actual[domain], accuracy = evaluate[domain](theta, accelerated)
                    diff = discrepancy(accuracies[domain][arm][g], accuracy)
                    errors["accuracy"] = max(errors["accuracy"], diff)
                    summaries += 1
                actual["bound"], actual["feasible"] = zip(
                    *(allocation(p, theta, accelerated) for p in problems[panel]))
                for domain, expected in actual.items():
                    diff = discrepancy(values[domain][arm][g], expected)
                    errors[domain] = max(errors[domain], diff)
                    count += len(expected)
    return dict(passed=count == 145656 and summaries == 288 and max(errors.values()) <= TOLERANCE,
                checked=count, accuracy_summaries=summaries, max_abs_error=max(errors.values()),
                errors=errors, tolerance=TOLERANCE, fit_digest=scores["fit_digest"])


if __name__ == "__main__":
    report = audit()
    print(json.dumps(report, sort_keys=True, allow_nan=False))
    if not report["passed"]:
        raise ValueError("independent optimizer replay failed")
