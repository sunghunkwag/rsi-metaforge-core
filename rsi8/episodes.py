"""Level-1 episodes: one small job of improving a solver rule, and how well an improver did it.

An episode fixes everything but the improver: the solver rule to start from, the families, the
problems of every generation of the search, the search's random numbers and the problems the
product is scored on. Two improvers given the same episode differ in what they did with it and in
nothing else, so their products are compared as a pair (``versus``). Comparing products with each
other, not each with the episode's start, keeps the measure sensitive at every level: against a
blank start any competent product looks equally good.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from rsi7 import engine as E
from rsi7.loop import stream

TRAIN = E.TRAIN_FAMILIES                                   # a level-2 search sees episodes on these only
DEV = E.DEV_FAMILIES                                       # the second tier of the gate; development
SEALED = tuple(f for f in E.SEALED_ANALYTIC if f != 23)    # registered readings only (without Weierstrass: its cost)


@dataclass(frozen=True)
class Size:
    """The size of a level-1 episode (88 runs of a candidate solver on 6 problems a generation)."""
    n: int = 10            # candidates a generation
    t: int = 8             # generations
    fams: int = 3          # families of an episode
    per: int = 2           # problems of each family in a generation's batch
    val: int = 10          # problems of each family the product is scored on
    sigma0: float = 0.2    # the search's starting step in the rule's parameters
    dims: tuple = (2, 3, 5, 8, 10, 16, 24, 32)   # dimensions the problems are drawn from


@dataclass
class Episode:
    seed: int
    start: np.ndarray      # the solver rule to improve
    families: tuple
    batches: list          # the problems of every generation of the search
    val: E.Tasks           # the problems the product is scored on


def start_rule(seed: int) -> np.ndarray:
    """A solver rule to improve: half of the time a blank rule, otherwise a rule between the
    designed rule and a blank one (the designed rule's share drawn from 0.5 to 1), so that an
    improver meets rules of every level."""
    rng = np.random.default_rng([20261222, 11, int(seed)])
    blank = E.theta_blank(int(rng.integers(1, 2**31 - 1)))
    if rng.random() < 0.5:
        return blank
    share = rng.uniform(0.5, 1.0)
    return share * E.theta_init(0) + (1.0 - share) * blank


def draw_episode(seed: int, pool, size: Size) -> Episode:
    rng = np.random.default_rng([20261222, 13, int(seed)])
    k = min(size.fams, len(pool))
    fams = tuple(sorted(int(f) for f in rng.choice(np.array(pool), size=k, replace=False)))
    batches = [E.draw_tasks(stream(seed, 1, g), fams, size.per, dims=size.dims) for g in range(size.t)]
    val = E.draw_tasks(stream(seed, 2), fams, size.val, dims=size.dims)
    return Episode(int(seed), start_rule(seed), fams, batches, val)


def product(improver: E.Rule, ep: Episode, size: Size):
    """The improver searches for a better solver from the episode's start. Returns the solver it
    hands on and that solver's scores on the episode's scoring problems (log10 of the remaining
    gap, lower is better)."""
    child, _ = E.meta_step(improver, ep.start, lambda g: ep.batches[g], size.n, size.t, size.sigma0,
                           seed=stream(ep.seed, 3))
    return child, E.eval_batch(E.LEARNED, child[None, :], ep.val)[0]


def versus(a: np.ndarray, b: np.ndarray, ep: Episode) -> float:
    """One improver's product against another's on the same episode: the mean over the scoring
    problems of the difference of scores in units of the family's scale, squashed (the form of
    RSI-7's objective). Negative: the first product is better; 0: no difference; bounds -1 and 1."""
    return float(np.tanh((a - b) / E.task_scale(ep.val)).mean())


def start_scores(ep: Episode) -> np.ndarray:
    """The scores of the episode's starting solver itself (the product of an improver that does nothing)."""
    return E.eval_batch(E.LEARNED, ep.start[None, :], ep.val)[0]


def install_sealed_scale() -> dict:
    """The sealed families' scales, by the calibration formula of RSI-7 (the median distance of two
    hand-written rules on 400 problems of each family) and on the very problems RSI-7's improver
    test used, so that the two tests share their unit. Registered readings call this once; nothing
    else touches the sealed families."""
    scale = E.scale_from_hand_rules(E.draw_tasks(stream(73, 0, 9), SEALED, 400))
    E.FAMILY_SCALE.update(scale)
    return scale
