"""Odd prediction problems thrown at a learner: very short, constant, negative, irregular or repeated
positions, queries inside the observed range, one or two training problems, few observed entities, many
attributes. Checks that nothing raises, that capability and report are plain JSON and that every answer is a
finite float array of the right length, with and without the capability.

    python proposal/tools/fuzz_predict.py [proposal/learner.py] [--rounds 300]
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for p in (HERE, ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np

import lab  # noqa: E402
from rsi6.kernel.problem import Meter, PredictProblem, view  # noqa: E402


def make(rng, ordered, style, attrs, meter, training):
    m = int(rng.choice((1, 2, 3, 5, 9, 14, 40, 120)))
    h = int(rng.choice((1, 2, 6, 13, 18)))
    if ordered:
        t = np.arange(m + h, dtype=float)
        if style == 1:
            t = np.cumsum(rng.integers(1, 4, size=m + h)).astype(float)       # irregular gaps
        elif style == 2:
            t = np.floor(t / 2.0)                                              # repeated positions
        y = rng.uniform(-50, 500) + rng.uniform(-3, 3) * t + rng.uniform(0, 20) * rng.standard_normal(m + h)
        if style == 3:
            y = np.full(m + h, 7.0)                                            # constant
        x = np.column_stack([t] + [rng.standard_normal(m + h) for _ in range(attrs)])
        ctx, qry = np.arange(m), np.arange(m, m + h)
        if style == 4 and m > 3:                                               # queries inside the observed range
            pick = rng.permutation(m + h)
            ctx, qry = np.sort(pick[:m]), np.sort(pick[m:])
    else:
        x = rng.standard_normal((m + h, max(attrs, 1)))
        y = x @ rng.standard_normal(x.shape[1]) + (0.0 if style == 3 else rng.standard_normal(m + h))
        ctx, qry = np.arange(m), np.arange(m, m + h)
    return PredictProblem(x[ctx], y[ctx], x[qry], ordered, target=y[qry] if training else None, meter=meter)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("file", nargs="?", default=os.path.join(ROOT, "proposal", "learner.py"))
    parser.add_argument("--rounds", type=int, default=300)
    args = parser.parse_args(argv)
    cls, version = lab.load(args.file, "fuzz_learner"), lab.fields()
    learned = 0
    for round_ in range(args.rounds):
        rng = np.random.default_rng([99, round_])
        ordered, style, attrs = bool(rng.integers(2)), int(rng.integers(5)), int(rng.choice((0, 0, 1, 3)))
        n = int(rng.choice((1, 2, 3, 7, 16)))
        meter = Meter(0.0)
        problems = [make(rng, ordered, style, attrs, meter, True) for _ in range(n)]
        meter.limit = 40.0 * sum(P.construction_units() for P in problems) * float(rng.choice((1.0, 1.0, 0.01)))
        learner = cls(dict(version))
        capability, memory, report = learner.acquire([view(P) for P in problems], np.random.default_rng([round_, 0]), None)
        json.dumps(capability), json.dumps(memory), json.dumps(report)
        again = cls(dict(version)).acquire([view(P) for P in problems], np.random.default_rng([round_, 0]), None)[0] \
            if meter.limit > 1e9 else capability
        assert json.dumps(again) == json.dumps(capability)
        learned += bool(capability and capability.get("learned"))
        for _ in range(3):
            P = make(rng, ordered, style, attrs, Meter(float("inf")), False)
            for cap in (None, capability):
                answer = learner.apply(cap, view(P), np.random.default_rng(0))
                assert isinstance(answer, np.ndarray) and answer.dtype.kind == "f" and answer.shape == (P.n_queries,), (round_, answer)
                assert bool(np.all(np.isfinite(answer))), (round_, ordered, style, attrs)
    print(f"{args.rounds} rounds without an error; a predictor was kept in {learned} of them")
    return 0


if __name__ == "__main__":
    sys.exit(main())
