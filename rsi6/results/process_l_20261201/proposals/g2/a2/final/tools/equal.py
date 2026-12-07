"""Check that ``Quick.run`` chooses as ``base.construct`` does with a short list of one.

    python proposal/tools/equal.py proposal/learner.py

For random weights on instances of every assignment kind of ``bench.py`` the two constructions
must return the same totals (ties are broken differently, so options that are alike may be exchanged), and
the time of one construction step of each is printed.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench  # noqa: E402
import numpy as np  # noqa: E402
from rsi6.kernel.problem import Meter, view  # noqa: E402
from rsi6.learner import learner as base  # noqa: E402
from rsi6.learner import version as versions  # noqa: E402


def main(path):
    module_cls = bench.load(path, "proposal_learner")
    module = sys.modules["proposal_learner"]
    if not hasattr(module, "Quick"):                     # a subclass of the incumbent: its fast constructor
        from rsi6.learner.proposed import g1a_s2 as module  # noqa: E402
    v = versions.default()
    v["model.batch"] = 2
    for kind in ("bins", "shop", "quad", "sack", "fix", "route", "tasks"):
        same = total = stuck = 0
        t_quick = t_base = t_base4 = 0.0
        steps = 0
        for number in range(6):
            raw = bench.instance(kind, 5, number, Meter(float("inf")), True)
            if raw.var_attr.size:                                # no two variables alike: no ties among them
                raw.var_attr = raw.var_attr + 1e-6 * np.random.default_rng(number).random(raw.var_attr.shape)
            P = view(raw)
            lay = base.Layout(P, v)
            q = module.Quick(P, lay)
            if not q.valid:
                break
            for trial in range(3):
                theta = np.random.default_rng([number, trial]).standard_normal(lay.size)
                if trial == 0:
                    theta = lay.prior(v) + 0.3 * theta
                t0 = time.process_time()
                try:
                    ta, a = q.run(theta, np.random.default_rng(0))
                    t1 = time.process_time()
                    tb, b = base.construct(P, lay, theta, np.random.default_rng(0), 1)
                    t2 = time.process_time()
                    base.construct(P, lay, theta, np.random.default_rng(0), 4)
                    t3 = time.process_time()
                except ValueError:                               # a construction that ran out of options
                    stuck += 1
                    continue
                t_quick, t_base, t_base4, steps = t_quick + t1 - t0, t_base + t2 - t1, t_base4 + t3 - t2, steps + P.n_vars
                total += 1
                same += bool(np.allclose(ta, tb))
        if not steps:
            print(f"{kind:6s} the fast constructor does not apply (no order and no descriptors of the variables)")
            continue
        print(f"{kind:6s} same totals {same} of {total} (and {stuck} constructions ran out of options); per step: quick {1e6 * t_quick / steps:.0f} us, "
              f"incumbent with one {1e6 * t_base / steps:.0f} us, with four {1e6 * t_base4 / steps:.0f} us")


if __name__ == "__main__":
    main(sys.argv[1])
