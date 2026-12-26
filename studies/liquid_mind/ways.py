"""Where the mind has been farthest, so that it can go there again and on from there.

A way is everything that was done in one world, from its beginning up to a moment worth returning to: where most was gained in one life, or, where nothing was gained, where the mind was most surprised. A world
takes the same course again when the same moves are made in it. So some bodies are led along the way together, each in other clothes: quickly at first, seeing only where it leads, and at the pace of life
towards its end. Shortly before the end their hands are let go. What they gain beyond it makes the way longer, for others to go on from there; and the earlier they can be let go without missing the end,
the earlier they are let go the next time.
"""
from __future__ import annotations

import numpy as np

MOST, PATIENCE, FIRST = 400, 12, 4.     # ways that are kept; how often one is gone in vain; and with how many moments to go a hand is let go at first
OFTEN = 1 / 3                           # of the visits to a family in which there are ways


class Ways:
    def __init__(self):
        self.ways, self.many, self.wild = {}, 0, set()                                         # name of a world -> the way in it; how many there have been; worlds that never take the same course again

    def __setstate__(self, kept: dict):
        self.__dict__.update({"wild": set(), **kept})

    def some(self, family: str, dice: np.random.Generator) -> dict | None:
        """Now and then one of the ways in a family: the one that was gone least often since it last became longer."""
        here = [w for w in self.ways.values() if w["family"] == family]
        if not here or dice.random() > OFTEN:
            return None
        return min(here, key=lambda w: w["tries"] + dice.random())

    @staticmethod
    def farther(new: dict, old: dict | None) -> bool:
        """More was gained; or nothing in both, and the later surprise lies beyond the one before."""
        if old is None or new["best"] > old["best"] + 1e-3 * abs(old["best"]):
            return True
        return new["best"] == old["best"] == 0 and len(new["ticks"]) > len(old["ticks"])

    def meet(self, name: str, family: str, number: int | None, told: dict) -> dict:
        """What a visit brings home. number: the way it had gone, if it had gone one. Gives back what has come of it."""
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
            if told["astray"] or old["tries"] > PATIENCE or (old["early"] >= len(old["ticks"]) and not old["over"]):    # the world takes another course each time, or nothing more comes of it, or it is mastered
                old = self.ways.pop(name)
                signs["mastered"] = old["early"] >= len(old["ticks"])
                if told["astray"]:
                    self.wild.add(name)
        if new is not None and name not in self.wild and self.farther(new, old):
            self.many += 1
            signs["farther"] = old is not None
            self.ways[name] = {**new, "name": name, "family": family, "number": self.many, "tries": 0, "early": FIRST}
            if len(self.ways) > MOST:
                self.ways.pop(max(self.ways, key=lambda n: (self.ways[n]["tries"], -self.ways[n]["number"])))
        return signs
