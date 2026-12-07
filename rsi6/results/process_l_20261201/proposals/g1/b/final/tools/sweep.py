"""Answering settings compared on one acquisition: acquire once a kind and seed, then answer the fresh instances
under several settings of the learner's class constants or of fields of the capability.

    python proposal/tools/sweep.py --kinds jobs,selection --seeds 1,2 --set SHARE=0.3 --set SHARE=0.9 --cap spread=0

Every ``--set NAME=VALUE`` is one setting of a constant of the learner (as an attribute of the object); every
``--cap FIELD=VALUE`` is one setting of a field of the capability; the first column is the learner as it stands.
Acquiring is the expensive part and does not depend on these, so a sweep costs little more than one run.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

import numpy as np

import lab
from rsi6.kernel.problem import Meter, view


def answer(learner, capability, kind, seed, n_fresh):
    scores = []
    for i in range(n_fresh):
        P = lab.instance(kind, seed, 1000 + i, Meter(0.0), False)
        P.meter.limit = lab.test_limit(P)
        a = learner.apply(capability, view(P), np.random.default_rng([seed, 1, i]))
        scores.append(P.score(a) if lab.valid(P, a) else 0.0)
    return float(np.mean(scores))


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", default=os.path.join(ROOT, "proposal", "learner.py"))
    parser.add_argument("--kinds", default="jobs,selection,routing,allot,colouring,matching,packing")
    parser.add_argument("--seeds", default="1,2")
    parser.add_argument("--fresh", type=int, default=12)
    parser.add_argument("--set", action="append", default=[])
    parser.add_argument("--cap", action="append", default=[])
    args = parser.parse_args(argv)
    cls = lab.load(args.file, "sweep_new")
    with open(os.path.join(ROOT, "incumbent", "version.json")) as handle:
        version = json.load(handle)
    settings = [("as is", None, None)] + [("set " + s, s, None) for s in args.set] + [("cap " + c, None, c) for c in args.cap]
    print("kind       seed " + "  ".join(f"{name:>16s}" for name, _, _ in settings))
    totals = np.zeros(len(settings))
    rows = 0
    for kind in args.kinds.split(","):
        for seed in (int(x) for x in args.seeds.split(",")):
            learner = cls(dict(version))
            meter = Meter(0.0)
            problems = [lab.instance(kind, seed, i, meter, True) for i in range(16)]
            meter.limit = lab.BUDGET["train"] * sum(P.construction_units() for P in problems)
            capability, _, _ = learner.acquire([view(P) for P in problems], np.random.default_rng([seed, 0]), None)
            out = []
            for _, const, field in settings:
                fresh = cls(dict(version))
                cap = capability
                if const:
                    name, value = const.split("=")
                    object.__setattr__(fresh, name, json.loads(value))
                if field:
                    name, value = field.split("=")
                    cap = dict(capability, **{name: json.loads(value)})
                out.append(answer(fresh, cap, kind, seed, args.fresh))
            totals += np.array(out)
            rows += 1
            print(f"{kind:10s} {seed:4d} " + "  ".join(f"{x:16.4f}" for x in out), flush=True)
    print("mean            " + "  ".join(f"{x:16.4f}" for x in totals / max(rows, 1)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
