"""Run a learner under budgets and numbers of training problems the protocol does not use.

    python proposal/tools/stress.py proposal/learner.py

For every made-up kind of ``harness/smoke.py`` and the kinds ``fix``, ``plain``, ``route`` and ``tasks`` of ``bench.py``:
training budgets from almost nothing to the registered one, test budgets from almost nothing to
the registered one, one to sixteen training problems, and a second ``acquire`` that is handed the
memory of the first. Exceptions are let through (the constant ``STRICT`` of the proposal) except on ``tasks``, whose
constructions can run out of options. Any exception, any answer that is not well formed and any capability or
report that is not plain JSON is printed. Ends with status 1 if there was one.
"""
import importlib.util
import json
import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench  # noqa: E402
import numpy as np  # noqa: E402
from rsi6.kernel.problem import Meter, view  # noqa: E402

spec = importlib.util.spec_from_file_location("smoke", os.path.join(bench.ROOT, "harness", "smoke.py"))
smoke = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smoke)


def make(kind, seed, number, meter, training):
    if kind in smoke.KINDS:
        return smoke.instance(kind, seed, number, meter, training)
    return bench.instance(kind, seed, number, meter, training)


def main(path):
    cls = bench.load(path, "proposal_learner")
    with open(os.path.join(bench.ROOT, "incumbent", "version.json")) as handle:
        version = json.load(handle)
    bad = runs = 0
    module = sys.modules["proposal_learner"]
    for kind in list(smoke.KINDS) + ["fix", "plain", "route", "tasks"]:
        if hasattr(module, "STRICT"):
            module.STRICT = kind != "tasks"                      # only that kind has constructions that run out of options
        for n_train, train_scale, test_scale in ((16, 1.0, 1.0), (16, 0.3, 0.5), (16, 0.05, 0.1), (16, 0.004, 0.02), (16, 0.0, 0.0),
                                                 (1, 1.0, 1.0), (2, 1.0, 0.3), (3, 0.2, 1.0), (5, 1.0, 1.0)):
            runs += 1
            try:
                learner = cls(dict(version))
                meter = Meter(0.0)
                problems = [make(kind, 2, i, meter, True) for i in range(n_train)]
                meter.limit = train_scale * 40.0 * sum(P.construction_units() for P in problems)
                cap, memory, report = learner.acquire([view(P) for P in problems], np.random.default_rng(5), None)
                json.dumps(cap), json.dumps(memory), json.dumps(report)
                # a second category handed the memory of the first
                meter2 = Meter(0.0)
                again = [make(kind, 3, i, meter2, True) for i in range(n_train)]
                meter2.limit = train_scale * 40.0 * sum(P.construction_units() for P in again)
                cap2, memory2, report2 = learner.acquire([view(P) for P in again], np.random.default_rng(6), memory)
                json.dumps(cap2), json.dumps(memory2), json.dumps(report2)
                for c in (None, cap, cap2):
                    for i in range(4):
                        P = make(kind, 2, 100 + i, Meter(0.0), False)
                        P.meter.limit = test_scale * bench.test_limit(P)
                        answer = learner.apply(c, view(P), np.random.default_rng(i))
                        if not bench.valid(P, answer):
                            bad += 1
                            print(kind, n_train, train_scale, test_scale, "answer not well formed")
            except Exception:                                        # noqa: BLE001
                bad += 1
                print(kind, n_train, train_scale, test_scale, "FAILED\n" + traceback.format_exc())
    print(f"{runs} settings, {bad} failures")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
