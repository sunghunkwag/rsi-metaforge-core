"""Deterministic, group-separated development streams with fixed evaluation cases."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

import numpy as np

from rsi6 import fetch
from rsi6.environments.forecasting import Forecasting, MAX_HISTORY, _rows
from rsi6.environments.regression import N_OBSERVED, N_QUERIES, Regression
from rsi6.experiments.cross_domain_forecasts import SLOW_FREQUENCIES
from rsi6.experiments.dev_forecast_blends import SALT as OLD_SALT
from rsi6.experiments.dev_residual_curriculum import PANELS as OLD_PANELS
from rsi6.kernel import roles
from rsi6.kernel.environment import relabel, split
from rsi6.kernel.ledger import Ledger, digest


SALT = "metaforge-skill-v1|"
PACKAGE = Path(__file__).resolve().parents[1]
PANELS = ("A", "B")
DOMAINS = ("forecasting", "regression")
M4_COUNTS = {"train": 512, "test": 1024}  # Per frequency and panel.
# The earlier M4 studies form a contiguous hash-ordered prefix through the second panel.
OLD_COUNT = max(offset + count for offset, count in OLD_PANELS.values())


@dataclass(frozen=True)
class Task:
    key: str
    group: str
    x: np.ndarray
    y: np.ndarray
    q: np.ndarray
    target: np.ndarray
    ordered: bool


def ranked(keys, salt=SALT):
    return sorted(keys, key=lambda key: hashlib.sha256((salt + key).encode()).digest())


def interleave(strata):
    """Order by fractional position so consecutive batches cover unequal strata."""
    positions = [((i + 0.5) / len(rows), j, row)
                 for j, rows in enumerate(strata) for i, row in enumerate(rows)]
    return [row for _, _, row in sorted(positions)]


def forecast_panels():
    env = Forecasting()
    kernel_ids = set(env.instance_ids())
    # Replicate the group boundary of the 36-query latent stream on the kernel sample.
    train, _ = split(env, len(kernel_ids), 36)
    groups = {env.group(key) for key in train}
    strata = {name: {side: [] for side in M4_COUNTS} for name in PANELS}
    for freq, (horizon, _) in SLOW_FREQUENCIES.items():
        history, future = [_rows(fetch.path("forecasting", f"{freq}-{part}.csv"))
                           for part in ("train", "test")]
        excluded = kernel_ids | set(ranked(history, OLD_SALT)[:OLD_COUNT])
        eligible = ranked(history.keys() - excluded)
        for side, size in M4_COUNTS.items():
            candidates = [key for key in eligible if (env.group(key) in groups) == (side == "train")]
            if len(candidates) < 2 * size:
                raise ValueError(f"insufficient unused {freq} series for {side}")
            for index, name in enumerate(PANELS):
                rows = []
                for key in candidates[index:2 * size:2]:
                    y = np.asarray(history[key][-MAX_HISTORY:], dtype=float)
                    target = np.asarray(future[key], dtype=float)
                    if target.shape != (horizon,) or not len(y):
                        raise ValueError(f"invalid series length for {key}")
                    times = np.arange(len(y) + horizon, dtype=float)[:, None]
                    rows.append(Task(key, env.group(key), times[:len(y)], y, times[len(y):], target, True))
                strata[name][side].append(rows)
    return {name: {side: interleave(rows) for side, rows in sides.items()}
            for name, sides in strata.items()}, sorted(groups)


def query_indices(validation, test, old_queries):
    """Choose distinct covariates without consulting the new target column."""
    seen = set(map(tuple, validation[:2 * N_OBSERVED, :-1]))
    seen.update(map(tuple, old_queries))
    chosen = []
    for i in range(N_OBSERVED, len(test)):
        key = tuple(test[i, :-1])
        if key not in seen:
            seen.add(key)
            chosen.append(i)
            if len(chosen) == N_QUERIES:
                return chosen
    raise ValueError("insufficient nonoverlapping query rows")


def regression_task(env, key):
    tier, filename = env.laws[key]
    validation, test = [np.loadtxt(fetch.path("regression", f"{tier}/{part}/{filename}"))
                        for part in ("val", "test")]
    context = validation[N_OBSERVED:2 * N_OBSERVED]
    old_queries = env._load(key)[2]
    if len(context) != N_OBSERVED or set(map(tuple, context[:, :-1])).intersection(map(tuple, old_queries)):
        raise ValueError(f"invalid or previously queried context for {key}")
    indices = query_indices(validation, test, old_queries)
    query = test[indices]
    seed = int.from_bytes(hashlib.sha256((SALT + key).encode()).digest()[:8], "big")
    width = context.shape[1] - 1
    columns, _ = relabel(np.random.default_rng(seed), width)

    def inputs(rows):
        return np.pad(rows[:, columns], ((0, 0), (0, env.width - width)))

    return Task(key, tier, inputs(context), context[:, -1].copy(), inputs(query), query[:, -1].copy(), False), indices


def regression_panels():
    env = Regression()
    panels = {name: {} for name in PANELS}
    selected = {}
    for side, tiers in (("train", ("easy", "hard")), ("test", ("medium",))):
        strata = [ranked(k for k in env.instance_ids() if env.group(k) == tier) for tier in tiers]
        for index, name in enumerate(PANELS):
            rows = []
            for key in interleave([keys[index::2] for keys in strata]):
                task, selected[key] = regression_task(env, key)
                rows.append(task)
            panels[name][side] = rows
    return panels, dict(refused=env.refused, context=[N_OBSERVED, 2 * N_OBSERVED],
                        test_start=N_OBSERVED, query_count=N_QUERIES, index_sha256=digest(selected))


def load():
    ledger = Ledger(PACKAGE / "ledger/main.jsonl")
    if any(roles.check(domain, ledger) != "source" for domain in DOMAINS):
        raise PermissionError("both prediction domains must be released to source")
    manifests = {domain: digest(json.loads(Path(fetch.manifest_path(domain)).read_text(encoding="utf-8")))
                 for domain in DOMAINS}
    forecasts, training_groups = forecast_panels()
    laws, regression = regression_panels()
    panels = {name: {"forecasting": forecasts[name], "regression": laws[name]} for name in PANELS}
    ids = {name: {domain: {side: [row.key for row in rows] for side, rows in sides.items()}
                  for domain, sides in data.items()} for name, data in panels.items()}
    for domain in DOMAINS:
        keys = [key for name in PANELS for side in ("train", "test") for key in ids[name][domain][side]]
        train, test = [{task.group for name in PANELS for task in panels[name][domain][side]}
                       for side in ("train", "test")]
        if len(keys) != len(set(keys)) or train & test:
            raise ValueError(f"overlapping panels or train/test groups for {domain}")
    provenance = dict(ledger=ledger.head(), manifests=manifests, salt=SALT, ids=ids,
                      forecasting=dict(excluded_prefix=OLD_COUNT, excluded_salt=OLD_SALT,
                                       excluded_kernel_sample=True, train_groups=training_groups,
                                       count_per_frequency=M4_COUNTS), regression=regression)
    return panels, provenance
