"""Where the mind has been farthest, so that it can go there again and on from there.

A way is everything that was done in one world, from its beginning up to a moment worth returning to: where most was gained in one life, or, where nothing was gained, where the mind was most surprised. A world
takes the same course again when the same moves are made in it. So some bodies are led along the way together, each in other clothes: quickly at first, seeing only where it leads, and at the pace of life
towards its end. Their hands are let go shortly before the end or at the very end. What they gain beyond it makes the way longer, for others to go on from there, and that is done first; and the earlier they
can be let go without missing the end, the earlier they are let go the next time. No way on which something was gained is ever forgotten.
"""
from __future__ import annotations

import numpy as np

MOST, PATIENCE, FIRST = 4000, 12, 4.    # ways that are kept, some five kilobytes each; how often one is gone in vain on which nothing was ever gained; and with how many moments to go a hand is let go at first
OFTEN, DIARY = 1 / 3, 5000              # of the visits to a family in which there are ways; and how many goings are written down


class Ways:
    def __init__(self):
        self.ways, self.many, self.wild, self.gone = {}, 0, set(), []                          # name of a world -> the way in it; how many there have been; worlds that never take the same course again; what came of every going

    def __setstate__(self, kept: dict):
        self.__dict__.update({"wild": set(), "gone": [], **kept})

    def some(self, family: str, dice: np.random.Generator, busy: set = frozenset()) -> dict | None:
        """Now and then one of the ways in a family that nobody is on: first of all one that has just brought more, then the one that was gone in vain least often. busy: the numbers of those somebody is on."""
        here = [w for w in self.ways.values() if w["family"] == family and w["number"] not in busy]
        if not here or dice.random() > OFTEN:
            return None
        return min(here, key=lambda w: w["tries"] + dice.random())

    def come(self, gone: dict):
        """Writes down what has come of a visit that had gone a way: how much is gained in that world by now, and after how many moments."""
        now = self.ways.get(gone["name"], {})
        self.gone = self.gone[1 - DIARY:] + [{**gone, "now": now.get("best"), "after": len(now.get("ticks", ())), "farther": now.get("number") not in (None, gone["number"])}]

    @staticmethod
    def farther(new: dict, old: dict | None) -> bool:
        """More was gained; or nothing in both, and the later surprise lies beyond the one before."""
        if old is None or new["best"] > old["best"] + 1e-3 * abs(old["best"]):
            return True
        return new["best"] == old["best"] == 0 and len(new["ticks"]) > len(old["ticks"])

    def meet(self, name: str, family: str, number: int | None, told: dict, along: bool = False) -> dict:
        """What a visit brings home. number: the way it had gone, if it had gone one and has now ended; along: whether it had gone one at all. Gives back what has come of it."""
        old, new, signs = self.ways.get(name), told["way"], {}
        if old is not None and number == old["number"]:
            old["tries"] += 1
            if told["back"]:
                signs["regained"] = np.mean([again for _, again in told["back"]])
            for last, again in told["back"]:
                if again and last >= old["early"]:
                    old["early"] = 2. * last
                elif not again and last <= old["early"]:
                    old["early"] = max(FIRST, .7 * old["early"])
            if told["astray"] or (old["best"] <= 0 and old["tries"] > PATIENCE):               # the world takes another course each time, or nothing ever comes of it
                old = self.ways.pop(name)
                if told["astray"]:
                    self.wild.add(name)
            elif old["early"] >= len(old["ticks"]) and not old["over"]:                        # it is mastered: from now on it goes on from its end again
                old["early"], signs["mastered"] = FIRST, True
        if new is not None and name not in self.wild and self.farther(new, old):
            self.many += 1
            signs["farther"] = old is not None
            tries = 0 if along and new["best"] > 0 else max(old["tries"], 1) if old else 1     # what has just brought more is gone along again first
            self.ways[name] = {**new, "name": name, "family": family, "number": self.many, "tries": tries, "early": FIRST}
            if len(self.ways) > MOST:
                self.ways.pop(max(self.ways, key=lambda n: (self.ways[n]["best"] <= 0, self.ways[n]["tries"], -self.ways[n]["number"])))
        return signs
