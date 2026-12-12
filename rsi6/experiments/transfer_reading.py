"""Read a frozen six-generation experiment with a single family of paired tests."""
import random

import numpy as np

from rsi6.experiments import paired


PANELS = ("A", "B")
FLOORS = {"forecasting": 1e-5, "regression": 1e-4}
CONTROLS = ("reset", "isolated", "reversed", "anchor", "uniform", "batch")
GENERATIONS = 6
EPSILON = 1e-12
SEED = 20261207
RESAMPLES = 20000


def _sign_flips(deltas):
    """One paired.sign_flip group per column, sharing the same seeded sign draws."""
    items, tests = deltas.shape
    threshold = np.abs(deltas.mean(axis=0)) - 1e-15
    counts = np.ones(tests, dtype=int)
    rng = random.Random(SEED)
    for start in range(0, RESAMPLES, 256):
        draws = min(256, RESAMPLES - start) * items
        uniform = np.fromiter((rng.random() for _ in range(draws)), dtype=float, count=draws)
        signs = np.where(uniform.reshape(-1, items) < 0.5, 1.0, -1.0)
        counts += np.count_nonzero(np.abs(signs @ deltas / items) >= threshold, axis=0)
    return counts / (RESAMPLES + 1)


def _compare(scores, prefix, comparisons):
    if set(scores) != {"full", *CONTROLS}:
        raise ValueError(f"{prefix} requires the full arm and all six controls")
    arms = {arm: np.asarray(rows, dtype=float) for arm, rows in scores.items()}
    full = arms["full"]
    if full.ndim != 2 or full.shape[0] != GENERATIONS + 1 or not full.shape[1]:
        raise ValueError(f"{prefix} requires G0 to G6 on a nonempty panel")
    for arm, values in arms.items():
        if (values.shape != full.shape or not np.isfinite(values).all()
                or np.any(values < 0) or np.any(values > 1)):
            raise ValueError(f"{prefix}/{arm} requires matched finite scores in [0, 1]")

    delta = {f"G{i}-G{i - 1}": full[i] - full[i - 1] for i in range(1, GENERATIONS + 1)}
    delta["endpoint"] = full[-1] - full[0]
    delta.update({arm: full[-1] - arms[arm][-1] for arm in CONTROLS})
    pvalues = _sign_flips(np.column_stack(list(delta.values())))
    rows = {}
    for (name, values), p in zip(delta.items(), pvalues):
        wins = int(np.count_nonzero(values > EPSILON))
        losses = int(np.count_nonzero(values < -EPSILON))
        row = dict(gain=float(values.mean()), wins=wins, ties=len(values) - wins - losses,
                   losses=losses, p=float(p))
        comparisons[f"{prefix}/{name}"] = rows[name] = row
    return dict(n=full.shape[1], means={arm: scores.mean(axis=1).tolist() for arm, scores in arms.items()},
                steps=[rows[f"G{i}-G{i - 1}"] for i in range(1, GENERATIONS + 1)],
                endpoint=rows["endpoint"], controls={arm: rows[arm] for arm in CONTROLS})


def _longest(transitions, key):
    length = longest = 0
    for row in transitions:
        length = length + 1 if row[key] else 0
        longest = max(longest, length)
    return longest


def reading(panels, previous):
    """Each row pairs the same ordered series or laws for every generation and arm."""
    if set(panels) != set(PANELS) or any(set(panel) != set(FLOORS) for panel in panels.values()):
        raise ValueError("both domains and both panels are required")
    if len(previous) != 8 or any(not 0 <= p <= 1 for p in previous.values()):
        raise ValueError("expected the eight original raw p-values")
    comparisons = {}
    records = {name: {d: _compare(panels[name][d], f"{name}/{d}", comparisons) for d in FLOORS}
               for name in PANELS}
    family = {name: row["p"] for name, row in comparisons.items()}
    family.update({f"previous/{name}": float(p) for name, p in previous.items()})
    family.update({f"untested/{i}": 1.0 for i in range(1, 5)})
    adjusted = paired.holm(family)
    for key, row in comparisons.items():
        row.update(adjusted[key])

    # Common transitions prevent combining unrelated streaks from the two panels.
    cells = [(domain, panel[domain]) for panel in records.values() for domain in FLOORS]
    transitions = []
    for i in range(GENERATIONS):
        steps = [(domain, record["steps"][i]) for domain, record in cells]
        positive = all(row["gain"] > EPSILON for _, row in steps)
        transitions.append(dict(generation=i + 1, joint_positive=positive,
                                joint_significant=positive and all(row["rejected"] for _, row in steps),
                                joint_practical=all(row["gain"] >= FLOORS[d] for d, row in steps)))
    ends = [record["endpoint"] for _, record in cells]
    improved = all(row["gain"] > EPSILON for row in ends)
    common = _longest(transitions, "joint_positive")
    significant = _longest(transitions, "joint_significant")
    practical = _longest(transitions, "joint_practical")
    return dict(descriptive_passed=improved and common >= 2,
                inferential_passed=improved and significant >= 2 and all(row["rejected"] for row in ends),
                practical_passed=improved and practical >= 2, longest_common_streak=common,
                longest_significant_streak=significant, longest_practical_streak=practical,
                transitions=transitions, panels=records, holm=adjusted,
                method=dict(test="two-sided paired sign flip by whole series or law",
                            seed=SEED, resamples=RESAMPLES, correction="Holm", alpha=0.05,
                            epsilon=EPSILON, practical_floors=FLOORS, family_size=len(family)))
