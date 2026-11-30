"""Design y: an improver that judges an observer by whether it carries to a kind it was not fitted on (development;
2026-11-29).

Design x (``rsi6/learner/design_x.py``) chooses the observers of its model from its own record by the likelihood
of held-out proofs, the folds being two halves of the theorems. Its generations reach further each time, and its
second model is better than its first on sections none of them read; its third, made from three times the proofs,
is not better than the second at the larger test budget (``rsi6/results/design_x_20261129/README.md``). Read on the
train record afterwards, the third model's observers predict a section they were not fitted on worse than the
second's: folds of theorems share their sections, so the improver admits observers that help inside a section and
not across sections, and it never removes an observer it inherited.

Design y changes only the improver, and only once its record can say something about carrying between kinds:

* **The kinds of the record** are the sections of the train part its proofs come from, in the database's order.
  A kind counts when the record has at least ``MIN_EVENTS`` events from it.
* **With two kinds or more that count**, an observer set is judged *prequentially across kinds*: for every kind
  that counts after the first, a model is fitted on the events of every earlier kind and scored on that kind's
  events; the criterion is the sum of those held-out log-likelihoods. That is the record's own version of what the
  test asks: does what was learned on earlier kinds predict a later one?
* The improver then adds, one at a time, the observer of the grammar that most raises the criterion, while the
  rise is above 2 nats (as design x), and **removes**, one at a time, any observer of its model, inherited or
  added, whose removal raises the criterion. It picks the penalty by the same criterion, and fits the weights on
  the whole record.
* **With one kind that counts** (a record from the first section only), there is nothing to say about carrying,
  and the improver is design x's, unchanged: two folds of theorems, additions only.

Nothing else changes: the primitives, the grammar, the model, the search, the units. Names never enter the
criterion either; a kind is where a theorem sits in the database, which the record carries, not what it says.
"""
from __future__ import annotations

import numpy as np

from rsi6.learner.design_x import (Record, XModel, _loglik, fit, grammar, make as make_x, score_rows)

MIN_EVENTS = 50


def kind_folds(rec: Record, kinds, min_events: int = MIN_EVENTS):
    """Prequential folds across kinds: (train mask, test mask) for every kind that counts after the first;
    ``kinds[e]`` is the kind (an int, in the database's order) of event ``e``. None when fewer than two count."""
    kinds = np.asarray(kinds)
    counted = [k for k in sorted(set(kinds.tolist())) if int(np.sum(kinds == k)) >= min_events]
    if len(counted) < 2:
        return None
    return [(kinds < k, kinds == k) for k in counted[1:]]


def criterion(rec: Record, folds, specs, l2: float) -> float:
    total = 0.0
    for tr, te in folds:
        a, b = rec.subset(tr), rec.subset(te)
        w = fit(a, specs, l2) if specs else {}
        total += _loglik(b, score_rows(b, w))[0]
    return total


def select(rec: Record, folds, start=(), l2: float = 1.0, gain: float = 2.0, max_specs: int = 40, log=None):
    """Forward additions while the criterion rises by more than ``gain``, then removals while it rises at all."""
    specs = [tuple(s) for s in start]
    subs = [(rec.subset(tr), rec.subset(te)) for tr, te in folds]
    chosen = []

    def fitted():
        out = []
        for a, b in subs:
            w = fit(a, specs, l2) if specs else {}
            out.append((score_rows(a, w), score_rows(b, w)))
        return out

    def value(sc):
        return sum(_loglik(b, s_b)[0] for (a, b), (_, s_b) in zip(subs, sc))

    sc = fitted()
    current = value(sc)
    while len(specs) < max_specs:
        best, best_ll = None, current
        for spec in grammar():
            if spec in specs:
                continue
            ll = 0.0
            for (a, b), (s_a, s_b) in zip(subs, sc):
                w = fit(a, [spec], l2, offset=s_a)[spec]
                ll += _loglik(b, s_b + w[b.value(spec)])[0]
            if ll > best_ll:
                best, best_ll = spec, ll
        if best is None or best_ll - current <= gain:
            break
        specs.append(best)
        sc = fitted()
        new = value(sc)
        chosen.append({"add": "|".join(best), "gain_scored": round(best_ll - current, 3), "after_refit": round(new, 3)})
        if log:
            log(f"  + {'|'.join(best)}: across kinds {current:.1f} -> {new:.1f} nats")
        current = new

    def fit_folds(sp, init=None):
        return [(fit(a, sp, l2, init=init[i] if init else None) if sp else {}) for i, (a, b) in enumerate(subs)]

    def value_w(ws):
        return sum(_loglik(b, score_rows(b, w))[0] for (a, b), w in zip(subs, ws))

    ws = fit_folds(specs)
    current = value_w(ws)
    while len(specs) > 1:
        trial = []
        for spec in specs:
            rest = [s for s in specs if s != spec]
            wr = fit_folds(rest, [{s: w[s] for s in rest} for w in ws])
            trial.append((value_w(wr), spec, wr))
        ll, spec, wr = max(trial, key=lambda x: x[0])
        if ll <= current:
            break
        specs.remove(spec)
        ws = wr
        chosen.append({"remove": "|".join(spec), "after": round(ll, 3)})
        if log:
            log(f"  - {'|'.join(spec)}: across kinds {current:.1f} -> {ll:.1f} nats")
        current = ll
    return specs, chosen


def make(events, kinds, start=(), l2_grid=(0.25, 1.0, 4.0), gain: float = 2.0, log=None) -> XModel:
    """The improver of design y. ``events``: (codes, k, theorem); ``kinds``: the kind of each event's theorem."""
    if not events:
        return XModel(specs=list(start))
    rec = Record(events)
    folds = kind_folds(rec, kinds)
    if folds is None:
        return make_x(events, start=start, l2_grid=l2_grid, gain=gain, log=log)
    specs, chosen = select(rec, folds, start=start, l2=1.0, gain=gain, log=log)
    if not specs:
        return XModel(events=rec.n, chosen=chosen)
    l2 = max(l2_grid, key=lambda lam: criterion(rec, folds, specs, lam))
    w = fit(rec.subset(np.ones(rec.n, dtype=bool)), specs, l2)
    m = XModel(specs=specs, weights=w, l2=l2, events=rec.n, chosen=chosen)
    return m
