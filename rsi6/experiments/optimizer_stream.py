"""Disjoint optimization tasks from published quarterly histories, with no future labels."""
import json
from pathlib import Path

import numpy as np

from rsi6 import fetch
from rsi6.environments.forecasting import PER_FREQUENCY, _rows
from rsi6.experiments import transfer_panels as earlier
from rsi6.kernel import roles
from rsi6.kernel.ledger import Ledger, digest
from rsi6.learner import recursive_optimizer as opt


ROOT = earlier.PACKAGE
STEPS = 12
LAGS = 12
BLOCK = 64
SALT = "optimizer-history-v1|"


def training_ids(history, generations):
    seen = set(earlier.ranked(history, earlier.OLD_SALT)[:earlier.OLD_COUNT])
    seen.update(earlier.ranked(history, "m4|")[:PER_FREQUENCY])
    primary = json.loads((ROOT / "results/skill_transfer/policies.json").read_bytes())
    for panel in primary["source"]["ids"].values():
        for side in ("train", "test"):
            seen.update(panel["forecasting"][side])
    for path in ("skill_transfer/confirmation", "update_rule/scores", "update_rule_fix3/confirmation"):
        record = json.loads((ROOT / f"results/{path}.json").read_bytes())
        for panel in record["source"]["ids"].values():
            seen.update(panel["forecasting"])
    count = 2 * BLOCK * (1 + 2 * generations)
    keys, unique = [], set()
    for key in earlier.ranked(history.keys() - seen, SALT):
        row = tuple(history[key][-60:])
        if len(row) == 60 and row not in unique and np.std(row) > 0:
            unique.add(row)
            keys.append(key)
        if len(keys) == count:
            break
    if len(keys) != count:
        raise ValueError("insufficient disjoint quarterly histories")
    return {name: [part[j:j + BLOCK] for j in range(0, len(part), BLOCK)]
            for name, part in zip(("A", "B"), (keys[::2], keys[1::2]))}


def load(generations):
    if roles.check("forecasting", Ledger(ROOT / "ledger/main.jsonl")) != "source":
        raise PermissionError("forecasting must be released")
    fetch.fetch("forecasting", quiet=True)
    history = _rows(fetch.path("forecasting", "Quarterly-train.csv"))
    ids = training_ids(history, generations)
    manifest = json.loads(Path(fetch.manifest_path("forecasting")).read_bytes())
    return history, dict(ids=ids, ids_sha256=digest(ids), manifest=digest(manifest), salt=SALT)


class Curve:
    """Mean relative empirical optimization gap over all inner steps.

    Exact ridge solutions only normalize the source loss. Neither the query tasks
    nor the optimizer itself ever receive a reference solution.
    """
    def __init__(self, histories):
        rows = np.asarray(histories, dtype=float)
        if (rows.ndim != 2 or rows.shape[1] != 60 or not len(rows)
                or not np.isfinite(rows).all() or np.any(rows.std(axis=1) == 0)):
            raise ValueError("invalid source histories")
        scaled = (rows - rows.mean(axis=1, keepdims=True)) / rows.std(axis=1, keepdims=True)
        data = np.lib.stride_tricks.sliding_window_view(scaled, LAGS + 1, axis=1)
        x, y = data[:, :, :-1], data[:, :, -1]
        n = x.shape[1]
        h = (x.transpose(0, 2, 1) @ x) / n + .001 * np.eye(LAGS)
        b = np.einsum("bnk,bn->bk", x, y) / n
        norm = np.linalg.eigvalsh(h)[:, -1:]
        self.h = h / norm[:, :, None]
        self.b = b / norm
        best = np.linalg.solve(self.h, self.b[..., None])[..., 0]
        self.gap = np.maximum(np.sum(self.b * best, axis=1), 1e-15)

    def product(self, x):
        return np.einsum("bij,bj->bi", self.h, x)

    def gradient(self, x):
        return self.product(x) - self.b

    def run(self, theta, start=None):
        x = np.zeros_like(self.b)
        if start is not None:
            x[:] = start
        v = np.zeros_like(x)
        total = 0.
        for _ in range(STEPS):
            x, v = opt.step(theta, x, v, self.gradient, 1., batch=True)
            excess = np.sum(x * (self.product(x) - 2 * self.b), axis=1)
            total += float(np.mean(1 + excess / self.gap))
        return total / STEPS, x

    def __call__(self, theta):
        return self.run(theta)[0]
