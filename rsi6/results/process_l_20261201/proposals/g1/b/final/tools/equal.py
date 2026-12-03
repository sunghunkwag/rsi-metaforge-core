"""The lean construction of the proposal against the incumbent's ``construct``: same answers, and the time of each.

    python proposal/tools/equal.py [--kinds packing,jobs] [--policies 6]

For each assignment kind of ``lab.py`` and of ``harness/smoke.py``, a few problems are built under the starting
policy and under random policies by both functions from the same random seed. The answers must be identical;
the CPU of each is printed (seconds per thousand steps), which is how the speed-up of the lean construction
was measured.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

import numpy as np

import lab
from rsi6.kernel.problem import Meter, view
from rsi6.learner import learner as base


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--kinds", default="packing,jobs,matching,selection,routing,colouring,allot")
    parser.add_argument("--policies", type=int, default=6)
    parser.add_argument("--file", default=os.path.join(ROOT, "proposal", "learner.py"))
    args = parser.parse_args(argv)
    new = load(args.file, "equal_new")
    smoke = load(os.path.join(ROOT, "harness", "smoke.py"), "equal_smoke")
    with open(os.path.join(ROOT, "incumbent", "version.json")) as handle:
        version = json.load(handle)
    bad = 0
    makers = [(k, lambda i, k=k: lab.instance(k, 5, i, Meter(float("inf")), i % 2 == 0)) for k in args.kinds.split(",")]
    makers += [("smoke:" + k, lambda i, k=k: smoke.instance(k, 5, i, Meter(float("inf")), True))
               for k in ("packing", "sequencing", "matching", "selection")]
    for kind, make in makers:
        t_old = t_new = 0.0
        steps = differ = runs = 0
        for i in range(3):
            P = view(make(i))
            lay = base.Layout(P, version)
            plan = new.Plan(P, version)
            rng = np.random.default_rng(i)
            thetas = [lay.prior(version)] + [lay.prior(version) + rng.standard_normal(lay.size) for _ in range(args.policies)]
            for j, theta in enumerate(thetas):
                for shortlist in ((1,) if P.ordered else (1, 2, 4)):
                    started = time.process_time()
                    tot_a, ans_a = base.construct(P, lay, theta, np.random.default_rng([i, j]), shortlist)
                    t_old += time.process_time() - started
                    started = time.process_time()
                    tot_b, ans_b = new.build(P, plan, theta, np.random.default_rng([i, j]), shortlist)
                    t_new += time.process_time() - started
                    steps += P.n_vars
                    runs += 1
                    if not (np.array_equal(ans_a, ans_b) and np.allclose(tot_a, tot_b)):
                        differ += 1
        bad += differ
        print(f"{kind:18s} {runs} constructions, {differ} differ; per 1000 steps: incumbent {1000 * t_old / steps:.3f} s, "
              f"lean {1000 * t_new / steps:.3f} s, ratio {t_old / max(t_new, 1e-9):.2f}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
