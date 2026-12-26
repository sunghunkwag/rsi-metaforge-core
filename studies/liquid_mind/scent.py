"""Scent: what the world was like shortly before something was gained.

While it plays, every body keeps a trail of the latents that it has just come through, and wherever something is gained or lost, the trail is laid down: more of what was special about it, or less. What gathers
in a visit is one direction on the second level, a change like any goal (see ahead.py): ghosts follow it, and instinct with them, long before the slow weights know what pays off in this world. It is believed
as far as it has foretold what came afterwards.
"""
from __future__ import annotations

import numpy as np

from .ahead import BEYOND
from .mind import MINE, N

LAG, HOLDS, LASTS = .9, 16, .995        # how fast a trail fades from moment to moment; how many moments one direction is followed before it is drawn anew; and how long what was laid down stays
WARY, HOPED = 32, .06                   # before there is evidence, the scent counts as if it had foretold this well, for so many moments
KEPT = {"usual": N + MINE, "trail": N + MINE, "scent": N + MINE, "foretold": 5}                 # of the latents as the eye shows them by itself, and after them of what is seen through the hand


def blank(seats: int) -> dict:
    return {k: np.zeros((seats, n), np.float32) for k, n in KEPT.items()}


def smell(s: dict, rows, y, by, gain, cost, jump, sure, spread: float) -> tuple:
    """s: what the seats keep; y: latents of the second level now, as the eye shows them by itself and what is seen through the hand, (n, N + MINE); by: how far that is believed; gain, cost: what the last moment
    brought. Gives back the change that is worth bringing about, (n, N), and how far it is believed."""
    usual, trail, scent, told = (s[k][rows] for k in KEPT)                                     # told: moments, utility, its square, what the scent said squared, and both together
    seen = lambda x: np.concatenate([x[:, :MINE] + (x[:, N:] - x[:, :MINE]) * by[:, None], x[:, MINE:N]], 1)    # as the body sees by now                                                                    # noqa: E731
    many, pays = told[:, 0], gain - .5 * cost
    told[:, 1] += (pays - told[:, 1]) / (many + 1)
    told[:, 2] += (np.square(pays - told[:, 1]) - told[:, 2]) / (many + 1)
    odd = ((pays - told[:, 1]) / np.sqrt(told[:, 2] + 1e-6)).clip(-4, 4) * (many > 4)
    laid = seen(scent)
    said = (seen(trail) * laid).sum(1) / (np.sqrt(np.square(laid).sum(1)) + 1e-6)              # what the scent laid down so far makes of the way behind
    told[:, 3] += (np.square(said) - told[:, 3]) / (many + 1)
    told[:, 4] = told[:, 4] * (1 - 1 / (np.minimum(many, 400) + WARY)) + said / np.sqrt(told[:, 3] + 1e-6) * odd / (np.minimum(many, 400) + WARY)
    scent = LASTS * scent + odd[:, None] * trail
    usual += (y - usual) / np.minimum(many + 1, 400)[:, None] * sure[:, None]
    trail = LAG * trail * ~jump[:, None] + (y - usual) * sure[:, None]
    told[:, 0] += 1
    for k, v in zip(KEPT, (usual, trail, scent, told)):
        s[k][rows] = v
    laid = seen(scent)
    size = np.sqrt(np.square(laid).sum(1)) + 1e-6
    trust = (5 * (told[:, 4] + HOPED * WARY / (np.minimum(many, 400) + WARY))).clip(0, 1) * (many > 16) * (size > 1e-3)
    return laid / size[:, None] * trust[:, None] / (BEYOND * np.sqrt(N * .25 * spread)), trust
