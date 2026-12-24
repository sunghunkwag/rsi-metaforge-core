"""Nothing learned is lost: what a visit changed in the plastic connections, kept with a short fragment of what happened.

Where the present is foreseen badly, some of these are tried on the moments just lived, and the one that foresees them best goes on; others that fit are kept going beside it. Evidence decides, never looks.
What has helped in unrelated worlds is handed to the slow weights, as what every body is born with. When the slow weights have moved on, an entry is learned again from its fragment.
"""
from __future__ import annotations

from collections import Counter

import numpy as np
import torch

MOST, TRY, AGED = 240, 14, 400          # entries; how many are tried at once; updates after which an entry is learned again


class Library:
    def __init__(self):
        self.entries, self.count = {}, 0

    def enter(self, links: np.ndarray, fragment: dict, family: str, now: int):
        """links: the plastic connections at the end of a visit; fragment: a stretch of it, as it lies in memory."""
        self.entries[self.count] = {"links": links.astype(np.float16), "fragment": fragment, "family": family, "made": now, "tried": 0, "helped": {}}
        self.count += 1
        if len(self.entries) > MOST:                                                           # where there are most of a kind, what was tried often and never helped goes first, then what is oldest
            many = Counter(e["family"] for e in self.entries.values())
            crowd = max(many.values())
            self.entries.pop(min((i for i, e in self.entries.items() if many[e["family"]] == crowd), key=lambda i: (sum(self.entries[i]["helped"].values()) * 20 - self.entries[i]["tried"], i)))

    def some(self, dice: np.random.Generator, n: int = TRY) -> list:
        """Entries to try: by chance, those that have helped before more often."""
        ids = list(self.entries)
        if not ids:
            return []
        p = np.array([1. + 2 * len(self.entries[i]["helped"]) for i in ids])
        return [ids[j] for j in dice.choice(len(ids), min(n, len(ids)), replace=False, p=p / p.sum())]

    def helped(self, i: int, family: str):
        if i in self.entries:
            e = self.entries[i]["helped"]
            e[family] = e.get(family, 0) + 1

    def taught(self) -> tuple | None:
        """What has helped in two or more families that are not its own, as one mean and its weight."""
        good = [(e["links"].astype(np.float32), len(set(e["helped"]) - {e["family"]}) - 1) for e in self.entries.values()]
        good = [(x, w) for x, w in good if w > 0]
        if not good:
            return None
        total = sum(w for _, w in good)
        return torch.from_numpy(sum(x * w for x, w in good) / total), min(total / 10, 1.)
