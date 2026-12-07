"""How the first design's acquisition spends its budget, replayed without running it.

The first design (``rsi6/learner/learner.py``) learns an assignment policy by rounds of a
population search: in each round ``model.pop`` candidate policies are constructed on
``model.batch`` training problems drawn from the problems it fits on, until the counted budget
left (less a reserve for the held-back check) no longer covers a round. How many rounds a version
gets on a category therefore follows from the version and from the sizes of the training problems
alone, and the records of the single-field scans show that it decides much of what is learned
(``results/dev_landscape_20261122/README.md``, section 3).

``simulate`` replays that accounting: the split into fit and held-back problems, the reserve, the
learner's own estimate of a round's cost (``Learner._cost``) for its stopping rule, and the units a
construction is actually charged (``AssignProblem.candidates`` and ``assign``). It draws the
random parts (the split, the batches) many times and returns the distribution of the number of
rounds. Nothing is constructed and no unit of any meter is spent: it reads sizes only.

A training problem is described by its *shape*: ``(n_vars, n_opts, ordered, construction_units)``.
"""
from __future__ import annotations

import numpy as np

TRAIN = 40.0               # the training budget of the registrations, per construction unit of the problems


def shape_of(problem) -> tuple:
    """The shape of an assignment problem or of its view."""
    return (int(problem.n_vars), int(problem.n_opts), bool(problem.ordered), float(problem.construction_units()))


def cost(shape: tuple, shortlist: int) -> float:
    """The learner's own estimate of one construction (``Learner._cost``)."""
    n_vars, n_opts, ordered, _ = shape
    factor = shortlist if not ordered else 1
    return float(factor * n_vars * n_opts + n_vars + 1)


def charge(shape: tuple, shortlist: int) -> float:
    """The units one construction is charged: one for the start, one per assignment, and the options of
    every variable looked at per step (at most ``shortlist`` of the variables still open, all of them once
    fewer are open; one where the variables are taken in order)."""
    n_vars, n_opts, ordered, _ = shape
    if ordered:
        looked = n_vars
    else:
        s = max(1, int(shortlist))
        looked = s * n_vars - s * (s - 1) // 2 if n_vars >= s else n_vars * (n_vars + 1) // 2
    return float(1 + n_vars + n_opts * looked)


def simulate(version: dict, shapes, draws: int = 200, seed: int = 0, train: float = TRAIN) -> dict:
    """The rounds of learning ``version`` gets on training problems of these shapes, over ``draws``
    replays of the random split and batches.

    Returns ``rounds`` (mean), ``zero`` (share of replays with no round at all), ``q10``/``q50``/``q90``
    of the rounds, ``samples`` (mean number of candidate policies constructed), ``share`` (mean
    share of the budget spent in rounds) and ``steps`` (mean number of construction steps taken in
    rounds: what the computing time of acquiring grows with, beside the units)."""
    shapes = [tuple(s) for s in shapes]
    n = len(shapes)
    if n == 0:
        raise ValueError("no training problems")
    s = int(version["shortlist"])
    pop = int(version["model.pop"])
    tried = pop if version["model.variant"] == "cem" else 2 * max(1, pop // 2)
    costs = np.array([cost(x, s) for x in shapes])
    charges = np.array([charge(x, s) for x in shapes])
    limit = train * float(sum(x[3] for x in shapes))
    rng = np.random.default_rng(seed)
    n_vars = np.array([float(x[0]) for x in shapes])
    rounds = np.zeros(draws)
    spent = np.zeros(draws)
    steps = np.zeros(draws)
    for k in range(draws):
        order = rng.permutation(n)
        n_check = min(max(1, int(round(float(version["assess.holdback"]) * n))), n - 1) if n > 1 else 0
        check, fit = order[:n_check], order[n_check:]
        reserve = 3.0 * float(costs[check].sum())
        batch = min(int(version["model.batch"]), len(fit))
        used, r, walked = 0.0, 0, 0.0
        while len(fit) > 0 and batch > 0:
            chosen = fit[rng.choice(len(fit), size=batch, replace=False)]
            need = pop * float(costs[chosen].sum())            # the learner's stopping rule
            if (limit - used) - reserve < need or (limit - used) < tried * float(costs[chosen].sum()):
                break
            used += tried * float(charges[chosen].sum())
            walked += tried * float(n_vars[chosen].sum())
            r += 1
        rounds[k], spent[k], steps[k] = r, used / limit, walked
    return {"rounds": float(rounds.mean()), "zero": float((rounds == 0).mean()),
            "q10": float(np.quantile(rounds, 0.1)), "q50": float(np.quantile(rounds, 0.5)),
            "q90": float(np.quantile(rounds, 0.9)), "samples": float((rounds * tried).mean()),
            "share": float(spent.mean()), "steps": float(steps.mean())}
