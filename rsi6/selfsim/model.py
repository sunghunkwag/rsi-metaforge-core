"""What a change of the version does to what is acquired: the learner's model of itself.

A row is a change of the version (``base`` to ``version``) on one category, described only by
what the learner can know before it runs: the change itself, and what ``simulate`` says the
change does to its own rounds of learning on that category's training problems. Its target is the
mean change of the acquired score over paired runs (same seeds). The model is a ridge regression
with no intercept (no change predicts no change):

* *mechanism* features, the same for every field: the change of the log of the simulated rounds,
  the same where the base gets fewer than two rounds, the same with rounds counted up to eight
  only (so that the model can say that rounds beyond some number add nothing), the change of the
  share of replays with no round at all, and the change of the log of the number of candidate
  policies constructed;
* *setting* features, one per field and value set (``field=value``), with a heavier penalty: what
  is left of a setting's effect once its effect on the rounds is accounted for.

Nothing here names a category, and nothing reads a reference or a score of a fresh instance: the
model sees sizes of training problems and versions.
"""
from __future__ import annotations

import hashlib
import json
import math

import numpy as np

from rsi6.selfsim import simulate

MECHANISM = ("d_log_rounds", "d_log_rounds_few", "d_log_rounds_capped", "d_zero", "d_log_samples")
FEW = 2.0                  # "few rounds": the base gets fewer than this many on average
CAP = 8.0                  # rounds beyond this many are counted as this many in the capped feature


def _key(value) -> str:
    return json.dumps(value)


def setting_names(base: dict, version: dict) -> list:
    """``field=value`` for every field in which ``version`` differs from ``base``."""
    return [f"{name}={_key(version[name])}" for name in sorted(base) if name in version and version[name] != base[name]
            and name not in ("design", "source_sha256")]


def mechanism(sim_base: dict, sim_version: dict) -> dict:
    lr = math.log1p(sim_version["rounds"]) - math.log1p(sim_base["rounds"])
    capped = math.log1p(min(sim_version["rounds"], CAP)) - math.log1p(min(sim_base["rounds"], CAP))
    return {"d_log_rounds": lr, "d_log_rounds_few": lr if sim_base["rounds"] < FEW else 0.0,
            "d_log_rounds_capped": capped, "d_zero": sim_version["zero"] - sim_base["zero"],
            "d_log_samples": math.log1p(sim_version["samples"]) - math.log1p(sim_base["samples"])}


SIMULATED = ("shortlist", "model.pop", "model.variant", "model.batch", "assess.holdback")


def simulated(v: dict, shapes, sims: dict, draws: int = 200) -> dict:
    """``simulate`` of ``v``, cached in ``sims`` by the fields the simulation reads."""
    key = tuple(v[k] for k in SIMULATED)
    if key not in sims:
        sims[key] = simulate.simulate(v, shapes, draws=draws, seed=1)
    return sims[key]


def features(base: dict, version: dict, shapes, sims: dict | None = None, draws: int = 200) -> dict:
    """The features of the effect of one change on one category (training-problem ``shapes``)."""
    sims = {} if sims is None else sims
    out = mechanism(simulated(base, shapes, sims, draws), simulated(version, shapes, sims, draws))
    for name in setting_names(base, version):
        out[name] = 1.0
    return out


CPU_MECHANISM = ("d_log_steps",)


def cpu_features(base: dict, version: dict, shapes, sims: dict | None = None, draws: int = 200) -> dict:
    """The features of the change of computing time: the change of the log of the simulated construction
    steps, and the settings."""
    sims = {} if sims is None else sims
    a, b = simulated(base, shapes, sims, draws), simulated(version, shapes, sims, draws)
    out = {"d_log_steps": math.log1p(b["steps"]) - math.log1p(a["steps"])}
    for name in setting_names(base, version):
        out[name] = 1.0
    return out


class SelfModel:
    """The two parts: what a change adds to the acquired score (``effect``) and the log of the ratio of
    CPU-seconds it costs (``cpu``)."""

    def __init__(self, effect: "Model", cpu: "Model", meta=None):
        self.effect, self.cpu, self.meta = effect, cpu, dict(meta or {})

    def to_json(self) -> dict:
        return {"effect": self.effect.to_json(), "cpu": self.cpu.to_json(), "meta": self.meta}

    @classmethod
    def from_json(cls, data: dict) -> "SelfModel":
        return cls(Model.from_json(data["effect"]), Model.from_json(data["cpu"]), data.get("meta"))


class Model:
    """Ridge regression without intercept over named features; ``mechanism`` names the features that get
    the lighter penalty."""

    def __init__(self, names=(), coef=(), penalty_mechanism: float = 1.0, penalty_setting: float = 20.0, meta=None,
                 mechanism=MECHANISM):
        self.names = list(names)
        self.coef = np.asarray(coef, dtype=float)
        self.penalty_mechanism, self.penalty_setting = float(penalty_mechanism), float(penalty_setting)
        self.meta = dict(meta or {})
        self.mechanism = tuple(mechanism)

    def fit(self, rows, targets, weights=None):
        """``rows``: feature dicts; ``targets``: mean changes; ``weights``: number of paired runs of each."""
        names = list(self.mechanism) + sorted({k for r in rows for k in r if k not in self.mechanism})
        index = {n: i for i, n in enumerate(names)}
        X = np.zeros((len(rows), len(names)))
        for i, r in enumerate(rows):
            for k, v in r.items():
                X[i, index[k]] = v
        y = np.asarray(targets, dtype=float)
        w = np.ones(len(rows)) if weights is None else np.asarray(weights, dtype=float)
        penalty = np.array([self.penalty_mechanism if n in self.mechanism else self.penalty_setting for n in names])
        A = X.T @ (w[:, None] * X) + np.diag(penalty)
        b = X.T @ (w * y)
        self.names, self.coef = names, np.linalg.solve(A, b)
        return self

    def predict_one(self, row: dict) -> float:
        index = {n: i for i, n in enumerate(self.names)}
        return float(sum(self.coef[index[k]] * v for k, v in row.items() if k in index))

    def predict(self, rows) -> np.ndarray:
        return np.array([self.predict_one(r) for r in rows])

    def to_json(self) -> dict:
        return {"names": self.names, "coef": [float(c) for c in self.coef], "penalty_mechanism": self.penalty_mechanism,
                "penalty_setting": self.penalty_setting, "meta": self.meta, "mechanism": list(self.mechanism)}

    @classmethod
    def from_json(cls, data: dict) -> "Model":
        return cls(data["names"], data["coef"], data["penalty_mechanism"], data["penalty_setting"], data.get("meta"),
                   tuple(data.get("mechanism", MECHANISM)))


def sha256_of(data: dict) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
