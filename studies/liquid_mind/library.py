"""Nothing learned is lost: what a visit changed in the plastic connections, kept with a short fragment of what happened.

Where the present is foreseen badly, some of these are tried on the moments just lived. Every sheet answers for itself: for each level, and for what is hoped for, the entry goes on that did better than what the
body has, beyond doubt; so a body may go on with the quick things of one world and the slow things of another. Others that fit are kept going beside it. Evidence decides, never looks.
What has helped in unrelated worlds is handed to the slow weights, as what every body is born with. When the slow weights have moved on, an entry is learned again from its fragment.
"""
from __future__ import annotations

from collections import Counter

import numpy as np
import torch

from .mind import SHEETS

MOST, TRY, AGED = 240, 14, 400          # entries; how many are tried at once; updates after which an entry is learned again
DOUBT = 3.5                             # by how many times what chance would do an entry must be better, being the best of many


def lead(err: np.ndarray) -> tuple:
    """err: (parts of a stretch, tries), what the body has first. How much of its error is left with each, and by how many times what chance would do it was better."""
    better = err[:, :1] - err
    return err.sum(0) / max(float(err[:, 0].sum()), 1e-6), better.mean(0) / (better.std(0, ddof=1) / np.sqrt(len(err)) + 1e-9)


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

    def helped(self, i: int, family: str, sheet: int):
        if i in self.entries:
            e = self.entries[i]["helped"]
            e[family, sheet] = e.get((family, sheet), 0) + 1

    def taught(self) -> tuple | None:
        """For every sheet, what has helped in two or more families that are not its own, as one mean and its weight."""
        if not self.entries:
            return None
        total = np.zeros(next(iter(self.entries.values()))["links"].shape, np.float32)
        weight = np.zeros_like(total)
        for e in self.entries.values():
            for s in {s for _, s in e["helped"]}:
                w = len({f for f, q in e["helped"] if q == s} - {e["family"]}) - 1
                if w > 0:
                    part = slice(s * len(total) // SHEETS, (s + 1) * len(total) // SHEETS)
                    total[part] += w * e["links"][part]
                    weight[part] += w
        if not weight.any():
            return None
        return torch.from_numpy(total / np.maximum(weight, 1)), torch.from_numpy(np.minimum(weight / 10, 1))
