"""Readings of the held-out panels (the output of ``heldout.py``).

Every comparison is paired: two rules on the same problem instance and seed.

* Analytic families: the difference of the two rules' scores (log10 of the remaining gap), in
  units of the family's scale and squashed, as everywhere in RSI-7. The scale of a sealed family
  is the calibration formula applied to the hand-written rules' scores on these very problems
  (the median of |separable CMA-ES - SNES|); it uses no learned rule.
* Categories of ``kinds.py``: a rule's quality on an instance is the share of the achievable
  improvement it reached, ``(start - report) / (start - best)``, where ``best`` is the best report
  any rule of the file reached on that instance; clipped to [-1, 1].

``advantage(a, b)`` is positive where rule ``a`` is better. The test is the sign-flip test of
``rsi7/stats.py``: signs flipped per instance, the statistic the mean over kinds of the mean over
the kind's categories.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .. import engine as E
from ..stats import sign_flip


def load(*paths) -> dict:
    """Merge the parts written by ``heldout.py --part k --parts n``."""
    out = None
    for p in paths:
        d = json.loads(Path(p).read_text())
        if out is None:
            out = d
        else:
            out["categories"].update(d["categories"])
            if d.get("analytic"):
                out["analytic"], out["analytic_tasks"] = d["analytic"], d["analytic_tasks"]
            for k, v in d["cpu"].items():
                out["cpu"][k] = out["cpu"].get(k, 0.0) + v
    return out


def quality(data: dict) -> dict:
    """quality[category][rule] = array over instances, in [-1, 1]."""
    out = {}
    for cat, rec in data["categories"].items():
        start = np.array(rec["start"], dtype=np.float64)
        rep = {r: np.array(v, dtype=np.float64) for r, v in rec["report"].items()}
        finite = np.stack([np.where(np.isfinite(v), v, np.inf) for v in rep.values()])
        best = np.minimum(finite.min(axis=0), start)
        denom = np.maximum(start - best, 1e-12)
        out[cat] = {r: np.clip((start - np.where(np.isfinite(v), v, np.inf)) / denom, -1.0, 1.0) for r, v in rep.items()}
    return out


def analytic_scale(data: dict) -> dict:
    fam = np.array(data["analytic_tasks"]["fam"])
    a, b = np.array(data["analytic"]["hand:sepcma"]), np.array(data["analytic"]["hand:snes"])
    return {int(f): max(0.05, float(np.median(np.abs(a[fam == f] - b[fam == f])))) for f in sorted(set(fam.tolist()))}


def advantage(data: dict, a: str, b: str) -> dict:
    """Paired advantages of rule ``a`` over rule ``b``: {group: array}, with each group's kind."""
    groups, kinds = {}, {}
    if data.get("analytic"):
        fam = np.array(data["analytic_tasks"]["fam"])
        scale = analytic_scale(data)
        sa, sb = np.array(data["analytic"][a]), np.array(data["analytic"][b])
        for f in sorted(set(fam.tolist())):
            m = fam == f
            groups[E.FAMILY_NAMES[int(f)]] = -np.tanh((sa[m] - sb[m]) / scale[int(f)])
            kinds[E.FAMILY_NAMES[int(f)]] = "analytic"
    q = quality(data)
    for cat, rec in data["categories"].items():
        groups[cat] = q[cat][a] - q[cat][b]
        kinds[cat] = rec["kind"]
    return {"groups": groups, "kinds": kinds}


def compare(data: dict, a: str, b: str, resamples: int = 20000) -> dict:
    adv = advantage(data, a, b)
    kinds = sorted(set(adv["kinds"].values()))
    count = {k: sum(1 for g in adv["kinds"].values() if g == k) for k in kinds}
    weights = {g: 1.0 / (len(kinds) * count[adv["kinds"][g]]) for g in adv["groups"]}
    test = sign_flip(adv["groups"], resamples=resamples, weights=weights)
    by_kind = {k: float(np.mean([adv["groups"][g].mean() for g in adv["groups"] if adv["kinds"][g] == k])) for k in kinds}
    wins = {k: [int(sum((adv["groups"][g] > 0).sum() for g in adv["groups"] if adv["kinds"][g] == k)),
                int(sum((adv["groups"][g] < 0).sum() for g in adv["groups"] if adv["kinds"][g] == k))] for k in kinds}
    return {"a": a, "b": b, "advantage": test["mean"], "p": test["p"], "n": test["n"], "by_kind": by_kind,
            "wins_losses_by_kind": wins,
            "by_group": {g: float(v.mean()) for g, v in adv["groups"].items()}}


def table(data: dict) -> dict:
    """Per rule: the mean analytic score and, per kind, the mean quality over categories."""
    q = quality(data)
    out = {}
    for r in data["rules"]:
        row = {}
        if data.get("analytic"):
            row["analytic_score"] = float(np.mean(data["analytic"][r]))
        for kind in sorted(set(rec["kind"] for rec in data["categories"].values())):
            cats = [c for c, rec in data["categories"].items() if rec["kind"] == kind]
            row[kind] = float(np.mean([q[c][r].mean() for c in cats]))
        out[r] = row
    return out
