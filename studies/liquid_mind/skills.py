"""Skills: stretches of moves that did more than was hoped for, again and again. Each is one code, and can be called like a finger.

Nobody draws their borders: a stretch is what lay between two ticks of an upper level's clock. Its code holds the moves in it, calls of other skills among them.
"""
from __future__ import annotations

import numpy as np

from .mind import KNOT, OFFER

MOST, SAME = 256, .15                   # places, and how close two codes must be to count as one (codes have mean square 1; two unrelated ones are 2 apart)


class Skills:
    def __init__(self):
        self.code, self.lasts, self.worth, self.seen, self.called = np.zeros((MOST, KNOT), np.float32), np.ones(MOST, np.float32), np.zeros(MOST, np.float32), np.zeros(MOST), np.zeros(MOST, int)

    def score(self) -> np.ndarray:
        return self.worth * np.log1p(self.seen)

    def meet(self, codes: np.ndarray, lasts: np.ndarray, worth: np.ndarray):
        """Steps that have just ended, and what each of them brought beyond what was hoped for."""
        for c, long, w in zip(codes, lasts, worth):
            apart = np.where(self.seen > 0, np.square(self.code - c).mean(1), 9)
            j = int(apart.argmin())
            if apart[j] < SAME:
                self.seen[j] += 1
                r = max(1 / self.seen[j], .03)
                self.code[j] += r * (c - self.code[j])
                self.code[j] /= np.sqrt(np.square(self.code[j]).mean()) + 1e-6
                self.lasts[j] += r * (long - self.lasts[j])
                self.worth[j] += r * (w - self.worth[j])
            elif w > 0:
                j = int(np.where(self.seen > 0, self.score(), -1e9).argmin())
                if self.seen[j] == 0 or w * np.log(2) > self.score()[j]:
                    self.code[j], self.lasts[j], self.worth[j], self.seen[j], self.called[j] = c, long, w, 1, 0

    def fade(self):
        """What is not met again makes room."""
        self.worth *= np.where(self.worth > 0, .995, 1)

    def offer(self, n: int, dice: np.random.Generator) -> np.ndarray:
        """For each of n bodies some skills to have within reach, the better ones more often: (n, OFFER) places, -1 where there is none."""
        out, known = np.full((n, OFFER), -1), np.flatnonzero((self.seen >= 3) & (self.worth > 0))
        if len(known):
            score = np.log(self.score()[known] + 1e-6) + dice.gumbel(size=(n, len(known)))
            k = min(OFFER, len(known))
            out[:, :k] = known[np.argsort(-score, 1)[:, :k]]
        return out

    def take(self, places: np.ndarray) -> tuple:
        """Codes and spans; zeros where there is no skill."""
        there = places >= 0
        return self.code[places] * there[..., None], np.where(there, self.lasts[places], 1).astype(np.float32)
