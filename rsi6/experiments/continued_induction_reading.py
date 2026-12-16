"""G4 through G12 on the original induction panels and a diagnostic guide fit."""
from collections.abc import Mapping
from numbers import Real

import numpy as np

from rsi6.experiments import induction_reading as initial, paired
from rsi6.experiments.optimizer_reading import _window


START, END = 4, 12
GENERATIONS = END - START
PANELS, PRIMARY = initial.PANELS, initial.DOMAINS
DOMAINS = (*PRIMARY, "guide")
ARMS, CONTROLS = initial.ARMS, initial.CONTROLS
PREVIOUS = 54


def _prior(prior):
    """Use raw probabilities, including all prior tests, to correct the expanded family."""
    steps = [f"G{g}-G{g-1}" for g in range(1, START+1)]
    expected = {f"{p}/{d}/{t}" for p in PANELS for d in PRIMARY for t in (*steps, *CONTROLS)}
    initial._require_keys(prior, expected, "prior comparisons")
    result = {}
    for key, row in prior.items():
        p = row.get("p") if isinstance(row, Mapping) else None
        if not isinstance(p, Real) or isinstance(p, bool) or not 0 <= p <= 1:
            raise ValueError("invalid prior p-value")
        result["prior/" + key] = float(p)
    return result


def _validate(table, domain, prefix):
    initial._require_keys(table, ARMS, prefix)
    arms = {}
    for arm in ARMS:
        values = np.asarray(table[arm])
        count = GENERATIONS + 1 if arm == "full" else 1
        if (values.ndim != 2 or values.shape[0] != count or not values.shape[1]
                or values.dtype.kind not in ("biuf" if domain == "proof" else "iuf")
                or not np.isfinite(values).all()):
            raise ValueError(f"{prefix}/{arm} needs {count} nonempty rows of finite numeric scores")
        if domain == "proof":
            if not np.all((values == 0) | (values == 1)):
                raise ValueError("proof decisions must be binary")
        else:
            lower = -1 if domain == "guide" else -2
            if np.any((values < lower) | (values > 0)):
                raise ValueError(f"expected {domain} scores in [{lower}, 0]")
        arms[arm] = values.astype(float)
    if len({v.shape[1] for v in arms.values()}) != 1:
        raise ValueError(f"{prefix} needs matched items across arms")
    # The frozen control uses G0, while the first full checkpoint is G4.
    return arms


def reading(scores, prior):
    """Pair within each panel by item position. Guide tests share Holm but never replace proofs."""
    raw = _prior(prior)
    initial._require_keys(scores, PANELS, "panels")
    data = {}
    for p in PANELS:
        initial._require_keys(scores[p], DOMAINS, p)
        for d in DOMAINS:
            data[p, d] = _validate(scores[p][d], d, f"{p}/{d}")

    tests, panels = {}, {p: {} for p in PANELS}
    for (p, d), arms in data.items():
        full = arms["full"]
        steps = []
        for i in range(1, GENERATIONS+1):
            g = START + i
            row = initial._compare(full[i], full[i-1], d)
            tests[f"{p}/{d}/G{g}-G{g-1}"] = row
            steps.append(row)
        controls = {}
        for arm in CONTROLS:
            controls[arm] = tests[f"{p}/{d}/{arm}"] = initial._compare(full[-1], arms[arm][0], d)
        panels[p][d] = dict(n=full.shape[1], means={a: v.mean(axis=1).tolist() for a, v in arms.items()},
                            steps=steps, controls=controls)

    raw.update({name: row["p"] for name, row in tests.items()})
    holm = paired.holm(raw)
    for name, row in tests.items():
        row.update(holm[name])
    cells = [panels[p][d] for p in PANELS for d in PRIMARY]
    transitions = [dict(generation=START+i+1, **initial._joint(c["steps"][i] for c in cells))
                   for i in range(GENERATIONS)]
    endpoints = {a: initial._joint(c["controls"][a] for c in cells) for a in CONTROLS}
    endpoint = initial._joint(c["controls"][a] for c in cells for a in CONTROLS)

    def streak(flag):
        length, window = _window(t[flag] for t in transitions)
        return length, [START + g for g in window] if window else None

    length, window = streak("joint_positive")
    significant, significant_window = streak("joint_significant")
    return dict(panels=panels, holm=holm, transitions=transitions, endpoints=endpoints, endpoint=endpoint,
                longest_common_streak=length, window=window, longest_significant_streak=significant,
                significant_window=significant_window,
                method=dict(proof="two-sided exact McNemar", classification="two-sided paired sign flip",
                            guide="two-sided paired sign flip", primary=list(PRIMARY),
                            seed=initial.SEED, resamples=initial.RESAMPLES, correction="Holm", alpha=.05,
                            epsilon=initial.EPSILON, previous=PREVIOUS, family_size=len(holm)))
