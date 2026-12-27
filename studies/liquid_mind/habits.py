"""Habits: what a hand brings, told by the futures of one life.

When copies of one body go separate ways they stand at the same place, and what one of them gets more than the others was brought by its hand. So nobody has to foresee what a world pays for: it is found out by doing
several things at once. Every hand is told in the words of the fingers it uses (see grasp.py), and by how hard it presses; a habit is one direction among these words, that in which hands have paid so far in this visit. It
belongs to a body and all its copies, begins from nothing in every world, and is the same rule in all of them.

A habit is believed as far as it has told beforehand, stretch by stretch, which of the copies would get more. Where what pays changes from place to place it tells nothing, and chance goes on as it did.
"""
from __future__ import annotations

import numpy as np

from .grasp import NAMES, WORD

SAYS = WORD + 1                         # the words of a hand, and how hard it presses
HELD, SPAN, LEAST = 2, 8, 8             # so many moments of a hand are taken as one, every so many moments; what comes within so many moments is held to be its work, and so many of them at least have to be seen
LOOKS = 4                               # so many times in a stretch several hands may be tried out from one place
FIRM, WARY, KEEPS = 3., .4, .9          # how much has to be seen of a hand before it counts; how much a habit has to have told before it is believed; and how much of that is left after a stretch


def words(turned: np.ndarray) -> np.ndarray:
    """What hands say that turn their joints so far, (.., joints) in -1..1."""
    joints = turned.shape[-1]
    return np.concatenate([turned @ NAMES[:joints] / joints ** .5, np.abs(turned).mean(-1, keepdims=True)], -1).astype(np.float32)


def word(finger: np.ndarray) -> np.ndarray:
    """What hands say that press one button each; -1 for none."""
    return np.concatenate([NAMES[finger % len(NAMES)] * (finger >= 0)[..., None], np.zeros((*finger.shape, 1), np.float32)], -1)


class Habit:
    """What the hands of one body and all its copies have brought so far."""

    def __init__(self):
        self.a, self.b, self.law, self.told = np.zeros((SAYS, SAYS)), np.zeros(SAYS), np.zeros(SAYS), np.zeros(2)

    def learn(self, hands: np.ndarray, gave: np.ndarray, joints: int, new: bool = True):
        """hands: what all copies did in every moment since they went separate ways, (moments, copies, SAYS); gave: what the moment after brought each of them, (moments, copies). new: nothing of it has been heard of before,
        so that it shows as well how far the habit can be believed."""
        starts = range(0, len(hands) - LEAST + 1, HELD)
        if len(starts) == 0 or hands.shape[1] < 2:
            return
        x, y = np.stack([hands[i:i + HELD].mean(0) for i in starts]).astype(np.float64), np.stack([gave[i:i + SPAN].sum(0) for i in starts]).astype(np.float64)
        x, y = x - x.mean(1, keepdims=True), y - y.mean(1, keepdims=True)                      # each against what the others did and got at the same time
        size = y.std()
        if not size > 1e-6:
            return
        said, y, part = x @ self.law, y / size, HELD / SPAN                                    # part: moments overlap, and so many of them count as one
        if new:
            self.told = KEEPS * self.told + part * np.array([np.square(said).sum(), (said * y).sum()])
        self.a += part * np.einsum("tcw,tcv->wv", x, x)
        self.b += part * np.einsum("tcw,tc->w", x, y)
        self.law = np.linalg.solve(self.a + FIRM * (WARY / joints if joints else 1) * np.eye(SAYS), self.b)

    def tried(self, hands: np.ndarray, gave: np.ndarray, joints: int):
        """The same from one place where several hands were tried out, each by a copy of the whole world: hands (copies, SAYS), and what came of each, gave (copies)."""
        x, y = (hands - hands.mean(0)).astype(np.float64), (gave - gave.mean()).astype(np.float64)
        size = y.std()
        if not size > 1e-6:
            return
        said, y, part = x @ self.law, y / size, 1 / LOOKS                                      # part: a stretch has so many of them, and together they count as much as what copies have found out in one
        self.told = KEEPS ** part * self.told + part * np.array([np.square(said).sum(), (said * y).sum()])
        self.a += part * x.T @ x
        self.b += part * x.T @ y
        self.law = np.linalg.solve(self.a + FIRM * (WARY / joints if joints else 1) * np.eye(SAYS), self.b)

    def says(self) -> np.ndarray:
        """What a hand is worth, word by word, in spreads of what copies get; nothing as long as the habit has not told what came."""
        return (self.law * np.clip(self.told[1] / (self.told[0] + WARY), 0, 1)).astype(np.float32)
