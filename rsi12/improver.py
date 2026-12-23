"""The improver: a mind that explores, the settings by which it explores and learns, and its notes about changes of these settings. It changes all three.

A level of an improver has two kinds of tries. In a *try at work* it explores with its own mind and by its own settings, makes a new mind out of what was known and what was found, and examines
that mind on a small panel. In a *try on itself* it does the same with settings drawn near its own, and notes how good the mind was that came out. The best mind of all tries explores from now
on. From its notes the improver learns which changes of its settings paid (a ridge regression over all of them, older levels at half the weight each), and takes one step in that
direction. So what an improver leaves is a mind and the next improver.
"""
from __future__ import annotations

import numpy as np

from rsi12 import learn

# At birth: first guesses of the session, some of them compared on the open world before the improver could change them (results/development/README.md)
BIRTH = {"least": 0.003, "most": 24, "near_size": 0.35, "wait": 2, "good": 0.45, "plain": 0.95, "doubt": 1.0, "heavy": 3.0, "near": 20.0, "own": 12, "retire": 120, "patience": 10.0,
         "doing": 30.0, "menu": 10.0, "sentences": 1500, "purse": 4e5, "noise": 1.0, "curious": 0.2, "parts": 4, "small": 0.0}
ODDS = ("near_size", "good", "plain", "curious")                 # shares: changed on the scale of the odds; ``small`` as it is; the others on the scale of the logarithm
WHOLE = {"most": (4, 60), "wait": (0, 12), "own": (2, 200), "retire": (20, 2000), "sentences": (100, 4000), "parts": (1, 8)}
WITHIN = {"near_size": (0.02, 0.9), "good": (0.02, 0.98), "plain": (0.5, 0.999), "curious": (0.02, 0.7), "purse": (2e4, 1e7), "small": (-1.0, 3.0), "noise": (0.01, 5.0)}
NAMES = tuple(BIRTH)
LEARN = tuple(learn.SETTINGS)
DRAW, STRIDE, DOUBT, FADE = 0.5, 1.0, 1.0, 0.5                    # how far settings are drawn; length of a step; the ridge; weight of notes that are one level older


def to_scale(settings: dict) -> np.ndarray:
    f = lambda k, v: v if k == "small" else np.log(v / (1 - v)) if k in ODDS else np.log(v + (0.5 if k == "wait" else 0.0))
    return np.array([f(k, settings[k]) for k in NAMES], float)


def from_scale(z) -> dict:
    f = lambda k, x: x if k == "small" else 1 / (1 + np.exp(-x)) if k in ODDS else max(0.0, np.exp(x) - (0.5 if k == "wait" else 0.0))
    out = {k: float(f(k, x)) for k, x in zip(NAMES, z)}
    return {k: float(np.clip(v, *WITHIN.get(k, WHOLE.get(k, (1e-9, 1e12))))) for k, v in out.items()}


def draw(settings: dict, seed: int, far: float = DRAW) -> dict:
    """Settings near these."""
    return from_scale(to_scale(settings) + far * np.random.default_rng([31, seed]).standard_normal(len(NAMES)))


def use(settings: dict) -> tuple:
    """For exploring, and for learning: whole numbers where they have to be."""
    s = {k: (int(np.clip(round(v), *WHOLE[k])) if k in WHOLE else v) for k, v in settings.items()}
    return {k: v for k, v in s.items() if k not in LEARN}, {k: v for k, v in s.items() if k in LEARN}


class Improver:
    def __init__(self, mind=None, settings: dict | None = None, notes: list | None = None):
        self.mind, self.settings, self.notes = mind or learn.Mind(), dict(settings or BIRTH), list(notes or [])


def reflect(settings: dict, notes: list) -> dict:
    """One step in the direction that paid. ``notes``: a level's tries each, as (settings on their scales, how good the mind was)."""
    n = len(NAMES)
    H, v = np.zeros((n, n)), np.zeros(n)
    for age, (Z, y) in enumerate(reversed(notes)):
        Z, y = np.asarray(Z, float), np.asarray(y, float)
        Z, y = Z - Z.mean(0), y - y.mean()
        H += FADE ** age * Z.T @ Z
        v += FADE ** age * Z.T @ y
    slope = np.linalg.solve(H + DOUBT * np.eye(n), v)
    size = np.linalg.norm(slope)
    return dict(settings) if size < 1e-12 else from_scale(to_scale(settings) + STRIDE * slope / size)


def next_improver(me: Improver, tries: list, mind) -> Improver:
    """``tries``: all tries of the level."""
    note = ([to_scale(r["settings"]).tolist() for r in tries], [r["area"] for r in tries])
    notes = me.notes + [note]
    return Improver(mind, reflect(me.settings, notes), notes)


def best(tries: list) -> dict:
    return min(tries, key=lambda r: (-r["area"], r["seed"]))
