"""Check the model part of a learner on the made-up kinds of ``bench.py``.

    python proposal/tools/modelcheck.py proposal/learner.py [--kinds quad,route,fix,tasks,bins,cut,color,site,sack]

Run from the folder that holds ``rsi6/`` (PYTHONPATH unset). For each kind: the learner's own
``_learn_model`` on 16 training instances (meters without limit), what it fitted, then on 8 fresh
instances a search on the model from a random answer with every move's change checked against
the model recomputed from scratch (a mismatch is printed: a bug in a delta formula), the result
evaluated for real against the model's prediction, and the measured CPU of the search against its
work count (``Walk.work``, which stands for microseconds; a ratio far above 1 means the count is
too low and the search takes more CPU than planned).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench  # noqa: E402
import numpy as np  # noqa: E402
from rsi6.kernel.problem import Meter, view  # noqa: E402


def load(path):
    spec = importlib.util.spec_from_file_location("checked_learner", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("file")
    parser.add_argument("--kinds", default="quad,route,fix,tasks,bins,cut,color,site,sack")
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args(argv)
    dm = load(args.file)
    with open(os.path.join(bench.ROOT, "incumbent", "version.json")) as handle:
        version = json.load(handle)
    learner = dm.Learner(dict(version))
    original = dm.Walk.step
    mismatches = [0]

    def checked(self):
        moved = original(self)
        if moved:
            true = self.obj.value(self.a)
            if np.abs(true - self.val).max() > 1e-6 * (1.0 + np.abs(true).max()):
                mismatches[0] += 1
                self.val = true
        return moved

    dm.Walk.step = checked
    bad = 0
    for kind in args.kinds.split(","):
        problems = [view(bench.instance(kind, args.seed, i, Meter(float("inf")), True)) for i in range(bench.N_TRAIN)]
        model, about = learner._learn_model(problems, np.random.default_rng(0))
        print(f"{kind:6s} model: {json.dumps(about)[:300]}")
        if model is None:
            continue
        mismatches[0] = 0
        spent = work = 0.0
        missed = 0
        for i in range(8):
            raw = bench.instance(kind, args.seed, bench.N_TRAIN + i, Meter(float("inf")), False)
            P = view(raw)
            obj = dm.Objective.build(P, model)
            if obj is None:
                print("   the model does not apply to a fresh instance")
                bad += 1
                continue
            rng = np.random.default_rng(i)
            a = dm.random_answer(P, rng) if P.start_answer is None else np.array(P.start_answer)
            walk = dm.Walk(P, obj, a, rng)
            started = time.process_time()
            found, _ = dm.search(walk, dm.SEARCH * dm.apply_cost(P), max(2, int(round(dm.KICK * P.n_vars))), dm.STALL)
            spent += time.process_time() - started
            work += walk.work
            real = np.asarray(P.evaluate(found), float)
            if not learner._holds(obj, found, real):
                missed += 1
        bad += mismatches[0] + missed
        print(f"{'':6s} moves checked, mismatches {mismatches[0]}; results missed by the model {missed}; "
              f"CPU {1e3 * spent / 8:.1f} ms per search, measured / counted {1e6 * spent / max(work, 1e-9):.2f}")
    print("ok" if not bad else f"{bad} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
