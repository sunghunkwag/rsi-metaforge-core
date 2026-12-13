"""Paired evaluation of the acquisition rule on two panels and two domains."""
from numbers import Real

import numpy as np

from rsi6.experiments import paired, transfer_reading
from rsi6.experiments.transfer_reading import EPSILON, FLOORS, GENERATIONS, PANELS


ARMS = ("full", "isolated", "reset", "reversed", "batch", "fixed", "shared")
CONTROLS = tuple(arm for arm in ARMS if arm not in ("full", "fixed"))
PREVIOUS = 116


def _validate(scores, prefix):
    if set(scores) != set(ARMS):
        raise ValueError(f"{prefix} requires all seven arms")
    arms = {arm: np.asarray(scores[arm], dtype=float) for arm in ARMS}
    full = arms["full"]
    if full.ndim != 2 or full.shape[0] != GENERATIONS + 1 or full.shape[1] < 2:
        raise ValueError(f"{prefix} requires G0 to G6 and at least two items for leave-one-out")
    for arm, values in arms.items():
        if (values.shape != full.shape or not np.isfinite(values).all()
                or np.any(values < 0) or np.any(values > 1)):
            raise ValueError(f"{prefix}/{arm} requires matched finite scores in [0, 1]")
    if not np.all(arms["fixed"] == full[0]):
        raise ValueError(f"{prefix}/fixed must equal full G0 item by item at every generation")
    return arms


def _compare(arms, prefix, comparisons):
    full = arms["full"]
    deltas = {f"G{i}-G{i - 1}": full[i] - full[i - 1] for i in range(1, GENERATIONS + 1)}
    # Fixed and G0 are identical, so their comparison occupies one family slot.
    deltas["endpoint"] = full[-1] - full[0]
    deltas.update({arm: full[-1] - arms[arm][-1] for arm in CONTROLS})
    pvalues = transfer_reading._sign_flips(np.column_stack(list(deltas.values())))
    rows = {}
    for (name, values), p in zip(deltas.items(), pvalues):
        wins = int(np.count_nonzero(values > EPSILON))
        losses = int(np.count_nonzero(values < -EPSILON))
        leave_one_out = (values.sum() - values) / (len(values) - 1)
        row = dict(gain=float(values.mean()), wins=wins, ties=len(values) - wins - losses,
                   losses=losses, p=float(p), loo_min=float(leave_one_out.min()),
                   loo_max=float(leave_one_out.max()))
        comparisons[f"{prefix}/{name}"] = rows[name] = row
    return dict(n=full.shape[1], means={arm: values.mean(axis=1).tolist() for arm, values in arms.items()},
                steps=[rows[f"G{i}-G{i - 1}"] for i in range(1, GENERATIONS + 1)],
                endpoint=rows["endpoint"], controls={arm: rows[arm] for arm in CONTROLS})


def _joint(rows):
    """Require every panel and domain to clear a threshold on the same comparison."""
    positive = all(row["gain"] > EPSILON for _, row in rows)
    practical = all(row["gain"] >= FLOORS[domain] for domain, row in rows)
    significant = positive and all(row["rejected"] for _, row in rows)
    return dict(joint_positive=positive, joint_practical=practical, joint_significant=significant,
                joint_practical_significant=practical and significant,
                joint_loo_positive=all(row["loo_min"] > EPSILON for _, row in rows))


def reading(scores, previous_p):
    """Pair scores in the same item order across all arms and generations within a cell.

    Each column represents a whole series or law. Leave-one-out ranges describe the
    sensitivity of mean gains. They do not add hypothesis tests to the Holm family.
    """
    if set(scores) != set(PANELS) or any(set(panel) != set(FLOORS) for panel in scores.values()):
        raise ValueError("both domains and both panels are required")
    if (len(previous_p) != PREVIOUS
            or any(not isinstance(label, str) or not isinstance(p, Real) or not 0 <= p <= 1
                   for label, p in previous_p.items())):
        raise ValueError(f"expected {PREVIOUS} labelled prior raw p-values in [0, 1]")
    arms = {(panel, d): _validate(scores[panel][d], f"{panel}/{d}") for panel in PANELS for d in FLOORS}
    comparisons = {}
    records = {panel: {d: _compare(arms[panel, d], f"{panel}/{d}", comparisons) for d in FLOORS}
               for panel in PANELS}
    family = {label: row["p"] for label, row in comparisons.items()}
    family.update({f"previous/{label}": float(p) for label, p in previous_p.items()})
    adjusted = paired.holm(family)
    for label, row in comparisons.items():
        row.update(adjusted[label])

    cells = [(domain, panel[domain]) for panel in records.values() for domain in FLOORS]
    transitions = [dict(generation=i + 1, **_joint([(d, cell["steps"][i]) for d, cell in cells]))
                   for i in range(GENERATIONS)]
    endpoint = _joint([(d, cell["endpoint"]) for d, cell in cells])
    controls = {arm: _joint([(d, cell["controls"][arm]) for d, cell in cells]) for arm in CONTROLS}
    result = dict(transitions=transitions, endpoint=endpoint, controls=controls, panels=records,
                  holm=adjusted, method=dict(test="two-sided paired sign flip by whole series or law",
                                             seed=transfer_reading.SEED, resamples=transfer_reading.RESAMPLES,
                                             correction="Holm", alpha=0.05, epsilon=EPSILON,
                                             practical_floors=FLOORS.copy(), family_size=len(family)))
    for key, streak, gate in (
        ("joint_positive", "common", "descriptive"),
        ("joint_practical", "practical", "practical"),
        ("joint_significant", "significant", "inferential"),
        ("joint_practical_significant", "practical_significant", "practical_inferential"),
        ("joint_loo_positive", "loo", "loo"),
    ):
        length = transfer_reading._longest(transitions, key)
        result[f"longest_{streak}_streak"] = length
        result[f"{gate}_passed"] = endpoint[key] and length >= 2
    for gate, arm in (("recurrence", "batch"), ("transfer", "isolated")):
        result[f"{gate}_positive"] = controls[arm]["joint_positive"]
        result[f"{gate}_passed"] = controls[arm]["joint_significant"]
    return result
