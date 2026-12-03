"""The proposal's own paths without their fall-backs: any exception they would hide shows here.

    python proposal/tools/strict.py [proposal/learner.py]

``learner.py`` catches what it did not foresee and falls back to the incumbent's paths, so a mistake in its
own code can pass ``harness/smoke.py`` and ``tools/edge.py`` unseen (the answers stay well formed). This run
calls the inner methods directly, on every kind of ``lab.py`` and on the kinds ``edge.py`` adds (a domain,
known answers with and without totals), with full and with short budgets, and prints what was acquired.
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

import numpy as np

import edge                                                         # adds its kinds to lab.KINDS
import lab
from rsi6.kernel.problem import Meter, view


def main(argv=None):
    path = (argv or sys.argv[1:] or [os.path.join(ROOT, "proposal", "learner.py")])[0]
    New = lab.load(path, "strict_new")

    class Strict(New):
        def _acquire_assign(self, problems, rng, memory):
            return self._acquire_grid(problems, rng, memory)

        def _acquire_predict(self, problems, rng):
            return self._acquire_family(problems, rng)

        def _apply_assign(self, capability, P, rng):
            if not capability or not capability.get("portfolio"):
                return super()._apply_assign(capability, P, rng)
            return self._apply_portfolio(capability, P, rng)

    with open(os.path.join(ROOT, "incumbent", "version.json")) as handle:
        version = json.load(handle)
    bad = 0
    for kind in lab.KINDS:
        for n_train, share in ((16, 1.0), (2, 1.0), (16, 0.2)):
            label = f"{kind:10s} train {n_train:2d} budget x{share}"
            try:
                learner = Strict(dict(version))
                meter = Meter(0.0)
                problems = [lab.instance(kind, 7, i, meter, True) for i in range(n_train)]
                meter.limit = share * lab.BUDGET["train"] * sum(P.construction_units() for P in problems)
                cap, _, rep = learner.acquire([view(P) for P in problems], np.random.default_rng(7), None)
                for i, cut in enumerate((1.0, 0.5, 0.1, 0.01)):
                    P = lab.instance(kind, 7, 500 + i, Meter(0.0), False)
                    P.meter.limit = cut * lab.test_limit(P)
                    if not lab.valid(P, learner.apply(cap, view(P), np.random.default_rng(i))):
                        raise ValueError("a malformed answer")
                shown = {k: cap.get(k) for k in ("rebuild", "spread", "shortlist") if cap and k in cap}
                size = len(cap["portfolio"]) if cap and cap.get("portfolio") else 0
                print(f"{label}: learned {rep.get('learned')}, portfolio {size}, {shown}")
            except Exception as error:                               # noqa: BLE001
                bad += 1
                print(f"{label}: RAISED {type(error).__name__}: {error}")
    print("ok" if not bad else f"{bad} raised")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
