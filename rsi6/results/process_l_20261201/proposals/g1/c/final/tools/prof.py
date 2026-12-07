"""Profile the fast construction on one made-up kind:  python proposal/tools/prof.py packing [shortlist]"""
from __future__ import annotations

import cProfile
import os
import pstats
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
from rsi6.learner import learner as base  # noqa: E402

kind = sys.argv[1] if len(sys.argv) > 1 else "packing"
shortlist = int(sys.argv[2]) if len(sys.argv) > 2 else 2
mod = sys.modules[lab.load(os.path.join(ROOT, "proposal", "learner.py"), "prof_learner").__module__]
version = lab.fields()
P = view(K.make(kind, 7, 0, Meter(float("inf")), True, 1.0))
lay = base.Layout(P, version)
roll = mod.Roll(P, lay)
rng = np.random.default_rng(0)
theta = lay.prior(version) + rng.standard_normal(lay.size)


def work():
    for _ in range(30):
        roll.run(theta, rng, shortlist)


profile = cProfile.Profile()
profile.enable()
work()
profile.disable()
print(f"{kind}: n_vars {P.n_vars} n_opts {P.n_opts}, 30 constructions, shortlist {shortlist}")
pstats.Stats(profile).sort_stats("tottime").print_stats(14)
