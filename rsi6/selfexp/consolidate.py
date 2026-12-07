"""From verified runs to the model of ``rsi6/selfexp/learner_se.py``.

A *verification run* is a run of the learner in which it was told where to start and what to
deploy (``START``, ``MODE``, ``SEARCH``), so that the run's outcome says whether a belief would
have been right. Every function here reads such runs as rows

    {"category", "seed", "untrained", "acquired", "report"}

and nothing else: no kind is named in this module, and no number in it was chosen by looking at
any kind.

``expectation``: where learning ended. A kind is *verified* if, over its runs that started at
the incumbent's weights and deployed what was learned, the mean gain over the untrained answers
is positive with a t of at least ``T_MIN``. For a descriptor name that at least ``MIN_KINDS``
verified kinds have, the kinds' mean learned weights are combined as a random-effects mean (the
kinds may truly differ); the model expects that mean if it is at least ``Z_MIN`` standard errors
from the incumbent's starting weight, and the starting weight otherwise; the spread is the
standard deviation of the true ends between kinds.

``gate``: whether to believe what was learned. Rows of runs that deployed what was learned, with
the evidence the learner had and the gain that followed; a ridge regression of the gain (in
units of the kind's root mean square gain) on the evidence, every kind weighing the same. ``start_rule``: the threshold on the first check's
evidence above which starting at the expectation paid, every kind weighing the same.
"""
from __future__ import annotations

import math

import numpy as np

T_MIN = 2.0
Z_MIN = 2.0
MIN_KINDS = 2
SE_FLOOR = 0.1
FEATURES = ("pooled", "held", "rounds")
RIDGE = 1.0
THRESHOLDS = (-0.5, -0.25, 0.0, 0.25, 0.5, 0.75, 1.0)


def by_kind(rows) -> dict:
    out = {}
    for row in rows:
        out.setdefault(row["category"], []).append(row)
    return out


def blank_learned(rows) -> list:
    """Runs that started at the incumbent's weights, searched, and deployed what was learned."""
    return [r for r in rows if r["report"].get("start") == "p0" and r["report"].get("decision") == "learned"
            and r["report"].get("mode", [None, None, True])[1] == "learned"]


def verified(rows) -> dict:
    """Per kind: the number of runs, the mean gain of deploying what was learned, its t, and whether it counts."""
    out = {}
    for kind, runs in by_kind(blank_learned(rows)).items():
        gain = np.array([r["acquired"] - r["untrained"] for r in runs])
        sd = float(gain.std(ddof=1)) if len(gain) > 1 else 0.0
        t = float(gain.mean() / (sd / math.sqrt(len(gain)))) if sd > 0 else (math.inf if gain.mean() > 0 else 0.0)
        out[kind] = {"runs": len(runs), "gain": float(gain.mean()), "t": t, "verified": bool(gain.mean() > 0 and t >= T_MIN)}
    return out


def random_effects(y, v) -> tuple:
    """``(mean, standard error, tau)`` of values ``y`` with sampling variances ``v`` (DerSimonian and Laird)."""
    y, v = np.asarray(y, float), np.asarray(v, float)
    w = 1.0 / v
    fixed = float((w * y).sum() / w.sum())
    q = float((w * (y - fixed) ** 2).sum())
    c = float(w.sum() - (w ** 2).sum() / w.sum())
    tau2 = max(0.0, (q - (len(y) - 1)) / c) if c > 0 else 0.0
    w = 1.0 / (v + tau2)
    return float((w * y).sum() / w.sum()), float(1.0 / math.sqrt(w.sum())), math.sqrt(tau2)


def expectation(rows, leave_out=()) -> dict:
    """``{"entries": {name: {"mean", "spread", "z", "shift", "kinds"}}, "kinds": verified(...)}`` from the rows of
    every kind that is not in ``leave_out``."""
    rows = [r for r in rows if r["category"] not in leave_out]
    table = verified(rows)
    ends, starts = {}, {}
    for kind, runs in by_kind(blank_learned(rows)).items():
        if not table[kind]["verified"]:
            continue
        for name in runs[0]["report"]["weights"]:
            w = np.array([r["report"]["weights"][name] for r in runs])
            se = max(float(w.std(ddof=1)) / math.sqrt(len(w)), SE_FLOOR) if len(w) > 1 else 1.0
            ends.setdefault(name, {})[kind] = (float(w.mean()), se)
            starts.setdefault(name, []).append(float(runs[0]["report"]["start_weights"][name]))
    entries = {}
    for name in sorted(ends):
        kinds = sorted(ends[name])
        if len(kinds) < MIN_KINDS or len(set(starts[name])) != 1:
            continue
        start = starts[name][0]
        mean, se, tau = random_effects([ends[name][k][0] - start for k in kinds], [ends[name][k][1] ** 2 for k in kinds])
        z = mean / se
        entries[name] = {"mean": round(start + mean if abs(z) >= Z_MIN else start, 4), "spread": round(tau, 4), "z": round(z, 2),
                         "shift": round(mean, 4), "kinds": {k: [round(ends[name][k][0], 4), round(ends[name][k][1], 4)] for k in kinds}}
    return {"entries": entries, "kinds": table}


# ---- the gates ------------------------------------------------------------------------------------
def gate_rows(rows, start_outcome=None) -> list:
    """``(kind, seed, evidence, gain)`` of the runs that deployed what was learned and had evidence. The gain is over
    the answers of the start: the untrained answers for a run that started at the incumbent's weights, and for a run
    that started at the expectation the outcome of the run that deployed that start (``start_outcome[(kind, seed)]``)."""
    out = []
    for r in rows:
        rep = r["report"]
        if rep.get("decision") != "learned" or "evidence" not in rep:
            continue
        if rep["start"] == "p0":
            base = r["untrained"]
        else:
            if start_outcome is None or (r["category"], r["seed"]) not in start_outcome:
                continue
            base = start_outcome[(r["category"], r["seed"])]
        out.append((r["category"], r["seed"], rep["evidence"], r["acquired"] - base))
    return out


def fit_gate(table, features=FEATURES, ridge=RIDGE, leave_out=()) -> dict:
    """Ridge regression of the gain on the evidence (the intercept is not shrunk). Every kind weighs the same: its
    rows share one unit of weight, and its gains are divided by their root mean square, so that a kind where
    learning moves the score a lot does not set the gate for the kinds where it moves it a little."""
    table = [t for t in table if t[0] not in leave_out]
    counts, squares = {}, {}
    for kind, _, _, g in table:
        counts[kind] = counts.get(kind, 0) + 1
        squares[kind] = squares.get(kind, 0.0) + g * g
    scale = {kind: math.sqrt(squares[kind] / counts[kind]) or 1.0 for kind in counts}
    X = np.array([[1.0] + [float(e[f]) for f in features] for _, _, e, _ in table])
    y = np.array([g / scale[kind] for kind, _, _, g in table])
    w = np.array([1.0 / counts[kind] for kind, *_ in table])
    penalty = ridge * np.eye(X.shape[1]) * (w.sum() / len(w))
    penalty[0, 0] = 0.0
    coef = np.linalg.solve(X.T @ (w[:, None] * X) + penalty, X.T @ (w * y))
    return {"features": list(features), "learned": {"intercept": float(coef[0]), "coef": [float(c) for c in coef[1:]]},
            "both": None, "rows": len(table), "kinds": sorted(counts)}


def predict(gate: dict, evidence: dict) -> float:
    return float(gate["learned"]["intercept"] + sum(c * float(evidence[f]) for c, f in zip(gate["learned"]["coef"], gate["features"])))


def start_rule(pairs, leave_out=()) -> dict:
    """``pairs``: ``(kind, evidence, outcome at the incumbent's start, outcome at the expectation)`` per seed. The
    threshold on the evidence that gives the best mean outcome, every kind weighing the same; ``None`` (never start
    at the expectation) if no threshold is better than never."""
    pairs = [p for p in pairs if p[0] not in leave_out]
    kinds = sorted({p[0] for p in pairs})

    def value(threshold):
        per = {k: [] for k in kinds}
        for kind, e, at_p0, at_m in pairs:
            per[kind].append(at_m - at_p0 if (threshold is not None and e >= threshold) else 0.0)
        return float(np.mean([np.mean(per[k]) for k in kinds])) if kinds else 0.0

    scores = {t: value(t) for t in THRESHOLDS}
    best = max(THRESHOLDS, key=lambda t: (scores[t], t))                 # ties: the stricter threshold
    if not kinds or scores[best] <= 0.0:
        return {"threshold": None, "scores": {str(t): scores[t] for t in THRESHOLDS}}
    return {"threshold": best, "scores": {str(t): scores[t] for t in THRESHOLDS}}
