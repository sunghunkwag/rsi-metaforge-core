"""Select fixed-budget restart schedules from deterministic proof-search traces."""
from itertools import permutations

from rsi6.kernel.problem import Meter
from rsi6.learner.shape_filter import ShapeFilteredProver


BUDGET = 3000


def _checked_schedule(schedule, available):
    schedule = tuple(schedule)
    if len(schedule) not in (1, 2):
        raise ValueError("expected one or two search slices")
    arms = set()
    for arm, cap in schedule:
        if arm not in available or arm in arms:
            raise ValueError(f"unknown or repeated portfolio arm: {arm}")
        if type(cap) is not int or cap <= 0:
            raise ValueError("slice budgets must be positive integers")
        arms.add(arm)
    if sum(cap for _, cap in schedule) != BUDGET:
        raise ValueError("slice budgets must sum to 3,000")
    return schedule


def outcome(trace, schedule):
    """Return the first reachable proof and total performed units across slices."""
    used = 0
    for arm, cap in _checked_schedule(schedule, trace):
        attempt = trace[arm]
        used += min(attempt["units"], cap)
        if attempt["proof"] is not None and attempt["units"] <= cap:
            return attempt["proof"], used
    return None, used


def prove(db, library, label, models, schedule):
    """Run bounded searches in order and return the first kernel-checked proof."""
    used = 0
    for arm, cap in _checked_schedule(schedule, models):
        meter = Meter(cap)
        prover = ShapeFilteredProver(db, library, models[arm], record=False)
        proof = prover.prove(label, meter)
        used += min(cap, meter.used)
        if proof is not None:
            if not db.verify(label, proof):
                raise ValueError(f"kernel rejected {label}")
            return proof, used
    return None, used


def _schedules(generation):
    arms = [f"G{i}" for i in range(generation + 1)]
    for arm in arms:
        yield ((arm, BUDGET),)
    for first, second in permutations(arms, 2):
        for cap in range(500, BUDGET, 500):
            yield ((first, cap), (second, BUDGET - cap))


def _score(rows, schedule):
    solved = set()
    used = 0
    for index, row in enumerate(rows):
        proof, units = outcome(row, schedule)
        used += units
        if proof is not None:
            solved.add(index)
    return solved, (len(solved), -used)


def fit_schedule(rows, parent_schedule, generation):
    """Keep all parent successes, then maximize successes and minimize units."""
    parent = tuple((arm, cap) for arm, cap in parent_schedule)
    rows = list(rows)
    if not rows:
        return parent
    required, best_score = _score(rows, parent)
    best = parent
    for candidate in _schedules(generation):
        solved, score = _score(rows, candidate)
        if required <= solved and score > best_score:
            best, best_score = candidate, score
    return best
