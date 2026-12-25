"""Ghosts that run ahead.

Before a hand moves, chance is drawn several times over, and every one of these chances sends out a ghost: a body that lives in the world model alone and goes on moving there as this chance would have it. What
rests upon the hand in the end is the chance whose ghost has fared best: what it gained on the way, what that cost, whether it would have lived to see the end, and to what place it has come: further on the way to a
goal, where more is to be hoped for, or where this body has never stood. So foresight moves the hand long before there is any instinct, and instinct learns from it to go there by itself. With skills it is the same: a
ghost carries each of them through before one is called.

Goals come from the ghosts as well. A goal is no place but a change: what one ghost has brought about and the others have not. What the body has no hand in, and what comes about by itself, is no part of it.
It is kept as one row, aim, by which every way on the second level is weighed: (y' - y) @ aim is how much of the change has been brought about on the way from y to y', and all of it is 1.

Shapes: K ghosts, n bodies.
"""
from __future__ import annotations

import math

import torch

from .mind import DEED, N, TAU, Mind

FADE, AFTER_END = math.exp(-1 / 100), .3                                                       # how much a tick of waiting costs, and what a new life counts for the old one
GHOSTS, REACH = 8, 8                    # ghosts of a body, the first of which goes on as the hand does now; and how many moments they run ahead
BEYOND = 1.5                            # a goal is this much more than what a ghost has brought about
NEARER, FRESH = 2., 1.                  # what it counts to bring a goal about; and to stand where one has never been


@torch.no_grad()
def held(mind: Mind, hand, ticks, moments: int = REACH) -> tuple:
    """What a hand will have done that goes on doing the same. hand: what every ghost does in a moment, as the code of a move, (K, n, MOVE); ticks: how long a moment lasts, (n,). Gives back one code for all of
    it, with the straight way, and how long it takes."""
    far = moments * ticks
    run = torch.expm1(-far.unsqueeze(1) / mind.tau) / torch.expm1(-ticks.unsqueeze(1) / mind.tau)
    far = far.expand(hand.shape[:2])
    return mind.stretch(hand.unsqueeze(2) * run.unsqueeze(-1), far), far


@torch.no_grad()
def called_for(mind: Mind, aim, ticks, moments: int = REACH):
    """What the goals of bodies call for: a row for each of them, (n, DEED), by which what a finger is known to bring about is weighed. That gives how much of the goal it would bring about if it were held for so many
    moments, as far as this can be told in a straight line."""
    run = torch.expm1(-(moments * ticks).unsqueeze(1) / mind.tau) / torch.expm1(-ticks.unsqueeze(1) / mind.tau)
    return torch.einsum("nt,ntd->nd", run / mind.tau.sqrt(), (aim[:, :N] @ mind.lead[1].T).unflatten(1, (len(TAU), DEED)))


def go(mind: Mind, state: dict, does, far) -> tuple:
    """does, far: the moves of every ghost, with the straight way or as one code alone, (K, n, ..), and how long they last, (K, n). Gives back where the ghosts come to on the two lower levels: states and partners, (K, 2, n, slots, pairs); and how
    they fare on the way there, as the mind tells it, (K, n, ..), and for how long, (K, n)."""
    many = lambda x: x.unsqueeze(0).expand(len(does), *x.shape)                                                                                                                               # noqa: E731
    above = mind.above(state["re"], state["im"], state["want"])
    ends = [mind.foresee(level, many(state["re"][level]), many(state["im"][level]), does, many(above[level]), many(state["read"]), state["links"], far) for level in (0, 1)]
    return *(torch.stack([e[i] for e in ends], 1) for i in (0, 1)), (mind.fares(torch.cat([e[2] for e in ends], -1)), far)


def ask(mind: Mind, state: dict, re, im, news, aim, look):
    """What may be hoped for in states whose lower levels are re, im and that are as state says in all else, as the mind tells it, (K, n, ..). A ghost asks where it has come to, and not where the body stands: the
    plastic connections what this visit has taught of such a place, and look what is written there (see notes.py)."""
    many = lambda x: x.unsqueeze(0).expand(len(re), *x.shape)                                                                                                                                 # noqa: E731
    s = {key: many(state[key]) for key in ("re", "im", "q", "want", "since", "clock")}
    s["re"], s["im"], s["read"] = torch.cat([re, s["re"][:, 2:]], 1), torch.cat([im, s["im"][:, 2:]], 1), mind.listen(state["heed"], look(re, im))
    s["hint"] = mind.lean_on(mind.here(re, im), mind.sheets(state["links"])[:, -1])
    return mind.values_of(mind.core(mind.context(s, many(news), many(aim))))


def how_good(mind: Mind, state: dict, re, im, way: tuple, news, aim, weigh, look) -> tuple:
    """How good it is to come to such states: what is gained and what it costs on the way there, what may be hoped for from there on, as far as it still counts by then and life has not ended before, all weighed
    (n, streams), and how much of the goal has been brought about, (K, n). The latter also by itself; it counts from no particular place, so that it only tells ghosts apart."""
    worth = mind.scale.value(ask(mind, state, re, im, news, aim, look))
    gain, cost, end = way[0].split((mind.scale.n, mind.scale.n, 1), -1)
    worth = worth * (FADE ** way[1] * (1 - (1 - AFTER_END) * end.squeeze(-1).sigmoid())).unsqueeze(-1)
    worth[..., 0] += mind.scale.value(gain)
    worth[..., 1] += mind.scale.value(cost)
    done = (re[:, 1].flatten(-2) * aim[:, :N]).sum(-1) * aim[:, N]
    return (worth * weigh).sum(-1) + NEARER * done, done


@torch.no_grad()
def changes(re) -> tuple:
    """What each of several ghosts has brought about on the second level and the others have not, as goals just beyond it. re: (K, 2, n, slots, pairs) -> (K, n, N), and how large each change was, (K, n)."""
    end = re[:, 1].flatten(-2)
    way = end - end.mean(0)
    large = way.square().sum(-1)
    return way / (BEYOND * large + 1e-4).unsqueeze(-1), large / N
