"""Paired trajectories and endpoint controls for the cold optimizer probes."""
from itertools import combinations
from numbers import Real

import numpy as np

from rsi6.experiments import paired, transfer_reading
from rsi6.experiments.transfer_reading import EPSILON, PANELS


GENERATIONS = 8
PRIMARY = ("digits", "chess", "bound")
DOMAINS = (*PRIMARY, "feasible")
ARMS = ("recursive", "ordinary", "linear", "reset", "frozen", "skills", "accelerated", "reverse")
CONTROLS = tuple(a for a in ARMS if a not in ("recursive", "frozen"))
PREVIOUS = 356


def _validate(scores, prefix):
    if set(scores) != set(ARMS):
        raise ValueError(f"{prefix} requires all eight arms")
    arms = {arm: np.asarray(scores[arm], dtype=float) for arm in ARMS}
    recursive = arms["recursive"]
    if recursive.ndim != 2 or recursive.shape[0] != GENERATIONS + 1 or not recursive.shape[1]:
        raise ValueError(f"{prefix} requires G0 through G8 on a nonempty panel")
    for arm, values in arms.items():
        if values.shape != recursive.shape or not np.isfinite(values).all():
            raise ValueError(f"{prefix}/{arm} requires matched finite item scores")
    if not np.all(arms["frozen"] == recursive[0]):
        raise ValueError(f"{prefix}/frozen must reproduce recursive G0 item by item throughout")
    return arms


def _compare(arms, prefix, tests):
    recursive = arms["recursive"]
    differences = {f"G{i}-G{i-1}": recursive[i] - recursive[i-1] for i in range(1, GENERATIONS + 1)}
    # The endpoint comparison already covers the frozen control.
    differences["endpoint"] = recursive[-1] - recursive[0]
    differences.update({a: recursive[-1] - arms[a][-1] for a in CONTROLS})
    pvalues = transfer_reading._sign_flips(np.column_stack(list(differences.values())))
    rows = {}
    for (key, values), p in zip(differences.items(), pvalues):
        wins = int(np.count_nonzero(values > EPSILON))
        losses = int(np.count_nonzero(values < -EPSILON))
        tests[f"{prefix}/{key}"] = rows[key] = dict(gain=float(values.mean()), wins=wins,
                                                   losses=losses, ties=len(values) - wins - losses,
                                                   p=float(p))
    return dict(n=recursive.shape[1], means={a: v.mean(axis=1).tolist() for a, v in arms.items()},
                steps=[rows[f"G{i}-G{i-1}"] for i in range(1, GENERATIONS + 1)],
                endpoint=rows["endpoint"], controls={a: rows[a] for a in CONTROLS})


def _window(flags):
    """Return generation endpoints of the earliest longest run of successful transitions."""
    start = length = best = 0
    for end, flag in enumerate(flags, 1):
        length = length + 1 if flag else 0
        if length > best:
            start, best = end - length, length
    return best, [start, start + best] if best else None


def _group(panels, domains):
    # Intersect a fixed set of domains and panels before looking for a streak.
    cells = [panels[p][d] for p in PANELS for d in domains]

    def joint(rows):
        positive = all(r["gain"] > EPSILON for r in rows)
        return positive, positive and all(r["rejected"] for r in rows)

    steps = [joint([c["steps"][i] for c in cells]) for i in range(GENERATIONS)]
    length, window = _window(step[0] for step in steps)
    significant, significant_window = _window(step[1] for step in steps)
    ends, ends_significant = joint([c["endpoint"] for c in cells])
    advantage, evidence = joint([c["controls"]["ordinary"] for c in cells])
    return dict(domains=list(domains), endpoints_positive=ends, endpoints_significant=ends_significant,
                transitions=[dict(generation=i, joint_positive=a, joint_significant=b)
                             for i, (a, b) in enumerate(steps, 1)],
                longest_common_streak=length, window=window,
                longest_significant_streak=significant, significant_window=significant_window,
                descriptive_passed=ends and length >= 2, inferential_passed=ends_significant and significant >= 2,
                self_update_positive=advantage, self_update_passed=evidence)


def reading(scores, prior):
    """Pair items within each cell. Both panels must pass on the same transitions.

    Tests compare whole query examples or whole allocation instances. The
    feasible packing diagnostic shares instances with the dual bound and
    cannot serve as a fourth primary transfer domain. A gain over G0 and a
    gain over the ordinary meta-learner answer separate questions.
    """
    if set(scores) != set(PANELS) or any(set(row) != set(DOMAINS) for row in scores.values()):
        raise ValueError("both panels and all four measurements are required")
    if (len(prior) != PREVIOUS or any(
            not isinstance(k, str) or not isinstance(row, dict) or not isinstance(row.get("p"), Real)
            or not 0 <= row["p"] <= 1 for k, row in prior.items())):
        raise ValueError("expected 356 earlier Holm records with finite raw p-values in [0, 1]")
    arms = {(p, d): _validate(scores[p][d], f"{p}/{d}") for p in PANELS for d in DOMAINS}
    if any(arms[p, "bound"]["recursive"].shape != arms[p, "feasible"]["recursive"].shape for p in PANELS):
        raise ValueError("dual and feasible measurements must use the same instances")
    tests = {}
    panels = {p: {d: _compare(arms[p, d], f"{p}/{d}", tests) for d in DOMAINS} for p in PANELS}
    family = {"prior/" + label: float(row["p"]) for label, row in prior.items()}
    family.update({label: row["p"] for label, row in tests.items()})
    adjusted = paired.holm(family)
    for label, row in tests.items():
        row.update(adjusted[label])

    singles = {d: _group(panels, (d,)) for d in DOMAINS}
    pairs = {"+".join(ds): _group(panels, ds) for ds in combinations(PRIMARY, 2)}
    overall = _group(panels, PRIMARY)
    return dict(panels=panels, domains=singles, pairs=pairs, all_primary=overall,
                longest_common_streak=overall["longest_common_streak"],
                longest_pair_streak=max(pair["longest_common_streak"] for pair in pairs.values()),
                two_domain_passed=any(pair["descriptive_passed"] for pair in pairs.values()),
                two_domain_significant=any(pair["inferential_passed"] for pair in pairs.values()),
                self_update_positive=overall["self_update_positive"],
                self_update_passed=overall["self_update_passed"], holm=adjusted,
                method=dict(test="two-sided paired sign flip per query example or allocation instance",
                            seed=transfer_reading.SEED, resamples=transfer_reading.RESAMPLES,
                            correction="Holm", alpha=0.05, epsilon=EPSILON,
                            family_size=len(family), previous=PREVIOUS))
