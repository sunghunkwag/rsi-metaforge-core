"""Ghosts that run ahead.

Before a hand moves, chance is drawn several times over, and every one of these chances sends out a ghost: a body that lives in the world model alone and goes on moving there as this chance would have it. What
rests upon the hand in the end is the chance whose ghost has come to the best place: nearer to a goal, where more is to be hoped for, or where this body has never stood. So foresight moves the hand long before
there is any instinct, and instinct learns from it to go there by itself. With skills it is the same: a ghost carries each of them through before one is called.

Shapes: K ghosts, n bodies.
"""
from __future__ import annotations

import torch

from .mind import N, Mind

GHOSTS, REACH = 8, 8                    # ghosts of a body, the first of which goes on as the hand does now; and how many moments they run ahead
AWAY = .5                               # a goal is reached at this distance (against what changes within a visit)
NEARER, FRESH = 2., 1.                  # what it counts to come nearer to a goal by the distance at which it is reached; and to stand where one has never been


@torch.no_grad()
def held(mind: Mind, hand, ticks) -> tuple:
    """What a hand will have done that goes on doing the same. hand: what every ghost does in a moment, as the code of a move, (K, n, TOUCH); ticks: how long a moment lasts, (n,). Gives back one code for all of
    it, and how long it takes."""
    far = REACH * ticks
    run = torch.expm1(-far.unsqueeze(1) / mind.tau) / torch.expm1(-ticks.unsqueeze(1) / mind.tau)
    far = far.expand(hand.shape[:2])
    return mind.stretch(hand.unsqueeze(2) * run.unsqueeze(-1), torch.zeros(1, device=hand.device), far), far


@torch.no_grad()
def go(mind: Mind, state: dict, does, far) -> tuple:
    """does, far: the moves of every ghost as one code, (K, n, KNOT), and how long they last, (K, n). Gives back where the ghosts come to on the two lower levels: states and partners, (K, 2, n, slots, pairs)."""
    many = lambda x: x.unsqueeze(0).expand(len(does), *x.shape)                                                                                                                               # noqa: E731
    above = mind.above(state["re"], state["im"], state["want"])
    ends = [mind.foresee(level, many(state["re"][level]), many(state["im"][level]), does, many(above[level]), many(state["read"]), state["links"], far, mind.quicken(state["q"][level])) for level in (0, 1)]
    return tuple(torch.stack([e[i] for e in ends], 1) for i in (0, 1))


@torch.no_grad()
def how_good(mind: Mind, state: dict, re, im, news, aim, weigh) -> tuple:
    """How good it is to be in states whose lower levels are re, im and that are as state says in all else: what may be hoped for there, weighed (n, streams), and how near the goal is. (K, n), and how far it is
    from the goal there, by the distance at which a goal is reached."""
    many = lambda x: x.unsqueeze(0).expand(len(re), *x.shape)                                                                                                                                 # noqa: E731
    s = {key: many(state[key]) for key in ("re", "im", "q", "want", "since", "clock", "read", "hint")}
    s["re"], s["im"] = torch.cat([re, s["re"][:, 2:]], 1), torch.cat([im, s["im"][:, 2:]], 1)
    worth = mind.scale.value(mind.values_of(mind.core(mind.context(s, many(news), many(aim)))))
    away = (re[:, 1].flatten(-2) - aim[:, :N]).square().mean(-1) / (AWAY * mind.spread[1])
    return (worth * weigh).sum(-1) - NEARER * aim[:, N] * away, away
