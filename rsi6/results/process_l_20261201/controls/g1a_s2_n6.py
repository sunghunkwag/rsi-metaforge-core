"""Control N6 of process L, generation 1: as control N0 (``g1a_s2_n0.py``, which says what both are
for), with the nominee's further constructions switched on wherever its constructor applies.

The nominee decides from a trial on the training instances whether a new problem gets up to six
further constructions under changed weights. That decision is learned; a learner that has learned
nothing has to fix it one way or the other. N0 fixes it at none, N6 at the nominee's six. The
reading takes whichever of the two answers better (``PLAN.md``).

Written by the working session; not a proposal.
"""
from __future__ import annotations

from rsi6.learner import learner as base
from rsi6.learner.proposed import g1a_s2 as nominee


class Learner(nominee.Learner):
    further = nominee.EXTRA

    def _acquire_assign(self, problems, rng, memory):
        v = self.v
        layouts = [base.Layout(P, v) for P in problems]
        lay0 = layouts[0]
        fast = all(self._quick(P, lay) is not None for P, lay in zip(problems, layouts))
        shortlist = 1 if fast else int(v["shortlist"])
        capability = {"kind": "assign", "weights": lay0.weights(lay0.prior(v)), "learned": True, "fast": bool(fast),
                      "shortlist": int(shortlist), "alts": [], "rebuild": False, "extra": int(self.further) if fast else 0}
        report = {"form": "assign", "control": "nothing learned: the starting weights, answered the nominee's way",
                  "fast": bool(fast), "further": int(capability["extra"]), "learned": False, "failed": None}
        return capability, report

    def _acquire_predict(self, problems, rng):
        return None, {"form": "predict", "control": "nothing learned: no capability", "learned": False, "failed": None}
