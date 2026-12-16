"""Paired results for the recursive induction diagnostic, separate from the Track A gate."""
from collections.abc import Mapping

import numpy as np

from rsi6.experiments import paired
from rsi6.experiments.optimizer_reading import _window


PANELS = ("A", "B")
DOMAINS = ("proof", "wine", "iris")
CONTROLS = ("frozen", "skills", "reset", "ordinary", "same_evidence")
ARMS = ("full", *CONTROLS)
GENERATIONS = 4
EPSILON = 1e-12
RESAMPLES = 20_000
SEED = 20261207


def _require_keys(table, keys, name):
    if not isinstance(table, Mapping) or set(table) != set(keys):
        raise ValueError(f"missing or unexpected keys in {name}")


def _validate(table, domain, prefix):
    _require_keys(table, ARMS, prefix)
    arms = {}
    for arm in ARMS:
        rows = np.asarray(table[arm])
        count = GENERATIONS + 1 if arm == "full" else 1
        if (rows.ndim != 2 or rows.shape[0] != count or not rows.shape[1]
                or rows.dtype.kind not in ("biuf" if domain == "proof" else "iuf")
                or not np.isfinite(rows).all()):
            raise ValueError(f"{prefix}/{arm} needs {count} nonempty rows of finite numeric scores")
        if domain == "proof":
            if not np.all((rows == 0) | (rows == 1)):
                raise ValueError("proof decisions must be binary")
        elif np.any((rows < -2) | (rows > 0)):
            raise ValueError("expected negative multiclass Brier scores in [-2, 0]")
        arms[arm] = rows.astype(float)
    founder = arms["full"][0]
    if any(rows.shape[1] != len(founder) for rows in arms.values()):
        raise ValueError(f"{prefix} needs the same items across arms")
    if not np.array_equal(founder, arms["frozen"][0]):
        raise ValueError(f"{prefix} frozen must match G0 item by item")
    return arms


def _compare(new, old, domain):
    delta = new - old
    if domain == "proof":
        test = paired.mcnemar(np.flatnonzero(new), np.flatnonzero(old), range(len(new)))
        wins, losses = test["gained"], test["lost"]
    else:
        test = paired.sign_flip({domain: delta}, resamples=RESAMPLES, seed=SEED)
        wins = int(np.count_nonzero(delta > EPSILON))
        losses = int(np.count_nonzero(delta < -EPSILON))
    return dict(gain=float(delta.mean()), wins=wins, losses=losses,
                ties=len(delta)-wins-losses, p=test["p"])


def _joint(rows):
    rows = list(rows)
    positive = all(row["gain"] > EPSILON for row in rows)
    return dict(joint_positive=positive,
                joint_significant=positive and all(row["rejected"] for row in rows))


def reading(scores):
    """Match by item position within each panel and domain. Larger scores are better."""
    _require_keys(scores, PANELS, "panels")
    data = {}
    for p in PANELS:
        _require_keys(scores[p], DOMAINS, p)
        for d in DOMAINS:
            data[p, d] = _validate(scores[p][d], d, f"{p}/{d}")

    tests = {}
    panels = {p: {} for p in PANELS}
    for (p, d), arms in data.items():
        full = arms["full"]
        steps = []
        for i in range(1, GENERATIONS+1):
            row = _compare(full[i], full[i-1], d)
            tests[f"{p}/{d}/G{i}-G{i-1}"] = row
            steps.append(row)
        controls = {}
        for arm in CONTROLS:
            controls[arm] = tests[f"{p}/{d}/{arm}"] = _compare(full[-1], arms[arm][0], d)
        panels[p][d] = dict(n=full.shape[1], means={a: v.mean(axis=1).tolist() for a, v in arms.items()},
                            steps=steps, controls=controls)

    holm = paired.holm({key: row["p"] for key, row in tests.items()})
    for key, row in tests.items():
        row.update(holm[key])
    cells = [panels[p][d] for p in PANELS for d in DOMAINS]
    transitions = [dict(generation=i+1, **_joint(c["steps"][i] for c in cells))
                   for i in range(GENERATIONS)]
    endpoints = {a: _joint(c["controls"][a] for c in cells) for a in CONTROLS}
    endpoint = _joint(c["controls"][a] for c in cells for a in CONTROLS)
    length, window = _window(t["joint_positive"] for t in transitions)
    significant, significant_window = _window(t["joint_significant"] for t in transitions)
    return dict(panels=panels, holm=holm, transitions=transitions, endpoints=endpoints, endpoint=endpoint,
                longest_common_streak=length, window=window, longest_significant_streak=significant,
                significant_window=significant_window,
                method=dict(proof="two-sided exact McNemar", classification="two-sided paired sign flip",
                            seed=SEED, resamples=RESAMPLES, correction="Holm", alpha=.05,
                            epsilon=EPSILON, family_size=len(holm)))
