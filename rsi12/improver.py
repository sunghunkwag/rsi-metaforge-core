"""The improver: a mind that explores, and the settings by which it explores and learns. It changes both.

One *try* of an improver is one change of the whole system: it draws settings near its own, explores with its own mind, makes a new mind out of what was known and what was found, and
examines that mind on a panel. The try with the best mind is kept; its mind explores from now on. Of the settings, the mean of the best quarter of the tries is kept. So what an
improver leaves is a mind and the next improver.
"""
from __future__ import annotations

import numpy as np

from rsi12 import chain, learn

# name: (value at birth, scale on which it is changed). They were first guesses, but for those that were compared on the open world (results/development)
BIRTH = {"least": 0.003, "most": 24, "near_size": 0.35, "wait": 2, "good": 0.45, "plain": 0.95, "doubt": 1.0, "heavy": 3.0, "near": 20.0, "own": 12, "retire": 120, "patience": 10.0,
         "doing": 30.0, "menu": 10.0, "sentences": 1500, "purse": 4e5, "noise": 1.0, "curious": 0.2, "parts": 4, "small": 0.0}
SHARES = ("near_size", "good", "plain", "curious")               # between 0 and 1: changed on the scale of the odds; ``small`` as it is; the others on the scale of the logarithm
WHOLE = {"most": (4, 60), "wait": (0, 12), "own": (2, 200), "retire": (20, 2000), "sentences": (100, 4000), "parts": (1, 8)}
LEARN = tuple(learn.SETTINGS)
STEP = 0.5


def _to(k: str, v: float) -> float:
    if k == "small":
        return float(v)
    return float(np.log(v / (1 - v))) if k in SHARES else float(np.log(v + (0.5 if k == "wait" else 0.0)))


def _from(k: str, z: float) -> float:
    if k == "small":
        return float(z)
    return float(1 / (1 + np.exp(-z))) if k in SHARES else float(max(0.0, np.exp(z) - (0.5 if k == "wait" else 0.0)))


def draw(settings: dict, seed: int, step: float = STEP) -> dict:
    """Settings near these."""
    rng = np.random.default_rng([31, seed])
    return {k: _from(k, _to(k, v) + step * float(rng.standard_normal())) for k, v in settings.items()}


def mean(many: list) -> dict:
    return {k: _from(k, float(np.mean([_to(k, s[k]) for s in many]))) for k in many[0]}


def use(settings: dict) -> tuple:
    """For exploring, and for learning: whole numbers where they have to be."""
    s = {k: (int(np.clip(round(v), *WHOLE[k])) if k in WHOLE else v) for k, v in settings.items()}
    return {k: v for k, v in s.items() if k not in LEARN}, {k: v for k, v in s.items() if k in LEARN}


class Improver:
    def __init__(self, mind=None, settings: dict | None = None):
        self.mind, self.settings = mind or learn.Mind(), dict(settings or BIRTH)


def keep(tries: list) -> tuple:
    """The best try, and the settings that the next improver has."""
    order = sorted(tries, key=lambda r: (-r["area"], r["seed"]))
    return order[0], mean([r["settings"] for r in order[:max(1, len(order) // 4)]])
