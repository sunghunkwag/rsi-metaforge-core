"""Kinds of hands. Whenever hands are tried out for real, eight of them are lived from one and the same place, and the best is carried through. Which eight these are was a rule written by hand: chance, going on, three small changes,
nothing, and what the sheet of connections calls for, half and in full.

A body with joints may do any of the hands below. They are taken one after the other, each for what it may add to those taken before it: that is one number for every kind, and what it counts how far the hand is from the nearest of
the others, for the same hand lived twice brings nothing new (Mind.worth_trying). Both are learned from what came of the hands that were tried (Learner.kinds), so the mind goes on learning what to try for as long as it lives; and
the better it leans by itself, the more of its own leanings will be among them. (A small cell that learned within a visit which kinds pay there was no better than that: what a visit has shown of the kinds does not tell of its next
look what other worlds have not told already.)
"""
from __future__ import annotations

import numpy as np

HANDS = ("goes on", "as chance has it", "what the mind leans to most", *["as the mind leans, drawn anew"] * 3, "nothing", "all that is called for", "half of that", "each joint as far as it promises", *["a quarter of the joints another way"] * 3,
         *["one joint a step"] * 2, "everything anew", "the other way round", "the best of many changes, by the sheet", "the best of this visit", "the mean of its three best", "half as far again, or half as far")
KINDS, STEPS, MIDDLE = len(HANDS), 9, 4                                                        # a joint stands in one of nine places
GOES, CHANCE, LEANS, DRAWN, NOTHING, ALL, HALF, GRADED, QUARTER, STEP, ANEW, ROUND, WISE, BEST, MEAN, AGAIN = 0, 1, 2, 3, 6, 7, 8, 9, 10, 13, 15, 16, 17, 18, 19, 20
BY_HAND = np.array([CHANCE, GOES, QUARTER, QUARTER + 1, QUARTER + 2, NOTHING, HALF, GRADED])    # the eight that were written by hand, in their order
AT_FIRST = np.array([CHANCE, GOES, QUARTER, QUARTER + 1, QUARTER + 2, DRAWN, DRAWN + 1, DRAWN + 2])    # and what they are as long as the sheet has nothing to say
WORTH = (.044, -.168, -.14, -.009, -.103, -.138, -.071, .13, -.067, .102, -.162, -.143, -.103, -.035, -.02, -.105, .273, .229, .446, .253, -.213)    # what each of them is worth trying beside those taken already, and what
FAR = (.735, -.819)                                                                            # it counts how far it is from them, as the mind begins: found in the records of some hundred worlds, and learned on from there
MANY, KEPT, OLDER, WARM = 33, 6, .9, .1                                                        # how many changes the sheet is asked about; how many good hands are remembered, and how they fade; how much chance there is in the choice


class Kinds:
    """The best hands of one body and all its copies in this visit."""

    def __init__(self):
        self.best = []                                                                         # (what it brought, hand)

    def hands(self, dice: np.random.Generator, now: np.ndarray, chance: np.ndarray, leans: np.ndarray, law: dict, sheet) -> tuple:
        """All kinds of hands of one body, (KINDS, joints), each joint in one of its nine places, and which of them there are by now, (KINDS,). now, chance: what the hand does, and what it would do if left to chance, (joints,);
        leans: how the mind is inclined, as log-chances, (joints, STEPS); law, sheet: what the hands tried before have taught (habits.py)."""
        n, may, best = len(now), np.ones(KINDS, bool), sorted(self.best, key=lambda x: -x[0])
        out = np.repeat(now[None], KINDS, 0).astype(int)
        drawn = lambda: (leans + dice.gumbel(size=leans.shape)).argmax(1)                      # noqa: E731

        def some(share=.25):
            some = dice.random(n) < share
            some[dice.integers(n)] = True
            return some
        out[CHANCE], out[LEANS], out[NOTHING], out[ANEW], out[ROUND] = chance, leans.argmax(1), MIDDLE, dice.integers(0, STEPS, n), 2 * MIDDLE - now
        for i in range(3):
            out[DRAWN + i], out[QUARTER + i] = drawn(), np.where(some(), drawn(), now)
        for i in range(2):
            j = dice.integers(n)
            out[STEP + i, j] = np.clip(now[j] + dice.choice([-2, -1, 1, 2]), 0, STEPS - 1)
        out[AGAIN] = np.rint((now - MIDDLE) * (1.5 if dice.random() < .5 else .5)).astype(int).clip(-MIDDLE, MIDDLE) + MIDDLE
        if sheet.looks:
            told, v = sheet.account(law)[:n, 3:6], (np.arange(STEPS) - MIDDLE) / MIDDLE
            worth = told[:, :1] * v + told[:, 1:2] * v * v + told[:, 2:3] * np.abs(v)
            to, much = v[worth.argmax(1)], np.sqrt(np.maximum(worth.max(1), 0))
            to = np.where(much > 0, to, 0)
            for k, x in ((ALL, to), (HALF, to / 2), (GRADED, to * much / max(much.max(), 1e-9))):
                out[k] = np.rint(x * MIDDLE).astype(int) + MIDDLE
            pool = np.where(dice.random((MANY, n)) < .25, dice.integers(0, STEPS, (MANY, n)), now)
            out[WISE] = pool[(sheet.keys(law, (pool - MIDDLE) / MIDDLE) @ sheet.w).argmax()]
        may[[ALL, HALF, GRADED, WISE]] = sheet.looks > 0
        if best:
            out[BEST], out[MEAN] = best[0][1], np.rint(np.mean([x[1] for x in best[:3]], 0)).astype(int)
        may[BEST], may[MEAN] = len(best) > 0, len(best) > 1
        return out, may

    @staticmethod
    def pick(dice: np.random.Generator, law, every: np.ndarray, may: np.ndarray, many: int, one: np.ndarray) -> np.ndarray:
        """For every copy as many of its hands as can be tried out, (copies, many): going on as before is always among them. every: all its kinds of hands, (copies, KINDS, joints); law: what each is worth beside those taken
        already (Mind.worth_trying, as numbers); one: which copies are still one: what one of them tries need not be tried by the next."""
        out, x, taken = np.zeros((len(one), many), int), (every - MIDDLE) / MIDDLE, []
        for c in range(len(one)):
            taken = taken if one[c] else []
            far = np.abs(x[c][:, None] - np.stack(taken)).mean(2).min(1) if taken else np.full(KINDS, np.inf)    # how far every one of them is from the nearest of those taken
            left, chance = may.copy(), WARM * dice.gumbel(size=KINDS)
            for i in range(many):
                k = int(np.where(left, law(np.arange(KINDS), far) + chance - 1e6 * (far <= 0), -np.inf).argmax()) if taken else GOES
                out[c, i], left[k] = k, False
                far = np.minimum(far, np.abs(x[c] - x[c, k]).mean(1))
                taken.append(x[c, k])
        return out

    def heard(self, hands: np.ndarray, worth: np.ndarray):
        """What has come of it: the best hand of every copy, hands (copies, many, joints), worth (copies, many)."""
        self.best = [(v * OLDER, h) for v, h in self.best] + [(float(y[y.argmax()]), x[y.argmax()].copy()) for x, y in zip(hands, worth)]
        self.best = sorted(self.best, key=lambda x: -x[0])[:KEPT]
