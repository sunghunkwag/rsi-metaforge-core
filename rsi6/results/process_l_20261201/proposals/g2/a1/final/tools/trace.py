"""Follow the search of ``acquire`` on one made-up kind: the quality of every mean it passed.

    python proposal/tools/trace.py proposal/learner.py sack 1

Runs ``acquire`` with ``TRACE`` on, then constructs every mean of the search on all training
problems (with meters of their own, so nothing is charged to the run) and prints the mean relative
improvement over the starting weights, per round. Shows whether a search drifts, and where.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench  # noqa: E402
import json  # noqa: E402
import numpy as np  # noqa: E402
from rsi6.kernel.problem import Meter, view  # noqa: E402
from rsi6.learner import learner as base  # noqa: E402
from rsi6.learner.proposed import g1a_s2 as inc  # noqa: E402  (Quick, _key, _better, TRACE live there)


def main(path, kind, seed):
    cls = bench.load(path, "proposal_learner")
    module = sys.modules["proposal_learner"]
    module.TRACE = True
    inc.TRACE = True                                  # the copied search of the proposal reads the incumbent's switch
    with open(os.path.join(bench.ROOT, "incumbent", "version.json")) as handle:
        version = json.load(handle)
    learner = cls(dict(version))
    meter = Meter(0.0)
    problems = [bench.instance(kind, seed, i, meter, True) for i in range(bench.N_TRAIN)]
    meter.limit = bench.BUDGET["train"] * sum(P.construction_units() for P in problems)
    capability, _, report = learner.acquire([view(P) for P in problems], np.random.default_rng([seed, 0]), None)
    free = [view(bench.instance(kind, seed, i, Meter(float("inf")), True)) for i in range(bench.N_TRAIN)]
    lays = [base.Layout(P, learner.v) for P in free]
    quick = [inc.Quick(P, lay) for P, lay in zip(free, lays)]
    start = lays[0].prior(learner.v)

    def keys(theta):
        return [inc._key(q.run(theta, np.random.default_rng(7))[0], P) for q, P in zip(quick, free)]

    ref = keys(start)
    print("learned", report.get("learned"), "improvement", report.get("improvement"), "sizes", [P.n_vars for P in free])
    for t, theta in enumerate(report["trace"]):
        row = [inc._better(k, r) for k, r in zip(keys(np.array(theta)), ref)]
        print(f"round {t + 1:2d} mean {np.mean(row):+.4f}  " + " ".join(f"{x:+.2f}" for x in row))
    names = lays[0].names
    last = np.array(report["trace"][-1])
    print("last mean:", ", ".join(f"{n}={w:+.2f}" for n, w in zip(names, last) if abs(w - start[names.index(n)]) > 1e-9))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]))
