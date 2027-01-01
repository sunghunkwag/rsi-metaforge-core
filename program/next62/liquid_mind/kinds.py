"""Kinds of hands. Whenever hands are tried out for real, eight of them are lived from one and the same place, and the best is carried through. Which eight these are was a rule written by hand: chance, going on, three small changes,
nothing, and what the sheet of connections calls for, half and in full.

A body with joints may do any of the hands below. They are taken one after the other, each for what it may add to those taken before it: that is one number for every kind, and what it counts how far the hand is from the nearest of
the others, for the same hand lived twice brings nothing new (Mind.worth_trying). Both are learned from what came of the hands that were tried (Learner.kinds), so the mind goes on learning what to try for as long as it lives; and
the better it leans by itself, the more of its own leanings will be among them. (A small cell that learned within a visit which kinds pay there was no better than that: what a visit has shown of the kinds does not tell of its next
look what other worlds have not told already.)
"""
from __future__ import annotations

import numpy as np

LOOK = 16                               # for so many moments a hand is tried out for real, and as long the best of them is carried through then
HANDS = ("goes on", "as chance has it", "what the mind leans to most", *["as the mind leans, drawn anew"] * 3, "nothing", "all that is called for", "half of that", "each joint as far as it promises", *["a quarter of the joints another way"] * 3,
         *["one joint a step"] * 2, "everything anew", "the other way round", "the best of many changes, by the sheet", "the best of this visit", "the mean of its three best", "half as far again, or half as far")
KINDS, STEPS, MIDDLE = len(HANDS), 9, 4                                                        # a joint stands in one of nine places
GOES, CHANCE, LEANS, DRAWN, NOTHING, ALL, HALF, GRADED, QUARTER, STEP, ANEW, ROUND, WISE, BEST, MEAN, AGAIN = 0, 1, 2, 3, 6, 7, 8, 9, 10, 13, 15, 16, 17, 18, 19, 20
BY_HAND = np.array([CHANCE, GOES, QUARTER, QUARTER + 1, QUARTER + 2, NOTHING, HALF, GRADED])    # the eight that were written by hand, in their order
AT_FIRST = np.array([CHANCE, GOES, QUARTER, QUARTER + 1, QUARTER + 2, DRAWN, DRAWN + 1, DRAWN + 2])    # and what they are as long as the sheet has nothing to say
WORTH = (.044, -.168, -.14, -.009, -.103, -.138, -.071, .13, -.067, .102, -.162, -.143, -.103, -.035, -.02, -.105, .273, .229, .446, .253, -.213)    # what each of them is worth trying beside those taken already, and what
FAR = (.735, -.819)                                                                            # it counts how far it is from them, as the mind begins: found in the records of some hundred worlds, and learned on from there
MANY, KEPT, OLDER, WARM = 33, 6, .9, .1                                                        # how many changes the sheet is asked about; how many good hands are remembered, and how they fade; how much chance there is in the choice


# A hand with buttons is a course: it presses one of them in every moment for which it is tried out, and a button that is held is one kind of it.
PRESSES = ("goes on", "as chance has it", "what the mind leans to most", *["as the mind leans, drawn anew"] * 3, "what has paid most", "what has paid next to it", "any button", *["a new course"] * 4, "a new course of what the mind leans to",
           "a new course of what has paid", *["another button at every moment"] * 2, "the best of this visit", *["that with a piece changed"] * 4, "that a little earlier or later", "the next best", "one of the two and then the other",
           "the best of many courses, by the sheet")
ONE, PAID, HOLDS, FRESH, LEANING, PAYING, EVERY, FINEST, CHANGED, SHIFTED, SECOND, CROSSED, WISEST = 3, 6, 9, 9, 13, 14, 15, 17, 18, 22, 23, 24, 25    # where they begin; the first nine hold on to one button
PAYS = (-.14, -.93, -.5, -.93, -.93, -.93, -.28, -.49, -.93, -.38, -.38, -.38, -.38, -.38, -.14, .29, .29, .33, .21, .21, .21, .21, .3, .44, .36, .44)    # as WORTH, for these: found in the records
APART = (1.02, -.93)                                                                           # of some thirty worlds; and as FAR: how far two courses are from one another is the share of their moments in which they press different buttons


class Kinds:
    """The best hands of one body and all its copies in this visit."""
    many, held = KINDS, None                                                                   # held: those of which two at least are always tried out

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
    def far(hands: np.ndarray, hand: np.ndarray) -> np.ndarray:
        """How far each of these hands is from that one, (KINDS,)."""
        return np.abs(hands - hand).mean(1) / MIDDLE

    @classmethod
    def pick(cls, dice: np.random.Generator, law, every: np.ndarray, may: np.ndarray, many: int, one: np.ndarray) -> np.ndarray:
        """For every copy as many of its hands as can be tried out, (copies, many): going on as before is always among them. every: all its kinds of hands, (copies, KINDS, joints); law: what each is worth beside those taken
        already (Mind.worth_trying, as numbers); one: which copies are still one: what one of them tries need not be tried by the next. The second of them is the one that goes on: see Life._ghosts."""
        out, taken, n = np.zeros((len(one), many), int), [], cls.many
        for c in range(len(one)):
            taken = taken if one[c] else []
            far = np.min([cls.far(every[c], x) for x in taken], 0) if taken else np.full(n, np.inf)    # how far every one of them is from the nearest of those taken
            left, chance = may.copy(), WARM * dice.gumbel(size=n)
            for i in range(many):
                able = left & cls.held if cls.held is not None and len(taken) < 2 else left
                k = int(np.where(able, law(np.arange(n), far) + chance - 1e6 * (far <= 0), -np.inf).argmax()) if taken else GOES
                out[c, i], left[k] = k, False
                far = np.minimum(far, cls.far(every[c], every[c, k]))
                taken.append(every[c, k])
        out[:, :2] = out[:, 1::-1]
        return out

    def heard(self, hands: np.ndarray, worth: np.ndarray):
        """What has come of it: the best hand of every copy, hands (copies, many, joints), worth (copies, many)."""
        self.best = [(v * OLDER, h) for v, h in self.best] + [(float(y[y.argmax()]), x[y.argmax()].copy()) for x, y in zip(hands, worth)]
        self.best = sorted(self.best, key=lambda x: -x[0])[:KEPT]


class Courses(Kinds):
    """The same for a body with buttons: a hand is a course, (LOOK,), which finger it presses in every moment."""
    many, held = len(PRESSES), np.arange(len(PRESSES)) < HOLDS

    @staticmethod
    def far(hands: np.ndarray, hand: np.ndarray) -> np.ndarray:
        return (hands != hand).mean(1)

    def hands(self, dice: np.random.Generator, now: int, chance: int, leans: np.ndarray, law: dict, sheet) -> tuple:
        """As above, (KINDS, LOOK). now, chance: the finger that is pressed now, and the one that chance would press; leans: as log-chances, (fingers,)."""
        n, may, best, when = len(leans), np.ones(self.many, bool), self.best, np.arange(LOOK)
        out = np.zeros((self.many, LOOK), int)

        def courses(many: int, least: int = 2, most: int = 8, like: np.ndarray | None = None) -> np.ndarray:
            """So many of them, in pieces of so many moments, no two that follow one another alike; like: how each finger is liked, as log-chances."""
            pieces = LOOK // least
            piece = (when[None, :, None] >= dice.integers(least, most + 1, (many, pieces)).cumsum(1)[:, None]).sum(2)
            if like is None:                                                                   # each is as good as any other
                fingers = np.concatenate([dice.integers(0, n, (many, 1)), dice.integers(1, max(n, 2), (many, pieces - 1))], 1).cumsum(1) % n
            else:
                lucks, fingers = like + dice.gumbel(size=(many, pieces, n)), np.zeros((many, pieces), int)
                for i in range(pieces):
                    if i:
                        lucks[np.arange(many), i, fingers[:, i - 1]] -= 1e9
                    fingers[:, i] = lucks[:, i].argmax(1)
            return np.take_along_axis(fingers, piece, 1)

        def changed(x: np.ndarray, many: int) -> np.ndarray:
            """This course, but for a piece of two to six moments that goes to another finger."""
            long = dice.integers(2, 7, many)
            t = dice.integers(0, LOOK - long + 1)
            inside = (when >= t[:, None]) & (when < (t + long)[:, None])
            alike = ((x == x[t][:, None]) | ~inside).all(1)
            other = np.where(alike, (x[t] + dice.integers(1, max(n, 2), many)) % n, dice.integers(0, n, many))
            return np.where(inside, other[:, None], x)
        out[GOES], out[CHANCE], out[LEANS] = now, chance, leans.argmax()
        drawn = np.argsort(-(leans + dice.gumbel(size=n)))
        for i in range(3):
            out[ONE + i] = drawn[i % n]
        out[HOLDS - 1] = dice.integers(n)
        out[FRESH:LEANING], out[LEANING], out[EVERY:FINEST] = courses(4), courses(1, like=leans)[0], courses(2, 1, 1)
        if sheet.looks:
            w = sheet.account(law)[:, 3]
            order = np.argsort(-w)
            out[PAID], out[PAID + 1], out[PAYING] = order[0], order[1 % n], courses(1, like=2 * np.clip(w - w.max(), -10, 0))[0]
        may[[PAID, PAID + 1, PAYING, WISEST]] = sheet.looks > 0
        may[FINEST:SECOND], may[SECOND:WISEST] = len(best) > 0, len(best) > 1
        x = best[0][1] if best else out[FRESH]
        out[FINEST], out[CHANGED:SHIFTED] = x, changed(x, 4)
        by = int(dice.choice([-3, -2, -1, 1, 2, 3]))
        out[SHIFTED] = np.concatenate([x[by:], np.full(by, x[-1])]) if by > 0 else np.concatenate([np.full(-by, x[0]), x[:by]])
        if len(best) > 1:
            y, t = best[1][1], int(dice.integers(4, LOOK - 3))
            out[SECOND], out[CROSSED] = y, np.concatenate([x[:t], y[t:]] if dice.random() < .5 else [y[:t], x[t:]])
        if sheet.looks:
            pool = np.concatenate([changed(x, MANY // 3), courses(MANY // 3), courses(MANY // 3, 1, 3)])    # near to the best, and of every tempo
            out[WISEST] = pool[(sheet.keys(law, sheet.hears(pool)) @ sheet.w).argmax()]
        return out, may

    def heard(self, hands: np.ndarray, worth: np.ndarray):
        """What counts is how much more a hand has brought than the others that were tried out beside it."""
        super().heard(hands, worth - worth.mean(1, keepdims=True))
