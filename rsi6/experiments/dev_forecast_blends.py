"""Fit and replay additive, region-specific forecast mixtures on disjoint M4 series."""
import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

import numpy as np

from rsi6 import fetch
from rsi6.environments.forecasting import MAX_HISTORY, _rows
from rsi6.experiments.cross_domain_forecasts import (
    ACTIONS, FEATURES, SLOW_FREQUENCIES, forecast, pinned_file,
)


SALT = "cross-rsi-v1|"
OFFSET = 160
TRAIN_COUNT = 768  # Per frequency
TEST_COUNT = 256
ALPHAS = (0.25, 0.5)
CONTROL_ALPHAS = (*ALPHAS, 0.75, 1.0)


def artifact_bytes(path):
    """Canonical UTF-8/LF bytes, including on Git checkouts with CRLF conversion."""
    return path.read_text(encoding="utf-8").encode("utf-8")


@dataclass
class Panel:
    labels: list
    x: np.ndarray
    experts: np.ndarray
    actual: np.ndarray
    horizons: np.ndarray

    def subset(self, indices):
        return Panel(self.labels[indices], self.x[indices], self.experts[indices],
                     self.actual[indices], self.horizons[indices])

    def losses(self, predictions):
        # Both predictions and actuals have exact zeros after the true horizon.
        # Divide each series by its own horizon so the two frequencies have equal weight.
        step_losses = (200.0 * np.abs(predictions - self.actual)
                       / (np.abs(predictions) + np.abs(self.actual) + 1e-12))
        return step_losses.sum(axis=-1) / self.horizons


def load_panel(offset, count):
    entries = {e["path"]: e for e in json.loads(
        Path(fetch.manifest_path("forecasting")).read_text())["files"]}
    size = count * len(SLOW_FREQUENCIES)
    longest = max(horizon for horizon, _ in SLOW_FREQUENCIES.values())
    panel = Panel([""] * size, np.empty((size, len(FEATURES))), np.zeros((size, len(ACTIONS), longest)),
                  np.zeros((size, longest)), np.zeros(size, dtype=int))
    excluded = set()
    digests = {}
    for frequency_index, (frequency, (horizon, period)) in enumerate(SLOW_FREQUENCIES.items()):
        filenames = [f"{frequency}-{part}.csv" for part in ("train", "test")]
        histories, futures = [_rows(pinned_file(entries[name])) for name in filenames]
        digests.update({name: entries[name]["sha256"] for name in filenames})
        ordered = sorted(histories, key=lambda label: hashlib.sha256((SALT + label).encode()).digest())
        excluded.update(ordered[:offset])
        ids = ordered[offset:offset + count]
        if len(ids) != count:
            raise ValueError(f"insufficient series in {frequency}")
        for i, label in enumerate(ids):
            row = i * len(SLOW_FREQUENCIES) + frequency_index
            x, forecasts = forecast(histories[label], horizon, period)
            actual = np.asarray(futures[label], dtype=float)
            if actual.shape != (horizon,) or not np.isfinite(actual).all():
                raise ValueError(f"invalid true horizon at {label}")
            panel.labels[row] = label
            panel.x[row] = x
            panel.experts[row, :, :horizon] = forecasts
            panel.actual[row, :horizon] = actual
            panel.horizons[row] = horizon
    if len(set(panel.labels)) != size or excluded.intersection(panel.labels):
        raise ValueError("overlapping M4 series")
    provenance = dict(files=digests, source="M4 competition", selection_salt=SALT, offset=offset,
                      count_per_frequency=count, frequencies=SLOW_FREQUENCIES, max_history=MAX_HISTORY,
                      actions=ACTIONS, features=FEATURES, metric="sMAPE",
                      order="hash order within frequency, interleaved Yearly then Quarterly")
    return panel, provenance


def members(x, rule):
    f = rule["feature"]
    if f is None:
        return np.ones(len(x), dtype=bool)
    if rule["side"] == "<=":
        return x[:, f] <= rule["threshold"]
    return x[:, f] > rule["threshold"]


def regions(x):
    yield dict(feature=None, side=None, threshold=None)
    for feature in range(x.shape[1]):
        cuts = np.quantile(x[:, feature], (0.25, 0.5, 0.75), method="linear")
        for cut in np.unique(cuts):
            for side in ("<=", ">"):
                yield dict(feature=feature, side=side, threshold=float(cut))


def blend(incumbent, expert, alpha):
    # This form also retains exactly equal predictions for every permitted alpha.
    return incumbent + alpha * (expert - incumbent)


def predictions(panel, policy):
    incumbent = panel.experts[:, 0].copy()
    for rule in policy:
        selected = members(panel.x, rule)
        incumbent[selected] = blend(incumbent[selected], panel.experts[selected, rule["action"]],
                                    rule["alpha"])
    return incumbent


def update(panel, parent, alphas):
    incumbent = predictions(panel, parent)
    old_losses = panel.losses(incumbent)
    candidates = [(action, alpha) for action in range(len(ACTIONS)) for alpha in alphas]
    gains = np.stack([old_losses - panel.losses(blend(incumbent, panel.experts[:, action], alpha))
                      for action, alpha in candidates], axis=1)
    best_gain = 0.0
    winner = None
    for region in regions(panel.x):
        selected = members(panel.x, region)
        if selected.sum() < 16:
            continue
        scores = gains[selected].sum(axis=0)
        index = int(np.argmax(scores))
        if scores[index] > best_gain:
            best_gain = scores[index]
            action, alpha = candidates[index]
            winner = dict(**region, action=action, alpha=alpha)
    return list(parent) if winner is None else [*parent, winner]


def learn(train):
    if not train.labels or len(train.labels) % 4:
        raise ValueError("training series must form four nonempty equal blocks")
    block = len(train.labels) // 4
    policies = [[]]
    for stage in range(1, 5):
        prefix = train.subset(slice(0, block * stage))
        policies.append(update(prefix, policies[-1], ALPHAS))
    return policies


def evaluate(test, policies, control):
    losses = np.stack([test.losses(predictions(test, policy)) for policy in policies], axis=1)
    scores = losses.mean(axis=0)
    fixed = {name: float(test.losses(test.experts[:, action]).mean())
             for action, name in enumerate(ACTIONS)}
    single = float(test.losses(predictions(test, control)).mean())
    return dict(test_labels=test.labels, losses=losses.tolist(), scores=scores.tolist(),
                fixed_control_scores=fixed, one_stage_control_score=single,
                g4_beats_best_fixed=bool(scores[-1] < min(fixed.values())),
                g4_beats_one_stage_control=bool(scores[-1] < single))


def run(confirm_from=None):
    if confirm_from is None:
        panel, provenance = load_panel(OFFSET, TRAIN_COUNT + TEST_COUNT)
        train_end = TRAIN_COUNT * len(SLOW_FREQUENCIES)
        train, test = panel.subset(slice(0, train_end)), panel.subset(slice(train_end, None))
        policies = learn(train)
        control = update(train, [], CONTROL_ALPHAS)
        result = dict(mode="discovery", train_labels=train.labels,
                      training_prefix_sizes=[train_end * stage // 4 for stage in range(5)])
    else:
        artifact = artifact_bytes(confirm_from)
        frozen = json.loads(artifact)
        if frozen["mode"] != "discovery":
            raise ValueError("confirmation requires the trained discovery artifact")
        test, provenance = load_panel(OFFSET + TRAIN_COUNT + TEST_COUNT, TEST_COUNT)
        if frozen["provenance"]["files"] != provenance["files"]:
            raise ValueError("source M4 files changed")
        if set(test.labels).intersection(frozen["train_labels"] + frozen["test_labels"]):
            raise ValueError("confirmation overlaps the original panel")
        policies, control = frozen["policies"], frozen["one_stage_control_policy"]
        result = dict(mode="frozen_confirmation", discovery_sha256=hashlib.sha256(artifact).hexdigest())
    return dict(**result, provenance=provenance, policies=policies, one_stage_control_policy=control,
                **evaluate(test, policies, control))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--confirm-from", type=Path, help="replay frozen policies on the next 512 series")
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f"output exists: {args.out}")
    report = run(args.confirm_from)
    with args.out.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, allow_nan=False, separators=(",", ":"))
        stream.write("\n")
