"""A learner under budgets far smaller than registered ones, on every made-up assignment kind: the training
limit and the limit of a fresh instance are scaled down at random, so that the budget ends inside the search,
inside the held-back check, inside a construction and inside the improvement. Checks that nothing raises, that
capability and report are plain JSON and that every answer is well formed.

    python proposal/tools/fuzz_budget.py [proposal/learner.py] [--rounds 60]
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

import kinds as K  # noqa: E402
import lab  # noqa: E402
from rsi6.kernel.problem import Meter, view  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("file", nargs="?", default=os.path.join(ROOT, "proposal", "learner.py"))
    parser.add_argument("--rounds", type=int, default=60)
    parser.add_argument("options", nargs="*")
    args = parser.parse_args(argv)
    cls, version = lab.load(args.file, "fuzz_learner"), lab.fields()
    names = list(K.ASSIGN)
    for round_ in range(args.rounds):
        rng = np.random.default_rng([77, round_])
        kind = names[round_ % len(names)]
        n = int(rng.choice((1, 2, 5, 16)))
        meter = Meter(0.0)
        problems = [K.make(kind, round_, i, meter, True, 0.5) for i in range(n)]
        meter.limit = 40.0 * sum(P.construction_units() for P in problems) * float(rng.choice((1.0, 0.3, 0.05, 0.004)))
        learner = cls(dict(version))
        for option in args.options:
            name, value = option.split("=")
            learner.o[name] = json.loads(value)
        capability, memory, report = learner.acquire([view(P) for P in problems], np.random.default_rng([round_, 0]), None)
        json.dumps(capability), json.dumps(memory), json.dumps(report)
        for i in range(4):
            for cap in (None, capability):
                P = K.make(kind, round_, 50 + i, Meter(0.0), False, 0.5)
                P.meter.limit = lab.test_limit(P) * float(rng.choice((1.0, 0.5, 0.1, 0.01)))
                answer = learner.apply(cap, view(P), np.random.default_rng([round_, 1, i]))
                assert lab.valid(P, answer), (kind, round_, i)
    print(f"{args.rounds} rounds without an error or a malformed answer")
    return 0


if __name__ == "__main__":
    sys.exit(main())
