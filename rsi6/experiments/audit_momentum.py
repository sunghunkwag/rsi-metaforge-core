"""Independent scalar replay of the archived G16 to G24 momentum experiment."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from rsi6.experiments import audit_optimizer_continuation as archive
from rsi6.experiments import cold_allocation, cold_classes, large_allocation
from rsi6.experiments.audit_optimizer import CLASSES, PANELS, TOLERANCE, check, discrepancy
from rsi6.kernel.ledger import digest


ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "results/momentum_transfer"
TRAIN = "1a6edaeacb7e5af7923fe31d99eab34fcabc4a31e85aebefe1e9cbe05be38e13"
DEVELOPMENT = "0eecd988549f8e1885a76ff817e5f45dbc797bfeab7dd39a494b14a9a11e5000"
CLASS_DATA = "1fbab13532ac39951af85742ea32a282ac2258ff8dd415573d5f6813093b2a33"
CONFIRMATION = "5f12e35c844d5e9e7bec8005f5c4d6fc902c5fe93cb6048cbfc716a7ce2cd18e"
MODES = dict(full="project", ordinary="project", restart="restart", plain="plain")
ARMS = (*MODES, "frozen", "accelerated")


def read(path):
    return json.loads(path.read_bytes())


def verify_fit(fit, parent, signature):
    check(fit["digest"] == digest({k: v for k, v in fit.items() if k != "digest"})
          and fit["parent"] == signature, "invalid fit digest or G16 linkage")
    previous, current = parent["source"], fit["source"]
    check(current["ids_sha256"] == digest(current["ids"]) == TRAIN
          and all(current[k] == previous[k] for k in ("manifest", "salt")), "changed source")
    check(set(fit["panels"]) == set(current["ids"]) == set(PANELS), "unexpected panels")
    seen = set()
    for p in PANELS:
        blocks = current["ids"][p]
        check(len(blocks) == 49 and blocks[:33] == previous["ids"][p], "changed G16 prefix")
        for block in blocks:
            check(len(set(block)) == len(block) == 64 and not seen.intersection(block),
                  "reused or missing source history")
            seen.update(block)
        old, new = parent["panels"][p], fit["panels"][p]
        check(new["scale"] == old["scale"] > 0 and set(new["logs"]) == set(MODES)
              and set(new["states"]) == set(ARMS), "changed calibration or incomplete records")
        for arm, states in new["states"].items():
            mode = "accelerated" if arm == "accelerated" else "plain"
            check(len(states) == 9 and states[0] == dict(old["states"]["recursive"][-1], mode=mode),
                  "wrong starting rule")
            if arm not in MODES:
                check(states == [states[0]] * 9, "static control changed")
                continue
            logs = new["logs"][arm]
            check(len(logs) == 8, "incomplete gate history")
            for before, after, log in zip(states, states[1:], logs):
                proposal = log["proposal"]
                vals = np.asarray([proposal["theta"], proposal["velocity"]], dtype=float)
                check(proposal["version"] == 1 and proposal["mode"] == MODES[arm]
                      and vals.shape == (2, 5) and np.isfinite(vals).all()
                      and discrepancy(vals[0] - before["theta"], vals[1]) <= 1e-12,
                      "invalid proposed state")
                a, b, old_loss, new_loss = (log[key] for key in
                    ("before", "after", "retention_before", "retention_after"))
                check(np.isfinite([a, b, old_loss, new_loss]).all(), "non-finite gate")
                accept = b < a - 1e-12 and new_loss <= old_loss + 1e-12
                check(log["accepted"] is accept and after == (proposal if accept else before),
                      "gate or rollback mismatch")
    return len(seen)


def solve(state, start, gradient, scale, nonnegative=False):
    """Use one trajectory per task. No shared batch operations or optimizer calls."""
    a, b, c, d, e = state["theta"]
    mode = state["mode"]
    check(mode in (*MODES.values(), "accelerated"), "unexpected rule mode")
    x, previous = start.copy(), start.copy()
    for i in range(12):
        v = x - previous
        if mode == "accelerated":
            y = x + i / (i + 3) * v
            proposal = y - gradient(y) / scale
        else:
            h = -gradient(x + .45 * np.tanh(e) * v) / scale
            size = np.linalg.norm(h) * np.linalg.norm(v)
            product = float(np.sum(h * v))
            cosine = product / size if size > 1e-30 else 0.
            if product < 0 and mode == "restart":
                v = np.zeros_like(v)
            elif product < 0 and mode == "project":
                unit = h / np.linalg.norm(h)
                v = v - unit * np.sum(v * unit)
            proposal = x + (1 + .3 * np.tanh(a + b * cosine)) * h + .9 * np.tanh(c + d * cosine) * v
        previous, x = x, np.maximum(0., proposal) if nonnegative else proposal
    check(np.isfinite(x).all(), "invalid final parameters")
    return x


def classifier(task):
    x, y, q, labels, _ = task
    center, sd = x.mean(axis=0), x.std(axis=0)
    sd = np.where(sd > 1e-12, sd, 1.)
    design, query = [np.column_stack(((a - center) / sd, np.ones(len(a)))) for a in (x, q)]
    onehot = np.eye(int(max(y)) + 1)[y]
    start = np.zeros((design.shape[1], onehot.shape[1]))
    scale = .5 * np.linalg.norm(design, ord=2)**2 / len(x) + .001

    def gradient(w):
        logits = design @ w
        prob = np.exp(logits - logits.max(axis=1, keepdims=True))
        prob /= prob.sum(axis=1, keepdims=True)
        return design.T @ (prob - onehot) / len(x) + .001 * w

    def evaluate(state):
        logits = query @ solve(state, start, gradient, scale)
        logp = logits[np.arange(len(labels)), labels] - np.logaddexp.reduce(logits, axis=1)
        return logp, np.mean(logits.argmax(axis=1) == labels)

    return evaluate


def allocation(problem):
    profit, use, capacity = problem._profit, problem._use, problem._limit
    row_unit = use.mean(axis=1)
    p, r, b = profit / profit.mean(), use / row_unit[:, None], capacity / row_unit
    scale = np.linalg.norm(r, ord=2)**2 / .4

    def gradient(x):
        return b - r @ (1 / (1 + np.exp((r.T @ x - p) / .1)))

    def evaluate(state, record):
        prices = solve(state, np.zeros_like(b), gradient, scale, nonnegative=True)
        reduced = p - r.T @ prices
        upper = profit.mean() * (b @ prices + reduced[reduced > 0].sum())
        load, chosen = np.zeros_like(b), []
        for item in np.argsort(-reduced, kind="stable"):
            candidate = load + use[:, item]
            if np.all(candidate <= capacity):
                load = candidate
                chosen.append(int(item))
        value = float(profit[chosen].sum())
        best = problem._reference(problem.key)
        check(record["selected"] == chosen and record["profit"] == value
              and np.isclose(record["upper"], upper, rtol=1e-12, atol=1e-10)
              and upper >= max(best, value) - upper * 1e-10, f"invalid selection or bound {problem.key}")
        scores = (min(1., best / upper), min(1., value / best))
        check(discrepancy([record["bound"], record["feasible"]], scores) <= TOLERANCE,
              f"invalid allocation scores {problem.key}")
        return scores

    return evaluate


def audit(folder=FOLDER, confirmation=False, prior=None):
    parent, signature = archive.checkpoint("continuation.json", archive.EXTENDED)
    fit = read(folder / "rules.json")
    histories = verify_fit(fit, parent, signature)
    # The continuation stored three basename keys instead of package-relative paths.
    paths = {"continue_optimizer.py": ROOT / "experiments/continue_optimizer.py",
             "CONTINUATION.md": archive.FOLDER / "CONTINUATION.md",
             "rules.json": archive.FOLDER / "rules.json"}
    for key, sha in fit["code"].items():
        path = paths.get(key, ROOT / key)
        check(hashlib.sha256(path.read_text(encoding="utf-8").encode()).hexdigest() == sha,
              f"changed file {key}")
    scores = read(folder / ("confirmation.json" if confirmation else "scores.json"))
    previous = read(prior or (folder / "scores.json" if confirmation else archive.FOLDER / "late_scores.json"))
    check(scores["fit_digest"] == fit["digest"] and scores["prior_digest"] == digest(previous),
          "wrong result linkage")
    if confirmation:
        check(previous["fit_digest"] == fit["digest"], "wrong confirmation checkpoint")
        allocations, ai = large_allocation.load()
        classes, ci = {p: {} for p in PANELS}, {}
    else:
        allocations, ai = cold_allocation.load()
        classes, ci = cold_classes.load()
        check(digest(ci) == CLASS_DATA, "unregistered class data")
    check(digest(ai) == (CONFIRMATION if confirmation else DEVELOPMENT)
          and ai == scores["allocation"] and ci == scores["classes"], "unregistered evaluation inputs")
    check(set(scores["panels"]) == set(PANELS), "wrong result panels")
    indices = (8,) if confirmation else range(9)
    checked = acc_count = selections = 0
    errors = dict.fromkeys(("bound", "feasible", *(() if confirmation else (*CLASSES, "accuracy"))), 0.)
    for p in PANELS:
        results = scores["panels"][p]
        values, rates, decisions = (results[k] for k in ("scores", "accuracy", "decisions"))
        models = {d: classifier(task) for d, task in classes[p].items()}
        packings = [allocation(task) for task in allocations[p]]
        check(set(values) == {*models, "bound", "feasible"} and set(rates) == set(models), "wrong domains")
        for table in (*values.values(), *rates.values(), decisions):
            check(set(table) == set(ARMS) and all(len(row) == len(indices) for row in table.values()),
                  "incomplete results")
        for arm in ARMS:
            for i, g in enumerate(indices):
                state = fit["panels"][p]["states"][arm][g]
                actual = {}
                for d, evaluate in models.items():
                    actual[d], accuracy = evaluate(state)
                    errors["accuracy"] = max(errors["accuracy"], discrepancy(rates[d][arm][i], accuracy))
                    acc_count += 1
                recorded = decisions[arm][i]
                check(len(recorded) == len(packings), "wrong selection count")
                actual["bound"], actual["feasible"] = zip(
                    *(evaluate(state, row) for evaluate, row in zip(packings, recorded)))
                selections += len(recorded)
                for d, rebuilt in actual.items():
                    errors[d] = max(errors[d], discrepancy(values[d][arm][i], rebuilt))
                    checked += len(rebuilt)
    expected = (1080, 0, 540) if confirmation else (109242, 216, 9720)
    passed = (checked, acc_count, selections) == expected and max(errors.values()) <= TOLERANCE
    return dict(passed=passed, confirmation=confirmation, checked=checked, errors=errors,
                selections=selections, accuracy_summaries=acc_count, logged_gates_checked=64,
                max_abs_error=max(errors.values()), tolerance=TOLERANCE, fit_digest=fit["digest"],
                distinct_histories=histories)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=FOLDER)
    parser.add_argument("--prior", type=Path)
    parser.add_argument("--confirmation", action="store_true")
    options = parser.parse_args()
    report = audit(options.folder, options.confirmation, options.prior)
    print(json.dumps(report, sort_keys=True, allow_nan=False))
    check(report["passed"], "independent momentum replay failed")
