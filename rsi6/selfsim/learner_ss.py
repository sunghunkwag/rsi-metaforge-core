"""The learner that simulates itself before it learns (idea 3, study of 2026-12-07).

It is the first design with the incumbent's fields (``d1``) and one step in front of acquiring. On
an assignment category it

1. reads the sizes of its training problems (nothing is constructed or evaluated, no unit is spent);
2. *simulates itself*: for every version one field away from its own, and for every pair of the
   eight best of those, ``simulate`` replays how that version would spend the training budget on
   these problems (how many rounds of learning, how many candidate policies);
3. asks its self-model what each of those versions would add to what is acquired and what it would
   cost in computing time, leaves out every version predicted to take more than ``CPU_LIMIT`` times
   its own CPU-seconds (the gate's rule is 1.15), and takes the version with the largest predicted
   gain if that is at least ``MARGIN``, else stays as it is;
4. acquires with the chosen version, and answers with it.

Without a capability it answers exactly as ``d1`` does. On a category in the prediction form it is
``d1`` unchanged. The self-model is the file ``MODEL`` of ``rsi6/selfsim``, checked against
``EXPECTED`` when the learner is built, so that a version record (which hashes the module's file)
names one model.
"""
from __future__ import annotations

import hashlib
import json
import os

import numpy as np

from rsi6.learner import learner as base
from rsi6.learner import version as versions
from rsi6.meta import space
from rsi6.selfsim import model as smodel
from rsi6.selfsim import simulate

HERE = os.path.dirname(os.path.abspath(__file__))
MARGIN = 0.005             # a change is made only if the model predicts at least this much
CPU_LIMIT = 1.10           # and only if it predicts at most this ratio of CPU-seconds
TOP = 8                    # pairs are formed from this many of the best single changes
DRAWS = 32                 # replays per simulated version (the fit used 200; the mean is what is read)
LEFT_ALONE = ("predict.", "transfer.")


def load(name: str, expected: str) -> smodel.SelfModel:
    path = os.path.join(HERE, name)
    with open(path, "rb") as handle:
        raw = handle.read()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != expected:
        raise ValueError(f"{path}: the self-model's file has the hash {sha}, not {expected}")
    return smodel.SelfModel.from_json(json.loads(raw))


def predict(model: smodel.SelfModel, base: dict, change: dict, shapes, sims: dict, local=None) -> tuple:
    """``(gain, cpu ratio)`` the self-model predicts for ``change`` of ``base`` on problems of these shapes;
    ``local`` (an effect model of residuals) is added to the gain where given."""
    v = versions.validate(dict(base, **change))
    row = smodel.features(base, v, shapes, sims, DRAWS)
    gain = model.effect.predict_one(row) + (local.predict_one(row) if local is not None else 0.0)
    cpu = float(np.exp(model.cpu.predict_one(smodel.cpu_features(base, v, shapes, sims, DRAWS))))
    return gain, cpu


def ranked(model: smodel.SelfModel, base: dict, shapes, sims: dict, local=None, pairs: bool = True) -> list:
    """``(gain, cpu ratio, change)`` of every single change of ``base`` and of every pair of the ``TOP`` best
    singles that the model predicts within ``CPU_LIMIT``, best first."""
    out = []
    for c in singles(base):
        g, r = predict(model, base, c, shapes, sims, local)
        if r <= CPU_LIMIT:
            out.append((g, r, c))
    out.sort(key=lambda x: (-x[0], json.dumps(x[2], sort_keys=True)))
    if pairs:
        best = [c for _, _, c in out[:TOP]]
        for i in range(len(best)):
            for j in range(i + 1, len(best)):
                if set(best[i]) & set(best[j]):
                    continue
                pair = dict(best[i], **best[j])
                g, r = predict(model, base, pair, shapes, sims, local)
                if r <= CPU_LIMIT:
                    out.append((g, r, pair))
        out.sort(key=lambda x: (-x[0], json.dumps(x[2], sort_keys=True)))
    return out


def singles(v: dict) -> list:
    """Every version one field away from ``v`` on the grid of the first design, assignment fields only."""
    out = []
    for name, grid in zip(space.FIELDS, space.GRIDS):
        if name.startswith(LEFT_ALONE):
            continue
        for value in grid:
            same = value == v[name] if not isinstance(value, float) else abs(float(value) - float(v[name])) < 1e-9
            if not same:
                out.append({name: value})
    return out


class SelfSimulating(base.Learner):
    MODEL = "s0.json"
    EXPECTED = "bf214b960e6917fb361fd614f87f2aea31aa711106e744f148c1ec49f6ecbedf"

    def __init__(self, version: dict):
        super().__init__(version)
        self.model = load(self.MODEL, self.EXPECTED)

    def choose(self, shapes) -> tuple:
        """``(change, predicted gain, predicted CPU ratio, considered)``: the fields to change (empty: none)
        and what the self-model predicts for them, and how many versions it kept within the CPU limit."""
        out = ranked(self.model, self.v, shapes, {})
        if not out or out[0][0] < MARGIN:
            return {}, 0.0, 1.0, len(out)
        gain, cpu, change = out[0]
        return dict(change), float(gain), float(cpu), len(out)

    def acquire(self, problems, rng, memory=None):
        if problems[0].kind != "assign":
            return super().acquire(problems, rng, memory)
        change, predicted, cpu, considered = self.choose([simulate.shape_of(P) for P in problems])
        inner = base.Learner(dict(self.v, **change)) if change else base.Learner(self.v)
        capability, memory, report = inner.acquire(problems, rng, memory)
        report = dict(report, selfsim={"change": change, "predicted": predicted, "predicted_cpu": cpu,
                                       "considered": considered})
        if capability is not None:
            capability = dict(capability, version_change=change)
        return capability, memory, report

    def apply(self, capability, problem, rng):
        change = (capability or {}).get("version_change") or {}
        if change:
            return base.Learner(dict(self.v, **change)).apply(capability, problem, rng)
        return super().apply(capability, problem, rng)
