"""From verified runs to the model of ``rsi6/selfexp/learner_se.py``.

A *verification run* is a run of the learner in which it was told where to start and what to
deploy (``START``, ``MODE``, ``SEARCH``), so that the run's outcome says whether a belief would
have been right. Every function here reads such runs as rows

    {"category", "seed", "untrained", "acquired", "report"}

and nothing else: no kind is named in this module, and no number in it was chosen by looking at
any kind.

``ends``: where learning ended. A kind is *verified* if, over its runs that started at the
incumbent's weights and deployed what was learned, the mean gain over the untrained answers is
positive with a t of at least ``T_MIN``. The end of a verified kind is the mean learned weight
of every descriptor whose mean is at least ``Z_MIN`` standard errors from the incumbent's
starting weight (the standard error floored at ``SE_FLOOR``): the weights that learning moved,
and where it left them. The weights it did not move are not in the end.

``gate``: whether to believe what was learned. Rows of runs that deployed what was learned, with
the evidence the learner had and the gain that followed; a ridge regression of the gain (in
units of the kind's root mean square gain) on the evidence, every kind weighing the same.
``start_rule``: the threshold on the first check's evidence above which starting at the end it
found paid, every kind weighing the same.
"""
from __future__ import annotations

import math

import numpy as np

T_MIN = 2.0
Z_MIN = 3.0
SE_FLOOR = 0.1
FEATURES = ("pooled", "held", "rounds")
RIDGE = 1.0
THRESHOLDS = (0.25, 0.5, 0.75, 1.0)          # an end is believed only on evidence in its favour


def by_kind(rows) -> dict:
    out = {}
    for row in rows:
        out.setdefault(row["category"], []).append(row)
    return out


def blank_learned(rows) -> list:
    """Runs of the blank learner: they started at the incumbent's weights, searched as the incumbent does, and
    deployed what was learned."""
    return [r for r in rows if r["report"].get("start") == "p0" and r["report"].get("decision") == "learned"
            and r["report"].get("mode") == [None, "learned", True] and "first_check" not in r["report"]]


def verified(rows) -> dict:
    """Per kind: the number of runs, the mean gain of deploying what was learned, its t, and whether it counts."""
    out = {}
    for kind, runs in by_kind(blank_learned(rows)).items():
        gain = np.array([r["acquired"] - r["untrained"] for r in runs])
        sd = float(gain.std(ddof=1)) if len(gain) > 1 else 0.0
        t = float(gain.mean() / (sd / math.sqrt(len(gain)))) if sd > 0 else (math.inf if gain.mean() > 0 else 0.0)
        out[kind] = {"runs": len(runs), "gain": float(gain.mean()), "t": t, "verified": bool(gain.mean() > 0 and t >= T_MIN)}
    return out


def ends(rows, leave_out=()) -> dict:
    """``{"kinds": verified(...), "ends": {kind: {name: weight}}, "order": [kind, ...]}`` from the rows of every kind
    that is not in ``leave_out``. The order is by the t of the kind's verification, the largest first. A kind whose
    learning moved no weight that far has no end."""
    rows = [r for r in rows if r["category"] not in leave_out]
    table, found = verified(rows), {}
    for kind, runs in by_kind(blank_learned(rows)).items():
        if not table[kind]["verified"]:
            continue
        end = {}
        for name in runs[0]["report"]["weights"]:
            w = np.array([r["report"]["weights"][name] for r in runs])
            se = max(float(w.std(ddof=1)) / math.sqrt(len(w)), SE_FLOOR) if len(w) > 1 else math.inf
            if abs(float(w.mean()) - float(runs[0]["report"]["start_weights"][name])) / se >= Z_MIN:
                end[name] = round(float(w.mean()), 4)
        if end:
            found[kind] = end
    order = sorted(found, key=lambda k: (-table[k]["t"], k))
    return {"kinds": table, "ends": found, "order": order}


# ---- the gates ------------------------------------------------------------------------------------
def gate_rows(rows, start_outcome=None) -> list:
    """``(kind, seed, evidence, gain)`` of the runs that deployed what was learned and had evidence. The gain is over
    the answers of the start: the untrained answers for a run that started at the incumbent's weights, and for a run
    that started at an end the outcome of the run that deployed that end (``start_outcome[(kind, seed)]``)."""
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
            "rows": len(table), "kinds": sorted(counts)}


def predict(gate: dict, evidence: dict) -> float:
    return float(gate["learned"]["intercept"] + sum(c * float(evidence[f]) for c, f in zip(gate["learned"]["coef"], gate["features"])))


def start_rule(pairs, leave_out=()) -> dict:
    """``pairs``: ``(kind, evidence, outcome at the incumbent's start, outcome at the end)`` per seed. The threshold
    on the evidence that gives the best mean outcome, every kind weighing the same; ``None`` (never start at an end)
    if no threshold is better than never."""
    pairs = [p for p in pairs if p[0] not in leave_out]
    kinds = sorted({p[0] for p in pairs})

    def value(threshold):
        per = {k: [] for k in kinds}
        for kind, e, at_p0, at_m in pairs:
            per[kind].append(at_m - at_p0 if e >= threshold else 0.0)
        return float(np.mean([np.mean(per[k]) for k in kinds])) if kinds else 0.0

    scores = {t: value(t) for t in THRESHOLDS}
    best = max(THRESHOLDS, key=lambda t: (scores[t], t))                 # ties: the stricter threshold
    return {"threshold": best if kinds and scores[best] > 0.0 else None, "scores": {str(t): scores[t] for t in THRESHOLDS}}
