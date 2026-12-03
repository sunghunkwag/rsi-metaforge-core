"""Where the CPU of a construction goes: a profile of the lean construction on one lab kind.

    python proposal/tools/prof.py matching [--base]      (--base profiles the incumbent's construct instead)
"""
import cProfile, pstats, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
import numpy as np
import lab, equal
from rsi6.kernel.problem import Meter, view
from rsi6.learner import learner as base

kind = sys.argv[1] if len(sys.argv) > 1 else "matching"
new = equal.load(os.path.join(ROOT, "proposal", "learner.py"), "prof_new")
version = json.load(open(os.path.join(ROOT, "incumbent", "version.json")))
P = view(lab.instance(kind, 5, 0, Meter(float("inf")), True))
lay = base.Layout(P, version); plan = new.Plan(P, version)
rng = np.random.default_rng(0)
thetas = [lay.prior(version) + rng.standard_normal(lay.size) for _ in range(20)]
def run_new():
    for t in thetas: new.build(P, plan, t, np.random.default_rng(1), 1 if P.ordered else 2)
def run_old():
    for t in thetas: base.construct(P, lay, t, np.random.default_rng(1), 1 if P.ordered else 2)
pr = cProfile.Profile(); pr.enable(); (run_old if "--base" in sys.argv else run_new)(); pr.disable()
pstats.Stats(pr).sort_stats("tottime").print_stats(18)
