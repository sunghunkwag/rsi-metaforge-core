"""Transfer to nonnegative resource prices on the released OR-Library instances.

This probe uses explicit published capacities and the original item order.
It is separate from the kernel's restricted assignment interface. Only
metrics() consults the published best feasible values or scores an answer.
"""
import hashlib
import json
from pathlib import Path

import numpy as np

from rsi6 import fetch
from rsi6.environments.knapsack import FILES, Knapsack
from rsi6.kernel import roles
from rsi6.kernel.ledger import Ledger, digest


PACKAGE = Path(__file__).resolve().parents[1]
SALT = "cold-allocation-v1|"
TAU = 0.1


class Problem:
    """One differentiable relaxation with an independent discrete readout."""

    def __init__(self, key, env):
        self.key = key
        inst = env.instances[key]
        profit, use, limit = (np.asarray(inst[k], dtype=float) for k in ("profit", "use", "limit"))
        if (profit.ndim != 1 or limit.ndim != 1 or not profit.size or not limit.size
                or use.shape != (limit.size, profit.size)
                or any(not np.isfinite(a).all() or (a < 0).any() for a in (profit, use, limit))
                or not profit.any() or not use.any(axis=1).all()):
            raise ValueError("invalid allocation inputs")
        self._profit, self._use, self._limit = profit, use, limit
        self._unit = float(profit.mean())
        row_units = use.mean(axis=1)
        self._p = profit / self._unit
        self._r = use / row_units[:, None]
        self._b = limit / row_units
        self.start = np.zeros_like(limit)
        # The diagonal sigmoid derivative is at most 1/4 for every item.
        self.scale = float(np.linalg.norm(self._r, ord=2) ** 2 / (4 * TAU))
        self._reference, self._score = env.reference, env.score

    def _vector(self, x):
        x = np.asarray(x, dtype=float)
        if x.shape != self.start.shape or not np.isfinite(x).all():
            raise ValueError("invalid dual vector")
        return x

    def project(self, x):
        return np.maximum(self._vector(x), 0.0)

    def smooth(self, x):
        """Soft upper bound in mean-profit units, for derivative checks."""
        x = self._vector(x)
        reduced = self._p - self._r.T @ x
        return float(self._b @ x + TAU * np.logaddexp(0.0, reduced / TAU).sum())

    def gradient(self, x):
        x = self._vector(x)
        reduced = self._p - self._r.T @ x
        inclusion = np.exp(-np.logaddexp(0.0, -reduced / TAU))
        return self._b - self._r @ inclusion

    def metrics(self, x):
        """Exact unsmoothed dual upper bound and a separately checked feasible packing."""
        x = self._vector(x)
        if (x < 0).any():
            raise ValueError("an upper bound requires nonnegative prices")
        reduced = self._p - self._r.T @ x
        upper = float(self._unit * (self._b @ x + np.maximum(0.0, reduced).sum()))
        selected = []
        remaining = self._limit.copy()
        for j in np.argsort(-reduced, kind="stable"):
            if (self._use[:, j] <= remaining).all():
                selected.append(int(j))
                remaining -= self._use[:, j]
        answer = np.zeros(self._profit.size, dtype=int)
        answer[selected] = 1
        profit = float(self._profit @ answer)
        reference = self._reference(self.key)
        official = self._score(self.key, answer)
        if (not np.isfinite(upper) or not 0 < reference
                or upper + 1e-10 * max(reference, profit) < max(reference, profit)
                or (self._use @ answer > self._limit).any()
                or not np.isclose(official, min(1.0, profit / reference), rtol=1e-12, atol=0)):
            raise ValueError("inconsistent upper bound or feasible selection")
        return dict(bound=float(min(1.0, reference / upper)), feasible=float(official),
                    upper=upper, profit=profit, selected=selected)


def load():
    """Alternate hash ranks within every ten-instance block of every source file."""
    ledger = Ledger(PACKAGE / "ledger/main.jsonl")
    if roles.check("knapsack", ledger) != "source":
        raise PermissionError("knapsack must be released to source")
    env = Knapsack()
    manifest = json.loads(Path(fetch.manifest_path("knapsack")).read_bytes())
    ids = {"A": [], "B": []}
    for group in FILES.values():
        keys = [f"{group}-{i:02d}" for i in range(30)]
        for start in range(0, 30, 10):
            block = sorted(keys[start:start + 10],
                           key=lambda key: hashlib.sha256((SALT + key).encode()).digest())
            for i, panel in enumerate(ids):
                ids[panel].extend(block[i::2])
    if sorted(ids["A"] + ids["B"]) != sorted(env.instance_ids()):
        raise ValueError("unexpected knapsack instance set")
    panels = {name: [Problem(key, env) for key in keys] for name, keys in ids.items()}
    return panels, dict(ids=ids, ids_sha256=digest(ids), manifests={"knapsack": digest(manifest)},
                        salt=SALT, tau=TAU)
