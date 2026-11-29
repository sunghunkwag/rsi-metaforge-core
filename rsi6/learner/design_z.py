"""Design z: design y's improver, used only when the record represents the kinds it judges (development; 2026-11-29).

Design y (``rsi6/learner/design_y.py``) judges an observer by whether a model fitted on the earlier kinds of the
record predicts a later kind, and removes what does not carry. On generation 2's record its later kind was the
equivalence section represented by 36 of its 190 theorems, the ones that do not depend on the gate; judged on
them, the improver removed seven of the first model's thirteen observers, among them the two it had found
strongest, and the model it made proved fewer test theorems than the first (``rsi6/results/design_y_20261129/``).
A kind the record barely reaches is not a sample of that kind.

Design z changes when design y's rule applies: **a kind counts when the record has proved at least half of the
train part's theorems of that kind** (and holds at least 50 events from it). With two kinds or more that count, the
improver is design y's, over those kinds; otherwise it is design x's. Nothing else changes.
"""
from __future__ import annotations

import numpy as np

from rsi6.learner.design_x import Record, XModel, fit, make as make_x
from rsi6.learner.design_y import MIN_EVENTS, criterion, select

COVER = 0.5


def counted_kinds(kinds, coverage, min_events: int = MIN_EVENTS, cover: float = COVER) -> list:
    """The kinds that count: ``coverage[k]`` is the share of kind k's theorems the record proved."""
    kinds = np.asarray(kinds)
    return [k for k in sorted(set(kinds.tolist()))
            if coverage.get(k, 0.0) >= cover and int(np.sum(kinds == k)) >= min_events]


def make(events, kinds, coverage, start=(), l2_grid=(0.25, 1.0, 4.0), gain: float = 2.0, log=None) -> XModel:
    """The improver of design z. ``kinds``: the kind of each event's theorem; ``coverage``: kind -> share proved."""
    if not events:
        return XModel(specs=list(start))
    counted = counted_kinds(kinds, coverage)
    if len(counted) < 2:
        return make_x(events, start=start, l2_grid=l2_grid, gain=gain, log=log)
    rec = Record(events)
    k = np.asarray(kinds)
    folds = [(k < c, k == c) for c in counted[1:]]
    specs, chosen = select(rec, folds, start=start, l2=1.0, gain=gain, log=log)
    if not specs:
        return XModel(events=rec.n, chosen=chosen)
    l2 = max(l2_grid, key=lambda lam: criterion(rec, folds, specs, lam))
    w = fit(rec.subset(np.ones(rec.n, dtype=bool)), specs, l2)
    return XModel(specs=specs, weights=w, l2=l2, events=rec.n, chosen=chosen)
