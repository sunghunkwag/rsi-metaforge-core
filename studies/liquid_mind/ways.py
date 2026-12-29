"""Where the mind has been farthest, so that it can go there again and on from there.

A way is everything that was done in one world, from its beginning up to a moment worth returning to: where most was gained in one life, or, where nothing was gained, where the mind was most surprised. A world
takes the same course again when the same moves are made in it. So some bodies are led along the way together, each in other clothes: quickly at first, seeing only where it leads, and at the pace of life
towards its end. Their hands are let go shortly before the end or at the very end. What they gain beyond it makes the way longer, for others to go on from there, and that is done first; and the earlier they
can be let go without missing the end, the earlier they are let go the next time. No way on which something was gained is ever forgotten.

Some ways are undertakings: what has just brought more is gone again and again, always by some bodies, until it brings nothing any more several times in a row. Then another one is taken up.
"""
from __future__ import annotations

import numpy as np

MOST, PATIENCE, FIRST = 4000, 12, 4.    # ways that are kept, some five kilobytes each; how often one is gone in vain on which nothing was ever gained; and with how many moments to go a hand is let go at first
OFTEN, DIARY = 1 / 3, 5000              # of the visits to a family in which there are ways; and how many goings are written down
UNDER, VAIN = 16, 6                     # undertakings at one time, no two in one family; and how often in a row one is gone in vain before it is put down


class Ways:
    def __init__(self):
        self.ways, self.many, self.wild, self.gone = {}, 0, set(), []                          # name of a world -> the way in it; how many there have been; worlds that never take the same course again; what came of every going
        self.trips = []                                                                        # what came of every spell of a scout
        self.under = {}                                                                        # undertakings: how often each was gone, how often in vain since it last brought more, since when, and how far the way led then

    def __setstate__(self, kept: dict):
        self.__dict__.update({"wild": set(), "gone": [], "under": {}, "trips": [], **kept})

    def some(self, family: str, dice: np.random.Generator, busy: set = frozenset()) -> dict | None:
        """Now and then one of the ways in a family that nobody is on: first of all one that has just brought more, then the one that was gone in vain least often. busy: the worlds in which somebody is who has gone one."""
        here = [w for w in self.ways.values() if w["family"] == family and w["name"] not in busy]
        if not here or dice.random() > OFTEN:
            return None
        return min(here, key=lambda w: w["tries"] + dice.random())

    def undertaking(self, chapter: int, busy: set, fits) -> dict | None:
        """An undertaking that nobody is on. Where there is room for more of them, what has just brought more becomes one. fits: whether there is room for a way's world now."""
        self.under = {n: u for n, u in self.under.items() if n in self.ways}
        held = {self.ways[n]["family"] for n in self.under}
        for w in sorted((w for w in self.ways.values() if w["tries"] == 0 and w["best"] > 0 and w["name"] not in self.under), key=lambda w: -w["number"]):
            if len(self.under) < UNDER and w["family"] not in held:
                self.under[w["name"]] = {"gone": 0, "vain": 0, "since": chapter, "from": w["best"], "long": len(w["ticks"])}
                held.add(w["family"])
        return next((self.ways[n] for n in sorted(self.under, key=lambda n: self.under[n]["gone"]) if n not in busy and fits(self.ways[n])), None)

    def come(self, gone: dict, way: dict | None):
        """Writes down what has come of a visit that had gone a way: how far it has come itself, whatever others have found meanwhile. way: the farthest that it has gone."""
        u = self.under.get(gone["name"])
        farther = way is not None and self.farther(way, {"best": gone["best"], "ticks": range(gone["long"])})
        self.gone = self.gone[1 - DIARY:] + [{**gone, "now": way["best"] if farther else gone["best"], "after": len(way["ticks"]) if farther else gone["long"], "farther": farther}]
        if u is not None and gone["stretches"]:
            u["gone"], u["vain"] = u["gone"] + 1, 0 if farther else u["vain"] + 1
            if u["vain"] >= VAIN:
                del self.under[gone["name"]]

    def found(self, name: str, family: str, way: dict) -> bool:
        """What a scout brings home. Whether nobody has been farther there."""
        if name in self.wild or not self.farther(way, self.ways.get(name)):
            return False
        self.many += 1
        self.ways[name] = {**way, "name": name, "family": family, "number": self.many, "tries": 0, "early": FIRST, "scout": True}
        if name in self.under:
            self.under[name]["vain"] = 0
        return True

    def kin(self, name: str, family: str, dice: np.random.Generator, many: int = 4) -> tuple:
        """Moves that have brought something in other worlds of this family where hands are the same: a scout may try pieces of them."""
        here = self.ways.get(name)
        some = [w["log"] for n, w in sorted(self.ways.items()) if w["family"] == family and n != name and w["best"] > 0 and w["players"] == 1 and (here is None or w["log"].dtype == here["log"].dtype and w["log"].shape[1:] == here["log"].shape[1:])]
        return tuple(some[i][-1024:] for i in dice.permutation(len(some))[:many])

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
            self.ways[name] = {**new, "name": name, "family": family, "number": self.many, "tries": tries, "early": FIRST, "scout": "in part" if along and old and old.get("scout") else False}    # whether it began as a scout's
            if len(self.ways) > MOST:
                self.ways.pop(max(self.ways, key=lambda n: (self.ways[n]["best"] <= 0, self.ways[n]["tries"], -self.ways[n]["number"])))
        return signs
