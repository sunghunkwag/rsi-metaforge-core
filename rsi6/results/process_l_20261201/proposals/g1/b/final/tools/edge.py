"""Edge cases the smoke run does not reach: tiny budgets, one or two training instances, short series.

    python proposal/tools/edge.py [proposal/learner.py]

Every case must end without an exception, with plain-JSON outputs and well-formed answers.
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

import lab
from rsi6.kernel.problem import Meter, PredictProblem, view


class Fenced(lab.Loads):
    """``Loads`` in which every task may go to some of the agents only (a domain)."""

    def __init__(self, rng, meter, training):
        super().__init__(rng, meter, training)
        may = rng.random((self.n_vars, self.n_opts)) < 0.6
        may[np.arange(self.n_vars), rng.integers(self.n_opts, size=self.n_vars)] = True
        self.domain = may


class Known(lab.Loads):
    """``Loads`` with an answer already known for every instance (and its totals)."""

    def __init__(self, rng, meter, training):
        super().__init__(rng, meter, training)
        self.start_answer = rng.integers(self.n_opts, size=self.n_vars).astype(np.int64)
        self.start_totals = np.asarray(self.partial_totals(self.start_answer), dtype=float)


class KnownGood(lab.Jobs):
    """``Jobs`` with a known answer that is hard to beat by building (jobs taken in turn), without its totals."""

    def __init__(self, rng, meter, training):
        super().__init__(rng, meter, training)
        self.start_answer = np.tile(np.arange(self.n_opts), self.steps).astype(np.int64)


lab.KINDS.update({"fenced": Fenced, "known": Known, "knowngood": KnownGood})


def main(argv=None):
    path = (argv or sys.argv[1:] or [os.path.join(ROOT, "proposal", "learner.py")])[0]
    cls = lab.load(path, "edge_new")
    with open(os.path.join(ROOT, "incumbent", "version.json")) as handle:
        version = json.load(handle)
    bad = 0
    for kind in lab.KINDS:
        for n_train, share in ((16, 1.0), (2, 1.0), (1, 1.0), (16, 0.02), (16, 0.2), (3, 0.0)):
            label = f"{kind:10s} train {n_train:2d} budget x{share:<4}"
            try:
                learner = cls(dict(version))
                meter = Meter(0.0)
                problems = [lab.instance(kind, 7, i, meter, True) for i in range(n_train)]
                meter.limit = share * lab.BUDGET["train"] * sum(P.construction_units() for P in problems)
                capability, memory, report = learner.acquire([view(P) for P in problems], np.random.default_rng(7), None)
                json.dumps(capability), json.dumps(memory), json.dumps(report)
                worst = 0
                for cap in (None, capability):
                    for i, cut in enumerate((1.0, 0.5, 0.1, 0.01, 0.0)):
                        P = lab.instance(kind, 7, 500 + i, Meter(0.0), False)
                        P.meter.limit = cut * lab.test_limit(P)
                        answer = learner.apply(cap, view(P), np.random.default_rng(i))
                        worst += not lab.valid(P, answer)
                        if P.kind == "assign" and P.meter.used > P.meter.limit + P.n_vars * P.n_opts:
                            worst += 1
                bad += worst
                print(f"{label} ok, learned {report.get('learned')}, malformed {worst}" if not worst else f"{label} MALFORMED {worst}")
            except Exception as error:                               # noqa: BLE001
                bad += 1
                print(f"{label} RAISED {type(error).__name__}: {error}")
    # short and odd prediction instances
    rng = np.random.default_rng(0)
    for ordered in (True, False):
        for m, h in ((2, 1), (3, 2), (5, 3), (9, 4), (40, 1)):
            try:
                learner = cls(dict(version))
                meter = Meter(1e9)
                def make(training):
                    x = np.arange(m + h, dtype=float)[:, None] if ordered else rng.normal(size=(m + h, 2))
                    y = rng.normal(size=m + h) + 10.0
                    return PredictProblem(x[:m], y[:m], x[m:], ordered, target=y[m:] if training else None, meter=meter)
                capability, _, report = learner.acquire([view(make(True)) for _ in range(6)], np.random.default_rng(1), None)
                json.dumps(capability), json.dumps(report)
                for cap in (None, capability):
                    P = make(False)
                    bad += not lab.valid(P, learner.apply(cap, view(P), np.random.default_rng(2)))
                print(f"predict ordered={ordered} m={m} h={h} ok, learned {report.get('learned')}")
            except Exception as error:                               # noqa: BLE001
                bad += 1
                print(f"predict ordered={ordered} m={m} h={h} RAISED {type(error).__name__}: {error}")
    print("ok" if not bad else f"{bad} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
