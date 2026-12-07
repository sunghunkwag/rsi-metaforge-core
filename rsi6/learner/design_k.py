"""Design k: design z's improver with the kinds of the record weighed alike (development; 2026-11-29).

Design z (``rsi6/learner/design_z.py``) judges observers by whether a model fitted on earlier kinds of its record
predicts a later kind, where the record represents the kinds it judges. Its third model, like design x's, proves
as many test theorems as the second at 100,000 units and a few more at 20,000; both third models make most proofs
cheaper and lose some of the hardest theorems of the sections furthest from the train part
(``rsi6/results/design_z_20261129/README.md``). Generation 3's record has 900 of its 1642 events from one kind
(conjunction): every fit the improver makes is mostly a fit to that kind.

Design k changes one thing, where design z's rule applies (two kinds or more that count): **every kind that
counts weighs the same** — in each fit, the events of a kind are weighted so that each kind's weights sum to the
same total; in the criterion, each predicted kind's held-out log-likelihood is its mean per event, times the mean
number of events of the predicted kinds. Otherwise the improver is design z's (and so design x's where fewer than
two kinds count).
"""
from __future__ import annotations

import numpy as np

from rsi6.learner.design_x import Record, Sub, XModel, _flat, _lbfgs, grammar, make as make_x, score_rows, width
from rsi6.learner.design_z import COVER, counted_kinds

MIN_EVENTS = 50


def _wloglik(sub: Sub, s: np.ndarray, w_ev: np.ndarray):
    """Weighted log-likelihood (``w_ev`` one weight per event of ``sub``) and each row's probability."""
    m = np.maximum.reduceat(s, sub.starts)
    z = np.add.reduceat(sub.counts * np.exp(s - m[sub.ev]), sub.starts)
    logz = m + np.log(z)
    p = sub.counts * np.exp(s - logz[sub.ev])
    return float(np.sum(w_ev * (s[sub.chosen] - logz))), p


def wfit(sub: Sub, specs, l2: float, w_ev: np.ndarray, offset=None, init=None) -> dict:
    specs = [tuple(s) for s in specs]
    offs, idx, d = _flat(sub, specs)
    base = np.zeros(len(sub.counts)) if offset is None else offset
    k = idx.shape[1]
    chosen_idx = idx[sub.chosen].ravel()
    chosen_w = np.repeat(w_ev, k)
    row_w = w_ev[sub.ev]

    def f(w):
        s = base + (w[idx].sum(axis=1) if k else 0.0)
        ll, p = _wloglik(sub, s, w_ev)
        g = (np.bincount(idx.ravel(), weights=np.repeat(p * row_w, k), minlength=d)
             - np.bincount(chosen_idx, weights=chosen_w, minlength=d))
        return -ll + 0.5 * l2 * w.dot(w), g + l2 * w

    w0 = np.zeros(d)
    if init:
        for spec in specs:
            if spec in init:
                w0[offs[spec]:offs[spec] + width(spec)] = init[spec]
    w = _lbfgs(f, w0) if d else w0
    return {spec: w[offs[spec]:offs[spec] + width(spec)].copy() for spec in specs}


def balanced(kinds_ev: np.ndarray, counted) -> np.ndarray:
    """Event weights under which every counted kind weighs the same and the total is the number of events of those
    kinds; events of kinds that do not count keep weight 1."""
    w = np.ones(len(kinds_ev))
    n = {c: int(np.sum(kinds_ev == c)) for c in counted}
    total = sum(n.values())
    for c in counted:
        w[kinds_ev == c] = total / (len(counted) * n[c])
    return w


class _Folds:
    def __init__(self, rec: Record, kinds_ev: np.ndarray, counted):
        self.parts = []
        sizes = [int(np.sum(kinds_ev == c)) for c in counted[1:]]
        self.scale = float(np.mean(sizes))
        for c in counted[1:]:
            tr, te = kinds_ev < c, kinds_ev == c
            a, b = rec.subset(tr), rec.subset(te)
            earlier = [x for x in counted if x < c]
            wa = balanced(kinds_ev[tr], earlier)
            self.parts.append((a, b, wa, np.ones(b.n), int(te.sum())))

    def value(self, scores_b) -> float:
        return sum(self.scale * _wloglik(b, s, wb)[0] / n for (a, b, wa, wb, n), s in zip(self.parts, scores_b))


def criterion(folds: _Folds, specs, l2: float) -> float:
    out = []
    for a, b, wa, wb, n in folds.parts:
        w = wfit(a, specs, l2, wa) if specs else {}
        out.append(score_rows(b, w))
    return folds.value(out)


def select(rec: Record, folds: _Folds, start=(), l2: float = 1.0, gain: float = 2.0, max_specs: int = 40, log=None):
    specs = [tuple(s) for s in start]
    chosen = []

    def fitted(sp, init=None):
        ws = [(wfit(a, sp, l2, wa, init=init[i] if init else None) if sp else {})
              for i, (a, b, wa, wb, n) in enumerate(folds.parts)]
        sa = [score_rows(a, w) for (a, b, wa, wb, n), w in zip(folds.parts, ws)]
        sb = [score_rows(b, w) for (a, b, wa, wb, n), w in zip(folds.parts, ws)]
        return ws, sa, sb

    ws, sa, sb = fitted(specs)
    current = folds.value(sb)
    while len(specs) < max_specs:
        best, best_ll = None, current
        for spec in grammar():
            if spec in specs:
                continue
            trial = []
            for (a, b, wa, wb, n), s_a, s_b in zip(folds.parts, sa, sb):
                w = wfit(a, [spec], l2, wa, offset=s_a)[spec]
                trial.append(s_b + w[b.value(spec)])
            ll = folds.value(trial)
            if ll > best_ll:
                best, best_ll = spec, ll
        if best is None or best_ll - current <= gain:
            break
        specs.append(best)
        ws, sa, sb = fitted(specs)
        new = folds.value(sb)
        chosen.append({"add": "|".join(best), "gain_scored": round(best_ll - current, 3), "after_refit": round(new, 3)})
        if log:
            log(f"  + {'|'.join(best)}: across kinds, balanced {current:.1f} -> {new:.1f}")
        current = new
    while len(specs) > 1:
        trial = []
        for spec in specs:
            rest = [s for s in specs if s != spec]
            wr, _, sbr = fitted(rest, [{s: w[s] for s in rest} for w in ws])
            trial.append((folds.value(sbr), spec, wr))
        ll, spec, wr = max(trial, key=lambda x: x[0])
        if ll <= current:
            break
        specs.remove(spec)
        ws = wr
        chosen.append({"remove": "|".join(spec), "after": round(ll, 3)})
        if log:
            log(f"  - {'|'.join(spec)}: across kinds, balanced {current:.1f} -> {ll:.1f}")
        current = ll
    return specs, chosen


def make(events, kinds, coverage, start=(), l2_grid=(0.25, 1.0, 4.0), gain: float = 2.0, log=None) -> XModel:
    """The improver of design k. ``kinds``: the kind of each event's theorem; ``coverage``: kind -> share proved."""
    if not events:
        return XModel(specs=list(start))
    counted = counted_kinds(kinds, coverage, min_events=MIN_EVENTS, cover=COVER)
    if len(counted) < 2:
        return make_x(events, start=start, l2_grid=l2_grid, gain=gain, log=log)
    rec = Record(events)
    k = np.asarray(kinds)
    folds = _Folds(rec, k, counted)
    specs, chosen = select(rec, folds, start=start, l2=1.0, gain=gain, log=log)
    if not specs:
        return XModel(events=rec.n, chosen=chosen)
    l2 = max(l2_grid, key=lambda lam: criterion(folds, specs, lam))
    allsub = rec.subset(np.ones(rec.n, dtype=bool))
    w = wfit(allsub, specs, l2, balanced(k, counted))
    return XModel(specs=specs, weights=w, l2=l2, events=rec.n, chosen=chosen)
