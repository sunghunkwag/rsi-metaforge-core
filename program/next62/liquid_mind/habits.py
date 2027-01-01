"""Habits: what a hand brings, told by the futures of one life.

When copies of one body go separate ways they stand at the same place, and what one of them gets more than the others was brought by its hand. So nobody has to foresee what a world pays for: it is found out by doing
several things at once. Every hand is told in the words of the fingers it uses (see grasp.py), and by how hard it presses; a habit is one direction among these words, that in which hands have paid so far in this visit. It
belongs to a body and all its copies, begins from nothing in every world, and is the same rule in all of them.

A habit is believed as far as it has told beforehand, stretch by stretch, which of the copies would get more. Where what pays changes from place to place it tells nothing, and chance goes on as it did.

Where hands can be tried out for real, a sheet of plastic connections takes its place. The habit is a rule that was written by hand; by what law a sheet changes is learned, from what such trials brought in all worlds
(`Learner.sheets`), and in worlds that this law had not learned from it told of the next hands to be tried more than the habit.
"""
from __future__ import annotations

import numpy as np

from .grasp import NAMES, WORD

SAYS, WAVES = WORD + 1, 96              # the words of a hand, and how hard it presses; so many waves run over them in a sheet
PAID = 10                               # and what is told of every finger to the mind itself (see Habit.account)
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
        self.size, self.looks = 0., 0                                                          # how far apart hands come that are tried out, and how often they were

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
        self.looks += 1
        self.size += (size - self.size) * max(1 / self.looks, .1)
        if not size > 1e-6:
            return
        said, y, part = x @ self.law, y / size, 1 / LOOKS                                      # part: a stretch has so many of them, and together they count as much as what copies have found out in one
        self.told = KEEPS ** part * self.told + part * np.array([np.square(said).sum(), (said * y).sum()])
        self.a += part * x.T @ x
        self.b += part * x.T @ y
        self.law = np.linalg.solve(self.a + FIRM * (WARY / joints if joints else 1) * np.eye(SAYS), self.b)

    def account(self, fingers: int, joints: int) -> np.ndarray:
        """What is told of every finger, (fingers, PAID): what it brings if it is turned, what the square of that brings, and what a hand brings that presses harder, all three as far as the habit is believed, then as they
        are; how far that is; how much was seen of this finger, and how often hands were tried out; and how far apart they usually come. A hand is worth the sum over its fingers."""
        e, one, all_ = NAMES[np.arange(fingers) % len(NAMES)], 1 / max(joints, 1) ** .5, np.ones(fingers)
        sure = float(np.clip(self.told[1] / (self.told[0] + WARY), 0, 1))
        pays, hard, none = e @ self.law[:WORD] * one, self.law[WORD] * one ** 2 * all_, 0 * all_
        seen = .5 * np.log1p(np.einsum("fw,wv,fv->f", e, self.a[:WORD, :WORD], e))
        return np.stack([pays * sure, none, hard * sure, pays, none, hard, sure * all_, seen, np.log1p(self.looks) / 3 * all_, self.size * all_], 1).astype(np.float32)

    def says(self) -> np.ndarray:
        """What a hand is worth, word by word, in spreads of what copies get; nothing as long as the habit has not told what came."""
        return (self.law * np.clip(self.told[1] / (self.told[0] + WARY), 0, 1)).astype(np.float32)


def shares(courses: np.ndarray, fingers: int) -> np.ndarray:
    """For how much of its moments a hand presses each finger: (.., moments) -> (.., fingers)."""
    out = np.zeros((*courses.shape[:-1], fingers))
    for m in np.moveaxis(courses, -1, 0):
        out += np.eye(fingers)[m]
    return out / courses.shape[-1]


def pressed(courses: np.ndarray, fingers: int) -> np.ndarray:
    """What the sheet hears of courses, (.., moments): for how much of its moments a hand presses each finger, and how often it goes over to another, (.., fingers + 1). For one that is held on to the last is 0."""
    return np.concatenate([shares(courses, fingers), (courses[..., 1:] != courses[..., :-1]).mean(-1, keepdims=True)], -1)


class Sheet:
    """What the hands of one body and all its copies have brought, wherever hands are tried out for real, held by plastic connections: one for every button, and one for how often a hand goes over to another; or one for how far every joint is turned, one for the square of
    that, one for how hard a hand presses, and one for each of the waves that run over its words. Every time several hands are tried out from one place, all of them change by what they had not told, those less through which
    much has passed, and they fade. By what law, and how loud each kind of them is, has been learned and is the same in every world: law, as Mind.sheet gives it."""

    def __init__(self, fingers: int, joints: int):
        n = 2 * joints + 1 + WAVES if joints else fingers + 1
        self.fingers, self.joints, self.w, self.passed, self.told, self.size, self.looks, self.age = fingers, joints, np.zeros(n), np.zeros(n), np.zeros(2), 0., 0, 0

    def __setstate__(self, state: dict):
        self.__dict__.update(state)
        if not self.joints and len(self.w) == self.fingers:                                    # from before hands of buttons changed on the way
            self.w, self.passed = np.append(self.w, 0.), np.append(self.passed, 0.)

    def hears(self, courses: np.ndarray) -> np.ndarray:
        """What it hears of courses of this body, (.., moments)."""
        return pressed(courses, self.fingers)

    def waves(self, law: dict, hands: np.ndarray) -> np.ndarray:
        """hands: how far every joint is turned, (.., joints) in -1..1 -> (.., WAVES)."""
        words_ = np.concatenate([hands @ NAMES[:self.joints] * (WORD / self.joints) ** .5, np.abs(hands).mean(-1, keepdims=True)], -1)
        return np.cos(words_ @ law["waves"].T + law["phase"]) * (law["loud"][3] * (2 / WAVES) ** .5)

    def keys(self, law: dict, hands: np.ndarray) -> np.ndarray:
        """What passes through the connections if hands do this: (.., joints) in -1..1; or which finger is pressed, (..), or for how much of the time each of them is, (.., fingers + 1), see pressed."""
        j, loud = self.joints, law["loud"]
        if not j:
            return (hands if hands.dtype.kind == "f" else np.eye(self.fingers + 1)[hands]) * np.append(np.full(self.fingers, loud[4]), loud[4] * law["tempo"])
        return np.concatenate([hands * (loud[0] / j ** .5), hands * hands * (loud[1] / j ** .5), np.abs(hands).mean(-1, keepdims=True) * loud[2], self.waves(law, hands)], -1)

    def heard(self, law: dict, tries: list, age: int):
        """tries: for every copy that has tried out hands at this time, (hands, what each of them has brought); age: how long the body has been in this world."""
        keep, pull = np.exp((self.age - age) / law["tau"]), 0.
        self.w, self.passed, self.age = self.w * keep, self.passed * keep, age
        for hands, gave in tries:
            x, y = self.keys(law, hands), gave.astype(np.float64) - gave.mean()
            size = y.std()
            self.looks += 1
            self.size += (size - self.size) * max(1 / self.looks, .1)
            if not size > 1e-6:
                continue
            x, y = x - x.mean(0), y / size
            said = x @ self.w
            self.told = KEEPS ** (1 / LOOKS) * self.told + np.array([np.square(said).sum(), (said * y).sum()]) / LOOKS
            pull, self.passed = pull + (y - said) @ x, self.passed + np.square(x).sum(0)
        self.w = self.w + pull / (law["noise"] + law["slow"] * self.passed + law["all"] * self.passed.sum())

    def hums(self, law: dict, hands: np.ndarray) -> np.ndarray:
        """What the waves tell of hands, beside what is told of their fingers one by one, or what is told of how often they go over to another button: (..), in spreads of what hands bring."""
        if self.joints:
            return self.waves(law, hands) @ self.w[2 * self.joints + 1:]
        return hands[..., -1] * (law["loud"][4] * law["tempo"] * self.w[-1]) if hands.dtype.kind == "f" else np.zeros(hands.shape)

    def account(self, law: dict) -> np.ndarray:
        """As that of a habit."""
        j, loud, one = self.joints, law["loud"], np.ones(self.fingers)
        sure = float(np.clip(self.told[1] / (self.told[0] + WARY), 0, 1))
        pays, bends, hard = (self.w[:j] * loud[0] / j ** .5, self.w[j:2 * j] * loud[1] / j ** .5, self.w[2 * j] * loud[2] / j * one) if j else (self.w[:self.fingers] * loud[4], 0 * one, 0 * one)
        return np.stack([pays * sure, bends * sure, hard * sure, pays, bends, hard, sure * one, .5 * np.log1p(self.passed[:self.fingers]), np.log1p(self.looks) / 3 * one, self.size * one], 1).astype(np.float32)
