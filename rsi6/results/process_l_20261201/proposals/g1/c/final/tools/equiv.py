"""Check that the fast construction of proposal/learner.py (``Roll.run``) takes exactly the decisions of the
incumbent's ``construct``: same answers and totals for random weight vectors, on every made-up kind, and time both.

    python proposal/tools/equiv.py [--kinds packing,tour] [--trials 6]
"""
from __future__ import annotations

import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for p in (HERE, ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np

import kinds as K  # noqa: E402
import lab  # noqa: E402
from rsi6.kernel.problem import Meter, view  # noqa: E402
from rsi6.learner import learner as base  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", default=os.path.join(ROOT, "proposal", "learner.py"))
    parser.add_argument("--kinds", default=",".join(K.ASSIGN))
    parser.add_argument("--trials", type=int, default=6)
    parser.add_argument("--scale", type=float, default=1.0)
    args = parser.parse_args(argv)
    mod = sys.modules[lab.load(args.file, "equiv_learner").__module__]
    version = lab.fields()
    bad = 0
    for kind in args.kinds.split(","):
        t_base = t_fast = 0.0
        same = total = 0
        for number in range(args.trials):
            P = view(K.make(kind, 7, number, Meter(float("inf")), True, args.scale))
            lay = base.Layout(P, version)
            roll = mod.Roll(P, lay)
            for trial in range(3):
                for shortlist in (1, 2, 4):
                    rng = np.random.default_rng([number, trial])
                    theta = lay.prior(version) if trial == 0 else lay.prior(version) + rng.standard_normal(lay.size)
                    started = time.process_time()
                    tot_a, ans_a = base.construct(P, lay, theta, np.random.default_rng(trial), shortlist)
                    t_base += time.process_time() - started
                    started = time.process_time()
                    tot_b, ans_b = roll.run(theta, np.random.default_rng(trial), shortlist)
                    t_fast += time.process_time() - started
                    total += 1
                    same += bool(np.array_equal(ans_a, ans_b) and np.allclose(tot_a, tot_b))
        bad += same != total
        print(f"{kind:10s} same {same}/{total}  cpu incumbent {t_base:.3f} s  fast {t_fast:.3f} s  x{t_base / max(t_fast, 1e-9):.2f}", flush=True)
    print("ok" if not bad else f"{bad} kinds differ")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
