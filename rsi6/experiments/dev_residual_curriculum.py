"""Fit residual updates on M4 and replay frozen policies on two disjoint panels."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from rsi6.experiments.cross_domain_forecasts import ACTIONS, SLOW_FREQUENCIES
from rsi6.experiments.dev_forecast_blends import artifact_bytes, load_panel, predictions as blend_predictions


TRAIN_OFFSET = 1440
TRAIN_SIZE = 3072  # Per frequency
PANELS = {"first": (4512, 2048), "second": (6560, 2048)}
DEFAULT_FOURTH = Path(__file__).resolve().parents[1] / "results/two_domain/forecast-blends.json"


def scale(panel):
    return np.maximum(np.abs(panel.experts[:, 0, :1]), 1e-8)


def leaf_index(panel, feature, threshold):
    if feature is None:
        return np.zeros(len(panel.labels), dtype=int)
    return (panel.x[:, feature] > threshold).astype(int)


def partitions(panel):
    yield None, None
    for feature in range(panel.x.shape[1]):
        cuts = np.quantile(panel.x[:, feature], (.25, .5, .75), method="linear")
        for cut in np.unique(cuts):
            yield feature, float(cut)


def fit_medians(panel, residuals, leaf, count):
    medians = {}
    for frequency, (horizon, _) in SLOW_FREQUENCIES.items():
        groups = [(panel.horizons == horizon) & (leaf == j) for j in range(count)]
        if any(group.sum() < 32 for group in groups):
            return None
        medians[frequency] = [np.median(residuals[group, :horizon], axis=0).tolist() for group in groups]
    return medians


def direction(panel, leaf, medians):
    adjustment = np.zeros_like(panel.experts[:, 0])
    for frequency, (horizon, _) in SLOW_FREQUENCIES.items():
        rows = panel.horizons == horizon
        adjustment[rows, :horizon] = np.asarray(medians[frequency])[leaf[rows]]
    return adjustment * scale(panel)


def predict(panel, policy):
    incumbent = panel.experts[:, 0].copy()
    for step in policy:
        leaf = leaf_index(panel, step["feature"], step["threshold"])
        incumbent += step["alpha"] * direction(panel, leaf, step["medians"])
    return incumbent


def update(panel, parent, alphas=(.5,)):
    incumbent = predict(panel, parent)
    residuals = (panel.actual - incumbent) / scale(panel)
    best = float(panel.losses(incumbent).mean())
    winner = None
    for feature, threshold in partitions(panel):
        leaf = leaf_index(panel, feature, threshold)
        medians = fit_medians(panel, residuals, leaf, 1 if feature is None else 2)
        if medians is None:
            continue
        adjustment = direction(panel, leaf, medians)
        for alpha in alphas:
            score = float(panel.losses(incumbent + alpha * adjustment).mean())
            if score < best:
                best = score
                winner = dict(feature=feature, threshold=threshold, alpha=alpha, medians=medians)
    return list(parent) if winner is None else [*parent, winner]


def fit_policies(train):
    if not train.labels or len(train.labels) % 4:
        raise ValueError("training series must form four equal nonempty blocks")
    growing, batch = [[]], [[]]
    for stage in range(1, 5):
        prefix = train.subset(slice(0, stage * len(train.labels) // 4))
        growing.append(update(prefix, growing[-1]))
        batch.append(update(train, batch[-1]))
    return dict(residual=growing, batch=batch, single=update(train, [], (.5, 1.)))


def labels_digest(labels):
    return hashlib.sha256(("\n".join(labels) + "\n").encode()).hexdigest()


def fit(fourth_path):
    raw = artifact_bytes(fourth_path)
    fourth = json.loads(raw)
    train, provenance = load_panel(TRAIN_OFFSET, TRAIN_SIZE)
    if (fourth["mode"] != "discovery" or fourth["provenance"]["files"] != provenance["files"]
            or set(train.labels).intersection(fourth["train_labels"] + fourth["test_labels"])):
        raise ValueError("inconsistent fourth-study archive or training panel")
    return dict(provenance=provenance, train_ids_sha256=labels_digest(train.labels),
                training_prefix_sizes=[len(train.labels) * i // 4 for i in range(5)],
                fourth_source_sha256=hashlib.sha256(raw).hexdigest(),
                fourth=fourth["policies"], fourth_single=fourth["one_stage_control_policy"],
                **fit_policies(train))


def summarize(panel, policies, predictor):
    matrix = np.stack([panel.losses(predictor(panel, p)) for p in policies], axis=1)
    # Bind every unrounded per-series result to its label, in panel order. Float64 is little-endian.
    digest = hashlib.sha256()
    for label, row in zip(panel.labels, matrix):
        digest.update(label.encode() + b"\0" + row.astype("<f8", copy=False).tobytes())
    deltas = np.diff(matrix, axis=1)
    return dict(scores=matrix.mean(axis=0).tolist(), series_stage_sha256=digest.hexdigest(),
                by_frequency={name: matrix[panel.horizons == h].mean(axis=0).tolist()
                              for name, (h, _) in SLOW_FREQUENCIES.items()},
                adjacent_counts=dict(improved=(deltas < 0).sum(axis=0).tolist(),
                                     tied=(deltas == 0).sum(axis=0).tolist(),
                                     regressed=(deltas > 0).sum(axis=0).tolist()))


def score(frozen_path, names):
    artifact = artifact_bytes(frozen_path)
    frozen = json.loads(artifact)
    reports = {}
    seen = set()
    for name in names:
        panel, provenance = load_panel(*PANELS[name])
        if frozen["provenance"]["files"] != provenance["files"] or seen.intersection(panel.labels):
            raise ValueError("inconsistent M4 sources or overlapping evaluation panels")
        seen.update(panel.labels)
        reports[name] = dict(test_ids_sha256=labels_digest(panel.labels), provenance=provenance,
                             size=len(panel.labels),
                             residual=summarize(panel, frozen["residual"], predict),
                             fourth=summarize(panel, frozen["fourth"], blend_predictions),
                             batch=summarize(panel, frozen["batch"], predict),
                             single=summarize(panel, [frozen["single"]], predict),
                             fourth_single=summarize(panel, [frozen["fourth_single"]], blend_predictions),
                             fixed={a: float(panel.losses(panel.experts[:, i]).mean())
                                    for i, a in enumerate(ACTIONS)})
    return dict(frozen_sha256=hashlib.sha256(artifact).hexdigest(), panels=reports)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    train = sub.add_parser("fit", help="fit policies on the training set and freeze them")
    train.add_argument("--fourth", type=Path, default=DEFAULT_FOURTH)
    train.add_argument("--out", type=Path, required=True)
    replay = sub.add_parser("score", help="evaluate frozen policies without fitting")
    replay.add_argument("--frozen", type=Path, required=True)
    replay.add_argument("--panel", choices=("first", "second", "both"), default="both")
    replay.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f"output exists: {args.out}")
    if args.command == "fit":
        result = fit(args.fourth)
    else:
        result = score(args.frozen, list(PANELS) if args.panel == "both" else [args.panel])
    with args.out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, separators=(",", ":"), allow_nan=False)
        stream.write("\n")
