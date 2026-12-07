"""Control N6 of process L, generation 2, arm A: proposal g2a2's way of answering, with nothing learned.

Written by the working session after the proposal was returned and before any measurement of it
on a benchmark. It is not a proposal, no proposer saw it, and it is never a nominee.

Why it exists. The plan (``rsi6/results/process_l_20261201/PLAN.md``, changes of 2026-12-03) reads
the learned part of a learner against the best answer its own code gives with nothing learned:
its untrained answer and its controls. Here the proposal answers with a fitted model of the objective (`model`) when it holds one, and otherwise as the incumbent does with its capability; with nothing learned it answers the fast way with the starting weights.

What it does. ``acquire`` spends no unit and reads nothing of the training instances but their
layout. It returns the capability the proposal would hold with starting values only: the starting
weights, no second policy, no model of the objective (``model: None``), known answers not rebuilt,
and the further constructions on (six), where the fast constructor applies. The switches are
set as in the incumbent's controls N0 and N6 (``controls/g1a_s2_n0.py``, ``g1a_s2_n6.py``), so that
the learned parts of the incumbent and of every proposal are read against the same kind of
control. ``apply`` is the proposal's, unchanged. In the prediction form, which the proposal did not
change, nothing is returned: the answer is the untrained one.
"""
from __future__ import annotations

from rsi6.learner import learner as base
from rsi6.learner.proposed import g2a2 as proposal

FURTHER = 6              # further constructions on a new problem where the fast constructor applies


class Learner(proposal.Learner):
    further = FURTHER

    def _acquire_assign(self, problems, rng, memory):
        v = self.v
        layouts = [base.Layout(P, v) for P in problems]
        lay0 = layouts[0]
        fast = all(self._quick(P, lay) is not None for P, lay in zip(problems, layouts))
        shortlist = 1 if fast else int(v["shortlist"])
        capability = {"kind": "assign", "weights": lay0.weights(lay0.prior(v)), "learned": True, "fast": bool(fast),
                      "shortlist": int(shortlist), "alts": [], "rebuild": False,
                      "extra": int(self.further) if fast else 0, "model": None}
        report = {"form": "assign", "control": "nothing learned: the starting weights, no model, answered the proposal's way",
                  "fast": bool(fast), "further": int(capability["extra"]), "learned": False, "failed": None}
        return capability, report

    def _acquire_predict(self, problems, rng):
        return None, {"form": "predict", "control": "nothing learned: no capability", "learned": False, "failed": None}
