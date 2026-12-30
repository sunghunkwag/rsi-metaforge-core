"""Looks: whenever several hands were tried out from one and the same place, what each of them was, where that was, and what it brought. Visit by visit, in the order in which they came.

Which hand pays a body finds out anew in every world. How that is best found out is the same in all of them, and so it can be learned: from what was tried before in a visit the next look can be told, and it shows at once
how much was made of it. Here lies what such lessons are taken from.
"""
from __future__ import annotations

import numpy as np

from .kinds import AT_FIRST, BY_HAND

BODIES, ROOM = 2500, 1.2e8              # so many visits of a body and its copies are kept, and so many bytes of them; what gives way is drawn by chance, so that old and new stay mixed
KEPT = {"age": np.int32, "copy": np.int8, "ticks": np.float16, "hands": np.int16, "worth": np.float16, "until": np.float16, "over": bool, "place": np.float16, "kinds": np.int8}


def size_of(one: dict) -> int:
    return sum(v.nbytes for v in one.values() if isinstance(v, np.ndarray))


class Looks:
    def __init__(self):
        self.kept = []

    def add(self, name: str, family: str, joints: int, fingers: int, chapter: int, looks: list, dice: np.random.Generator):
        """looks: in the order in which they came, {age: how long the body had been there; copy: which of its copies it was; ticks; hands: which finger each hand presses, (hands,), or in every moment, (hands, LOOK), or which of its
        turns every joint takes, (hands, joints); worth, until: what each has brought, in all and until its life ended; over: whether it did; place: what the mind saw there, (levels, numbers); kinds: of what kind every hand was (kinds.py), (hands,)}."""
        if len(looks) < 2:                                                                     # the first tells what the next will bring
            return
        first = min((int(x["age"]) for x in looks), default=0)
        looks = [x if "kinds" in x else {**x, "kinds": AT_FIRST if x["age"] == first else BY_HAND} for x in looks]    # a visit may have begun when all of them were chosen by a rule written by hand
        one = {k: np.stack([x[k] for x in looks]).astype(kind) for k, kind in KEPT.items()}
        one["hands"] = one["hands"].astype(np.uint8) if one["hands"].ndim == 3 else one["hands"]
        one = {"name": name, "family": family, "joints": joints, "fingers": fingers, "chapter": chapter, **one}
        self.kept.append(one)
        much = self.size()
        while len(self.kept) > BODIES or much > ROOM and len(self.kept) > 1:                   # the newest quarter stays
            much -= size_of(self.kept.pop(int(dice.integers(max(len(self.kept) * 3 // 4, 1)))))

    def some(self, dice: np.random.Generator, many: int = 8, long: int = 32) -> list:
        """Some of these visits by chance, each from its beginning and no longer than so many looks at one time."""
        out = []
        for i in dice.permutation(len(self.kept))[:many].tolist():
            one = self.kept[i]
            ages = np.unique(one["age"])
            until = one["age"] <= ages[min(long, len(ages)) - 1]
            kinds = one.get("kinds")
            if kinds is None:                                                                  # from when all of them were chosen by a rule written by hand
                kinds = np.where((one["age"] == ages[0])[:, None], AT_FIRST, BY_HAND)
            out.append({"joints": one["joints"], "fingers": one["fingers"], "kinds": kinds[until], **{k: one[k][until] for k in ("age", "hands", "worth")}})
        return out

    def size(self) -> int:
        return sum(map(size_of, self.kept))
