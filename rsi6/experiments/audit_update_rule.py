"""Read-only audit. Run python -m rsi6.experiments.audit_update_rule [results-folder]."""
import hashlib
import json
import math
import os
from pathlib import Path
import sys

for setting in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[setting] = "1"
import numpy as np
from rsi6.experiments import meta_holdout
from rsi6.learner import skill_transfer as policy


PANELS = ("A", "B")
FORMS = {"forecasting": "True", "regression": "False"}
EXPERTS = {
    "True": ("last", "smooth", "damped_drift", "seasonal", "difference_ar", "theta"),
    "False": ("nearest", "ridge", "quadratic", "signed_power", "local_linear", "log_kernel"),
}
LEARNED = ("full", "isolated", "reset", "reversed", "batch")
ARMS = (*LEARNED, "fixed", "shared")
COUNT = 102263
TOLERANCE = 1e-12


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode()).hexdigest()


def split_check(source, fitted, held):
    check(set(fitted) == set(held) == set(PANELS), "panel names")
    for domain, form in FORMS.items():
        seen = set()
        for panel in PANELS:
            train = source["ids"][panel][domain]["train"]
            tasks = held[panel][domain]
            keys = [t.key for t in tasks]
            check(all(t.ordered == (form == "True") for t in tasks), "wrong task form")
            check(len(keys + train) == len(set(keys + train)) and not seen.intersection(keys + train),
                  f"{panel}/{domain} repeated training or evaluation ID")
            seen.update(keys + train)
            if form == "True":
                check(not set(source["forecasting"]["train_groups"]).intersection(t.group for t in tasks),
                      "training group in held-out series")
            else:
                check(all(t.group == "medium" for t in tasks), "unexpected regression evaluation tier")
            part = fitted[panel]
            blocks = part["wave_ids"] + [part["probe_ids"]]
            size, extra = divmod(len(train), 7)
            check(len(blocks) == 7 and size >= 2, "expected six waves and one probe")
            start = 0
            for i, block in enumerate(blocks):
                stop = start + size + (i < extra)
                check(block[form] == train[start:stop], f"{panel}/{domain} split {i}")
                start = stop


def coordinates(state, form):
    check(state["version"] == 1 and len(state["shared"]) == 4, "invalid state")
    vector = [*state["shared"], *(state["bias"].get(k, 0.0) for k in EXPERTS[form])]
    check(all(map(math.isfinite, vector)), "non-finite state")
    return vector


def policy_matrix(part, form):
    states = part["states"]
    check(set(states) == set(ARMS) and all(len(s) == 7 for s in states.values()), "arm lengths")
    check(all(s == states["fixed"][0] for s in states["fixed"]), "fixed has drifted")
    check(all(s == states["shared"][0] for s in states["shared"]), "shared has drifted")
    check(all(states[a][0] == states["fixed"][0] for a in LEARNED), "cold states disagree")
    check(states["batch"][1] == states["full"][1], "G1 batch differs from full")
    vectors = np.array([[coordinates(s[form], form) for s in states[a]] for a in ARMS])
    # Measure displacement from the four-dimensional cold prior and zero biases.
    steps = vectors.copy()
    steps[:, :, 0] -= 1.0
    lengths = np.sqrt(np.sum(steps ** 2, axis=2))
    norm_error = np.max(np.abs(lengths[:len(LEARNED)] - lengths[ARMS.index("fixed"), 0]))
    return vectors.reshape(-1, 10), float(norm_error)


def recompute(task, vectors):
    # All 49 policy/step pairs at once, in arm-major order. Query labels enter
    # only after the predictions have been formed.
    features, proposals = policy.describe(task.x, task.y, task.q, task.ordered)
    logits = np.einsum("ij,kj->ik", vectors[:, :4], features) + vectors[:, 4:]
    unscaled = np.exp(logits - np.amax(logits, axis=1, keepdims=True))
    weights = unscaled / np.sum(unscaled, axis=1, keepdims=True)
    prediction = np.einsum("ij,jk->ik", weights, proposals)
    y = task.target
    check(prediction.shape == (len(vectors), len(y)) and np.isfinite(prediction).all()
          and np.isfinite(y).all(), "non-finite or misaligned prediction")
    residual = prediction - y
    if task.ordered:
        ratio = np.abs(residual) / (np.abs(prediction) + np.abs(y) + 1e-12)
        return np.maximum(0.0, 1.0 - ratio.mean(axis=1))
    centered = y - y.mean()
    sst = centered @ centered
    if sst == 0:
        return np.zeros(len(vectors))
    return np.clip(1.0 - np.einsum("ij,ij->i", residual, residual) / sst, 0.0, 1.0)


def audit(folder):
    fit = json.loads((folder / "rules.json").read_bytes())
    result = json.loads((folder / "scores.json").read_bytes())
    recorded = fit.pop("digest")
    check(digest(fit) == recorded == result["fit_digest"], "fit digest or score linkage")
    changed = [path for path, expected in fit["code"].items()
               if hashlib.sha256((Path("rsi6") / path).read_text(encoding="utf-8").encode()).hexdigest()
               != expected]
    held, info = meta_holdout.load(fit["source"])
    check(info == result["source"] and digest(info["ids"]) == info["ids_sha256"], "holdout metadata")
    plans = [f for f in (folder / "PLAN.md", Path("rsi6/results/update_rule/PLAN.md")) if f.exists()]
    check(any(all(info[key] in text for key in ("ids_sha256", "index_sha256"))
              for text in (f.read_text(encoding="utf-8") for f in plans)), "unregistered holdout")
    split_check(fit["source"], fit["panels"], held)
    scores = result["scores"]
    check(set(scores) == set(PANELS), "unexpected score panels")
    checked, norm_error, worst, means_error = 0, 0.0, 0.0, 0.0
    cells = {}
    for panel in PANELS:
        check(set(scores[panel]) == set(FORMS), "unexpected domains")
        for domain, form in FORMS.items():
            tasks = held[panel][domain]
            rows = scores[panel][domain]
            check(set(rows) == set(ARMS), "unexpected score arms")
            vectors, error = policy_matrix(fit["panels"][panel], form)
            norm_error = max(norm_error, error)
            stored = np.asarray([rows[a] for a in ARMS], dtype=float)
            check(stored.shape == (len(ARMS), 7, len(tasks)) and np.isfinite(stored).all()
                  and np.all((stored >= 0) & (stored <= 1)), "invalid stored scores")
            rebuilt = np.stack([recompute(t, vectors) for t in tasks], axis=-1).reshape(stored.shape)
            check(np.isfinite(rebuilt).all(), "non-finite reconstructed scores")
            discrepancy = float(np.max(np.abs(stored - rebuilt)))
            means = result["reading"]["panels"][panel][domain]["means"]
            reported = np.array([means[a] for a in ARMS])
            check(reported.shape == (len(ARMS), 7) and np.isfinite(reported).all(), "invalid means")
            means_error = max(means_error, float(np.max(np.abs(reported - rebuilt.mean(axis=-1)))))
            worst = max(worst, discrepancy)
            checked += stored.size
            cells[f"{panel}/{domain}"] = dict(items=len(tasks), checked=stored.size,
                                              max_abs_error=discrepancy, norm_error=error)
    passed = (not changed and checked == COUNT and max(worst, means_error, norm_error) <= TOLERANCE)
    return dict(passed=passed, checked=checked, max_abs_error=worst, norm_error=norm_error,
                max_mean_error=means_error, tolerance=TOLERANCE, split_checked=True,
                fit_digest=recorded, changed_files=changed, ids_sha256=info["ids_sha256"],
                index_sha256=info["index_sha256"], cells=cells)


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("rsi6/results/update_rule")
    if not path.is_dir() and len(path.parts) == 1:
        path = Path("rsi6/results") / path
    report = audit(path)
    print(json.dumps(report, sort_keys=True, allow_nan=False))
    sys.exit(0 if report["passed"] else 1)
