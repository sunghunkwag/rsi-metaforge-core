"""Build deterministic M4 decision traces from history-only features and forecasts."""
import argparse
import hashlib
import json
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from rsi6 import fetch
from rsi6.environments.forecasting import MAX_HISTORY, _rows, smape


FREQUENCIES = {"Hourly": (48, 24), "Weekly": (13, 52)}
SLOW_FREQUENCIES = {"Yearly": (6, 1), "Quarterly": (8, 4)}
ACTIONS = ["last", "recent_mean", "seasonal", "damped_drift", "seasonal_drift_mean"]
FEATURES = ["recent_relative_trend", "relative_variation", "lag_1_correlation", "seasonal_correlation"]


def pinned_file(entry):
    target = Path(fetch.path("forecasting", entry["path"]))
    expected = entry["sha256"]
    if not expected:
        raise ValueError(f"missing manifest digest for {target.name}")
    if target.is_file():
        with target.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                raise ValueError(f"local digest mismatch for {target.name}")
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, suffix=".part", delete=False) as stream:
        partial = Path(stream.name)
    try:
        subprocess.run(["curl", "--fail", "-sSL", "--retry", "2", "--max-time", "300",
                        "-o", str(partial), entry["url"]], check=True)
        with partial.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                raise ValueError(f"downloaded digest mismatch for {target.name}")
        os.replace(partial, target)
    finally:
        partial.unlink(missing_ok=True)
    return target


def lag_correlation(history, lag):
    if len(history) < lag + 2:
        return 0.0
    a, b = history[:-lag], history[lag:]
    a, b = a - a.mean(), b - b.mean()
    norm = np.linalg.norm(a) * np.linalg.norm(b)
    return float(np.dot(a, b) / norm) if norm > 0 else 0.0


def forecast(history, horizon, period):
    """Damp the endpoint drift linearly across the horizon; cycle available lags on short histories."""
    history = np.asarray(history[-MAX_HISTORY:], dtype=float)
    if not len(history) or not np.all(np.isfinite(history)):
        raise ValueError("empty or non-finite forecasting history")
    recent = history[-horizon:]
    scale = max(float(np.abs(history).mean()), 1e-12)
    delta = recent[-1] - recent[0]
    slope = delta / max(len(recent) - 1, 1)
    features = [float(delta / scale), float(history.std() / scale),
                lag_correlation(history, 1), lag_correlation(history, period)]
    seasonal = np.resize(history[-period:], horizon)
    drift = recent[-1] + slope * np.cumsum(1.0 - np.arange(horizon) / horizon)
    forecasts = [np.full(horizon, recent[-1]), np.full(horizon, recent.mean()), seasonal,
                 drift, (seasonal + drift) / 2]
    return features, forecasts


def build(offset=0, *, slow_frequencies=False):
    if offset < 0:
        raise ValueError("series offset must be nonnegative")
    manifest = json.loads(Path(fetch.manifest_path("forecasting")).read_text())
    files = {e["path"]: e for e in manifest["files"]}
    cohorts, digests = [], {}
    frequencies = SLOW_FREQUENCIES if slow_frequencies else FREQUENCIES
    for frequency, (horizon, period) in frequencies.items():
        file_names = [f"{frequency}-{part}.csv" for part in ("train", "test")]
        for name in file_names:
            digests[name] = files[name]["sha256"]
        histories, futures = [_rows(pinned_file(files[name])) for name in file_names]
        labels = sorted(histories, key=lambda label: hashlib.sha256(
            ("cross-rsi-v1|" + label).encode()).digest())[offset:offset + 160]
        if len(labels) != 160:
            raise ValueError(f"insufficient {frequency} series")
        rows = []
        for label in labels:
            features, forecasts = forecast(histories[label], horizon, period)
            actual = np.asarray(futures[label], dtype=float)
            if actual.shape != (horizon,) or not np.all(np.isfinite(actual)):
                raise ValueError(f"invalid reference horizon at {label}")
            rows.append(dict(label=label, x=features, loss=[smape(p, actual) for p in forecasts]))
        cohorts.append(rows)
    ordered = [row for pair in zip(*cohorts) for row in pair]
    result = dict(train=ordered[:192], test=ordered[192:], provenance=dict(
        source="M4 competition", files=digests, max_history=MAX_HISTORY,
        frequencies={name: list(spec) for name, spec in frequencies.items()},
        actions=ACTIONS, features=FEATURES, metric="sMAPE", selection_salt="cross-rsi-v1|",
        split="160 hash-ordered series per frequency; first 96 train and subsequent 64 test, interleaved"))
    if offset:
        result["provenance"]["offset"] = offset
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--slow-frequencies", action="store_true", help="use the yearly/quarterly panel")
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f"output exists: {args.out}")
    data = build(args.offset, slow_frequencies=args.slow_frequencies)
    with args.out.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(data, out, allow_nan=False, separators=(",", ":"))
        out.write("\n")
