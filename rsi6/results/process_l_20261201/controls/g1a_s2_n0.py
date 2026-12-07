"""Control N0 of process L, generation 1: the nominee's way of answering, with nothing learned.

Written by the working session. It is not a proposal, no proposer saw it, and it is never a
nominee.

Why it exists. The nominee (``rsi6/learner/proposed/g1a_s2.py``) answers **without** a capability
exactly as the incumbent does (the call goes to the incumbent's code), and **with** a capability
in another way: its own constructor (one variable per step where that applies, a quarter of the
units of a construction), a second policy, further constructions under changed weights, then
the incumbent's random changes of the answer. Its acquired score minus its untrained score
therefore holds two things at once: what was learned from the training instances, and a way of
answering that is switched on only when something was learned. The gate's clauses cannot tell
them apart, because the nominee's untrained score is the incumbent's by construction.

What it does. ``acquire`` spends no unit and reads nothing of the training instances but their
layout. It returns the capability the nominee would return if its search had ended where it
started: the starting weights, no second policy, known answers not rebuilt, and no further
constructions (``FURTHER = 0``; control N6 is the same with the further constructions switched
on). ``apply`` is the nominee's, unchanged. In the prediction form nothing is returned: without
fitted weights the nominee's answer is the uninformed answer, which is the untrained one.

The acquired score of this learner is the nominee's way of answering with nothing learned. The
nominee's acquired score minus this one is what the nominee learned from the training instances.
"""
from __future__ import annotations

from rsi6.learner import learner as base
from rsi6.learner.proposed import g1a_s2 as nominee

FURTHER = 0              # further constructions on a new problem where the nominee's constructor applies


class Learner(nominee.Learner):
    further = FURTHER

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
