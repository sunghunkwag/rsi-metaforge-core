"""Append one loss-minimizing conditional action override per calibration cohort."""
from math import fsum, isfinite


def choose(policy, x):
    """Select one action using only the instance's observable features."""
    for rule in reversed(policy):
        feature = rule["feature"]
        if feature is None:
            return rule["action"]
        if rule["side"] == "<=" and x[feature] <= rule["threshold"]:
            return rule["action"]
        if rule["side"] == ">" and x[feature] > rule["threshold"]:
            return rule["action"]
    return 0


def _regions(rows):
    yield None, None, None, [True] * len(rows)
    for feature in range(4):
        column = [r["x"][feature] for r in rows]
        for cut in sorted(set(column)):
            left = [value <= cut for value in column]
            yield feature, "<=", cut, left
            yield feature, ">", cut, [not member for member in left]


def _update(parent, rows):
    for row in rows:
        if (len(row["x"]) != 4 or len(row["loss"]) != 5
                or not all(isfinite(v) for v in (*row["x"], *row["loss"]))):
            raise ValueError("each row requires four finite features and five finite action losses")
    incumbent = [r["loss"][choose(parent, r["x"])] for r in rows]
    best_loss, winner = fsum(incumbent), None
    # Compare complete loss vectors with accurate summation. Equal scores keep
    # the parent, then the first region and action in deterministic order.
    for feature, side, threshold, members in _regions(rows):
        if sum(members) < 4:
            continue
        for action in range(5):
            loss = fsum(row["loss"][action] if match else old
                        for row, match, old in zip(rows, members, incumbent))
            if loss < best_loss:
                best_loss = loss
                winner = dict(feature=feature, side=side, threshold=threshold, action=action)
    return list(parent) if winner is None else [*parent, winner]


def learn(rows):
    """Return G0 through G4, each fitted on a growing prefix of ordered rows."""
    rows = list(rows)
    if not rows or len(rows) % 4:
        raise ValueError("calibration rows must form four equal nonempty cohorts")
    cohort = len(rows) // 4
    policies = [[]]
    for end in range(cohort, len(rows) + 1, cohort):
        policies.append(_update(policies[-1], rows[:end]))
    return policies
