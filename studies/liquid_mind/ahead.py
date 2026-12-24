"""Ghosts that run ahead.

Before a hand moves, chance is drawn several times over, and every one of these chances sends out a ghost: a body that lives in the world model alone and goes on moving there as this chance would have it. What
rests upon the hand in the end is the chance whose ghost has come to the best place: nearer to a goal, where more is to be hoped for, or where this body has never stood. So foresight moves the hand long before
there is any instinct, and instinct learns from it to go there by itself.

Shapes: K ghosts, n bodies.
"""
from __future__ import annotations

import torch

from .mind import N, Mind

GHOSTS, REACH = 8, 8                    # ghosts of a body, the first of which goes on as the hand does now; and how many moments they run ahead
NEARER, FRESH = 2., 1.                  # what it counts to come nearer to a goal by the distance at which it is reached; and to stand where one has never been


@torch.no_grad()
def run_ahead(mind: Mind, places, seat, state: dict, news, aim, weigh, hand, ticks, reached: float) -> tuple:
    """hand: what every ghost does in a moment, as the code of a move, (K, n, TOUCH); ticks: how long a moment lasts, (n,); weigh: how worths are weighed, (n, streams); reached: the distance at which a goal
    counts as reached. Gives back how good the place is to which every ghost has come, (K, n), and how far it is from the goal there, in such distances."""
    k, n = hand.shape[:2]
    far, many = REACH * ticks, lambda x: x.unsqueeze(0).expand(k, *x.shape)                                                                                                                   # noqa: E731
    run = torch.expm1(-far.unsqueeze(1) / mind.tau) / torch.expm1(-ticks.unsqueeze(1) / mind.tau)
    mu = mind.stretch(hand.unsqueeze(2) * run.unsqueeze(-1), torch.zeros(1, device=hand.device), many(far))
    above = mind.above(state["re"], state["im"], state["want"])
    s = {key: many(state[key]) for key in ("re", "im", "q", "want", "since", "clock", "read", "hint")}
    s["re"], s["im"] = s["re"].clone(), s["im"].clone()
    for level in (0, 1):
        s["re"][:, level], s["im"][:, level], _ = mind.foresee(level, many(state["re"][level]), many(state["im"][level]), mu, many(above[level]), s["read"], state["links"], many(far), mind.quicken(state["q"][level]))
    worth = mind.scale.value(mind.values_of(mind.core(mind.context(s, many(news), many(aim)))))
    away = (s["re"][:, 1].flatten(-2) - aim[:, :N]).square().mean(-1) / reached
    fresh = places.fresh(seat, s["re"][:, :2].transpose(0, 1), s["im"][:, :2].transpose(0, 1))
    return (worth * weigh).sum(-1) - NEARER * aim[:, N] * away + FRESH * fresh, away
