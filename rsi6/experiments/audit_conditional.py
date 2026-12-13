"""Reconstruct each conditional policy and its scores without the fitting or scoring code."""
import argparse
import hashlib
import json
from pathlib import Path

from rsi6.experiments.audit_update_rule import (
    ARMS, COUNT, FORMS, LEARNED, PANELS, TOLERANCE, check, coordinates, digest, split_check,
)
import numpy as np

from rsi6.experiments import meta_holdout, rule_confirmation
from rsi6.learner import skill_transfer as policy


ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "results/update_rule_fix3"
PRIOR = np.array([1.0] + [0.0] * 9)


def prepare(states, form):
    """Collect the static vectors and conditional parameters in arm-major order."""
    check(set(states) == set(ARMS) and all(len(seq) == 7 for seq in states.values()), "arm lengths")
    for arm in ("fixed", "shared"):
        check(all(s == states[arm][0] for s in states[arm]), f"{arm} drifted")
    check(all(states[a][0] == states["fixed"][0] for a in LEARNED), "cold states disagree")
    check(states["batch"][1] == states["full"][1], "G1 batch differs from full")
    fixed = np.array(coordinates(states["fixed"][0][form], form)) - PRIOR
    vectors = np.empty((len(ARMS) * 7, 10))
    dynamic = []
    for i, arm in enumerate(ARMS):
        for g, pair in enumerate(states[arm]):
            state = pair[form]
            index = i * 7 + g
            if "contextual" not in state:
                vectors[index] = coordinates(state, form)
                continue
            check(arm in LEARNED and g > 0 and state["contextual"] == 1, "invalid conditional state")
            raw = np.asarray(state["raw"], dtype=float)
            context = np.asarray(state["context"], dtype=float)
            length = float(state["length"])
            check(raw.shape == (10,) and context.shape == (4,) and np.isfinite(raw).all()
                  and np.isfinite(context).all() and 0 <= length < np.inf, "invalid conditional parameters")
            dynamic.append((index, raw, length, context))
    return vectors, dynamic, fixed


def reconstruct(features, prepared):
    """Build one observation's policy vectors and check every learned step against fixed."""
    vectors, dynamic, fixed = prepared
    vectors = vectors.copy()
    centered = features - features.mean(axis=0)
    lengths = np.sqrt(np.sum(centered ** 2, axis=0))
    columns = centered / np.where(lengths > 1e-12, lengths, 1.0)
    for index, raw, length, context in dynamic:
        direction = raw.copy()
        direction[4:] += length * (columns @ context)
        size = np.sqrt(direction @ direction)
        step = fixed if size == 0 else length * direction / size
        vectors[index] = PRIOR + step
    displacement = vectors[:7 * len(LEARNED)] - PRIOR
    observed = np.sqrt(np.sum(displacement ** 2, axis=1))
    error = float(np.max(np.abs(observed - np.sqrt(fixed @ fixed))))
    check(np.isfinite(error) and np.isfinite(vectors).all(), "invalid reconstructed policy")
    return vectors, error


def recompute(task, prepared):
    # Use one description for both conditioning and prediction. Targets enter only below.
    features, proposals = policy.describe(task.x, task.y, task.q, task.ordered)
    vectors, error = reconstruct(features, prepared)
    logits = np.einsum("ij,kj->ik", vectors[:, :4], features) + vectors[:, 4:]
    weights = np.exp(logits - logits.max(axis=1, keepdims=True))
    weights /= weights.sum(axis=1, keepdims=True)
    prediction = np.einsum("ij,jk->ik", weights, proposals)
    y = task.target
    check(prediction.shape == (len(vectors), len(y)) and np.isfinite(prediction).all()
          and np.isfinite(y).all(), "invalid query arrays")
    residual = prediction - y
    if task.ordered:
        ratio = np.abs(residual) / (np.abs(prediction) + np.abs(y) + 1e-12)
        return np.maximum(0.0, 1.0 - ratio.mean(axis=1)), error
    centered = y - y.mean()
    spread = centered @ centered
    if spread == 0:
        return np.zeros(len(vectors)), error
    return np.clip(1.0 - np.sum(residual ** 2, axis=1) / spread, 0.0, 1.0), error


def compare(tasks, states, form, rows, means):
    check(set(rows) == set(means) == set(ARMS), "unexpected arms")
    stored = np.asarray([rows[a] for a in ARMS], dtype=float)
    check(stored.shape == (len(ARMS), 7, len(tasks)) and np.isfinite(stored).all()
          and np.all((stored >= 0) & (stored <= 1)), "invalid stored scores")
    reported = np.asarray([means[a] for a in ARMS], dtype=float)
    check(reported.shape == stored.shape[:2] and np.isfinite(reported).all(), "invalid means")
    prepared = prepare(states, form)
    results, errors = zip(*(recompute(task, prepared) for task in tasks))
    rebuilt = np.stack(results, axis=-1).reshape(stored.shape)
    check(np.isfinite(rebuilt).all(), "invalid reconstructed scores")
    return dict(items=len(tasks), checked=stored.size, norm_error=max(errors),
                max_abs_error=float(np.max(np.abs(stored - rebuilt))),
                max_mean_error=float(np.max(np.abs(reported - rebuilt.mean(axis=-1)))))


def audit(confirmation=False):
    fit = json.loads((FOLDER / "rules.json").read_bytes())
    result = json.loads((FOLDER / ("confirmation.json" if confirmation else "scores.json")).read_bytes())
    recorded = fit.pop("digest")
    check(digest(fit) == recorded == result["fit_digest"], "fit digest or score linkage")
    changed = [path for path, expected in fit["code"].items()
               if hashlib.sha256((ROOT / path).read_text(encoding="utf-8").encode()).hexdigest() != expected]
    if confirmation:
        held, info = rule_confirmation.load(fit["source"])
        check(info["ids_sha256"] == rule_confirmation.IDS
              and info["index_sha256"] == rule_confirmation.INDICES, "unregistered confirmation")
    else:
        held, info = meta_holdout.load(fit["source"])
        plan = (ROOT / "results/update_rule/PLAN.md").read_text(encoding="utf-8")
        check(all(info[key] in plan for key in ("ids_sha256", "index_sha256")), "unregistered holdout")
    check(info == result["source"] and digest(info["ids"]) == info["ids_sha256"], "holdout metadata")
    split_check(fit["source"], fit["panels"], held)
    scores = result["scores"]
    check(set(scores) == set(PANELS), "unexpected score panels")
    cells = {}
    for panel in PANELS:
        check(set(scores[panel]) == set(FORMS), "unexpected domains")
        for domain, form in FORMS.items():
            tasks = held[panel][domain]
            check([task.key for task in tasks] == info["ids"][panel][domain], "task order")
            if domain == "forecasting":
                check(len(tasks) == (354 if confirmation else 1024), "unexpected series count")
            cells[f"{panel}/{domain}"] = compare(
                tasks, fit["panels"][panel]["states"], form, scores[panel][domain],
                result["reading"]["panels"][panel][domain]["means"])
    checked = sum(cell["checked"] for cell in cells.values())
    expected = (2 * 354 + 39) * 7 * len(ARMS) if confirmation else COUNT
    errors = {key: max(cell[key] for cell in cells.values())
              for key in ("max_abs_error", "max_mean_error", "norm_error")}
    passed = not changed and checked == expected and max(errors.values()) <= TOLERANCE
    return dict(passed=passed, confirmation=confirmation, checked=checked, **errors,
                tolerance=TOLERANCE, split_checked=True, fit_digest=recorded, changed_files=changed,
                ids_sha256=info["ids_sha256"], index_sha256=info["index_sha256"], cells=cells)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirmation", action="store_true")
    report = audit(parser.parse_args().confirmation)
    print(json.dumps(report, sort_keys=True, allow_nan=False))
    raise SystemExit(0 if report["passed"] else 1)
