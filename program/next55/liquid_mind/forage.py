"""Where scouts go, how they begin there, and when they leave: a law found in their own diary.

Of every start the diary tells how it began, how long it took, how much farther the way led after it, and a few plain facts that were known before it: how often anybody has begun like this in that world, how often in vain
since something was found, and how much that was. From this a law is found anew whenever a scout is sent. It says how much the next start brings in a second, as a product of powers of what is known, and how sure that is.
Scouts go where the next start brings most, by a law drawn by chance from all that the diary allows, so that what is not known yet is tried; and they leave when it brings less than scouts usually find in that time.
"""
from __future__ import annotations

import numpy as np

STARTS, FACTS = 3, 6                    # ways to begin (see scouts.py); what is known of each of them before
MOST, FIRST = 3., 1.                    # how much one find can count, as the logarithm of how many times more was gained; and what the first gain of all counts
LATELY, ENOUGH = 60, 16                 # from so many goings it is told how much scouts usually find in a second; and with fewer than so many there is no law
OPENS = 8.                              # seconds it takes to come into a world


def find(before: float, after: float) -> float:
    if after <= before or after <= 0:
        return 0.
    return min(float(np.log(after / before)), MOST) if before > 0 else FIRST


def facts(past: list, known: bool) -> np.ndarray:
    """past: all starts in a world so far, (kind, seconds, what it found). known: whether anything was ever gained there -> (STARTS, FACTS)."""
    vain, last = 0, 0.
    for _, _, y in past:
        vain, last = (0, y) if y > 0 else (vain + 1, last)
    often = np.bincount([k for k, *_ in past], minlength=STARTS)
    return np.stack([np.array([1., np.log1p(n), np.log1p(len(past)), np.log1p(vain), last, float(known)]) for n in often])


class Nose:
    """What a start may bring, in every world."""

    def __init__(self, diary: list):
        """diary: goings in their order, {family, took: seconds all in all, told: [(kind, seconds, what it found, facts), ..]}."""
        self.place = {f: STARTS * FACTS + i for i, f in enumerate(sorted({g["family"] for g in diary}))}
        rows = [(k, s, y, self.place[g["family"]], x) for g in diary for k, s, y, x in g["told"]]
        kind, took, y, place = (np.array([r[i] for r in rows]) for i in range(4))
        kind, i, took = kind.astype(int), np.arange(len(rows)), np.maximum(took, .5)
        x = np.zeros((len(rows), STARTS * FACTS + len(self.place)))
        x[i[:, None], kind[:, None] * FACTS + np.arange(FACTS)] = np.array([r[4] for r in rows])
        x[i, place.astype(int)] = 1.
        self.took = np.array([(took[kind == k].sum() + 10.) / ((kind == k).sum() + 1) for k in range(STARTS)])
        self.usual = (y.sum() + 1.) / (took.sum() + 60.)                                       # what is held of a start of which nothing is known
        self.mean = np.zeros(x.shape[1])
        for _ in range(12):                                                                    # Newton's way to the likeliest law
            rate = took * self.usual * np.exp(np.clip(x @ self.mean, -12, 12))
            bend = np.eye(len(self.mean)) + (x * rate[:, None]).T @ x
            step = np.linalg.solve(bend, x.T @ (y - rate) - self.mean)
            self.mean += step * min(1., 2. / max(np.abs(x @ step).max(), 1e-9))
        rate = took * self.usual * np.exp(np.clip(x @ self.mean, -12, 12))
        loose = (np.square(y - rate).sum() + 1.) / (rate.sum() + 1.)
        self.wide = np.linalg.cholesky(np.linalg.inv(np.eye(len(self.mean)) + (x * rate[:, None]).T @ x / loose) + 1e-9 * np.eye(len(self.mean)))
        lately = diary[-LATELY:]
        self.price = sum(y for g in lately for _, _, y, _ in g["told"]) / max(sum(g["took"] for g in lately), 1.)    # what a second of a scout usually brings

    def draw(self, dice: np.random.Generator) -> np.ndarray:
        """One of the laws that the diary allows."""
        return self.mean + self.wide @ dice.normal(size=len(self.mean))

    def rates(self, law: np.ndarray, past: list, known: bool, family: str) -> np.ndarray:
        """What the next start of every kind would bring in a second."""
        told = (facts(past, known) * law[:STARTS * FACTS].reshape(STARTS, FACTS)).sum(1) + (law[self.place[family]] if family in self.place else 0.)
        return self.usual * np.exp(np.clip(told, -12, 12))

    def where(self, worlds: dict, dice: np.random.Generator) -> str | None:
        """worlds: name -> (all starts there so far, whether anything was ever gained there, family)."""
        law = self.draw(dice)
        return max(sorted(worlds), key=lambda n: ((self.rates(law, *worlds[n]) * self.took / (self.took + OPENS)).max(), dice.random()), default=None)

    def how(self, past: list, known: bool, family: str, can: list, dice: np.random.Generator) -> tuple:
        """How to begin next, and whether it is still worth while."""
        drawn, mean = (np.where(can, self.rates(law, past, known, family), -np.inf) for law in (self.draw(dice), self.mean))
        return int(drawn.argmax()), bool(mean.max() >= self.price)
