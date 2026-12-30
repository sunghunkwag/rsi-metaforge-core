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

from .kinds import LOOK                                                                        # noqa: F401 - whoever runs ahead asks for it here
from .mind import DEED, HEARD, LAGS, N, SHOWS, TAU, TURNED, Mind

FADE, AFTER_END = math.exp(-1 / 100), .3                                                       # how much a tick of waiting costs, and what a new life counts for the old one
GHOSTS, REACH = 8, 8                    # ghosts of a body, the first of which goes on as the hand does now; and how many moments they run ahead
BEYOND = 1.5                            # a goal is this much more than what a ghost has brought about
NEARER, FRESH = 2., 1.                  # what it counts to bring a goal about; and to stand where one has never been


@torch.no_grad()
def held(mind: Mind, hand, ticks, lasts, moments: int = REACH, late=None) -> tuple:
    """What a hand will have done that goes on doing the same. hand: what every ghost does in a moment, as the code of a move, and what of that shows at once and in each of the moments after, (K, n, HEARD + LAGS * SHOWS);
    ticks: how long a moment lasts, (n,); lasts: how much of its work on what is seen through the hand is left in every trace, (n, len(TAU), MINE); late: what will yet show of the moves before, see still_to_show. Gives
    back one code for all of it, with the straight way, and how long it takes."""
    run, (heard, work) = adds_up(mind, ticks, moments), hand.split((HEARD, LAGS * SHOWS), -1)
    far, way = (moments * ticks).expand(hand.shape[:2]), run @ work.unflatten(-1, (LAGS, SHOWS))
    if late is not None:
        way = way + torch.exp(-(moments - torch.arange(1, LAGS, device=ticks.device)) * ticks.view(-1, 1, 1) / mind.tau.unsqueeze(-1)) @ late
    return mind.stretch(torch.cat([heard.unsqueeze(2) * run[..., :1], mind.left(way, lasts)], -1), far), far


def carried(mind: Mind, press, at, n: int, feel, work, ticks, lasts, late=None) -> tuple:
    """As held, of hands with buttons that change on the way. press: in which of the coming moments each finger is pressed, (K, fingers, moments); at, feel, work: see hands_do."""
    many, moments, traces = len(press), press.shape[-1], len(TAU)
    ago = moments - 1 - torch.arange(moments, device=ticks.device) - torch.arange(LAGS, device=ticks.device).unsqueeze(1)    # how many moments ago it has shown when all of them are over, (LAGS, moments)
    left = torch.exp(-ago.clamp_min(0) * ticks.view(-1, 1, 1, 1) / mind.tau.view(-1, 1, 1)) * (ago >= 0)    # (n, len(TAU), LAGS, moments)
    k, i = torch.nonzero(press.any(-1), as_tuple=True)
    run = torch.einsum("pm,ptlm->ptl", press[k, i].to(left.dtype), left[at[i]])                # of every finger that is pressed at all, (pairs, len(TAU), LAGS)
    to = ((k * n + at[i]).unsqueeze(1) * traces + torch.arange(traces, device=k.device)).flatten()    # one row for every trace of every hand
    said = torch.sparse_coo_tensor(torch.stack([to, i.repeat_interleave(traces)]), run[..., 0].flatten(), (many * n * traces, len(at)), check_invariants=False)
    does = torch.stack([to.repeat_interleave(LAGS), (i.view(-1, 1, 1) * LAGS + torch.arange(LAGS, device=k.device)).expand(-1, traces, -1).flatten()])
    way = torch.sparse_coo_tensor(does, run.flatten(), (many * n * traces, len(at) * LAGS), check_invariants=False) @ work.reshape(len(at) * LAGS, SHOWS)
    way, far = way.view(many, n, traces, SHOWS), (moments * ticks).expand(many, n)
    if late is not None:
        way = way + torch.exp(-(moments - torch.arange(1, LAGS, device=ticks.device)) * ticks.view(-1, 1, 1) / mind.tau.unsqueeze(-1)) @ late
    return mind.stretch(torch.cat([(said @ (feel[:, :HEARD] + feel[:, HEARD:])).view(many, n, traces, HEARD), mind.left(way, lasts)], -1), far), far


def still_to_show(w, work, at, n: int):
    """What the moves of the last moments will yet show in each of the next ones, (n, LAGS - 1, SHOWS): no ghost can undo it. w: how far each of the fingers was turned, and when, as in beat; work: what they are known to
    bring about, (rows, LAGS, SHOWS); at: whose they are."""
    return torch.stack([work.new_zeros(n, SHOWS).index_add(0, at, sum(w[:, TURNED[l - m], None] * work[:, l] for l in range(m, LAGS))) for m in range(1, LAGS)], 1)


def adds_up(mind: Mind, ticks, moments: int):
    """What is left along every trace of something that was done in each of so many moments, if it shows at once, or only so many moments later: (n, len(TAU), LAGS)."""
    return torch.stack([torch.expm1(-((moments - late) * ticks).unsqueeze(1) / mind.tau) for late in range(LAGS)], -1) / torch.expm1(-ticks.unsqueeze(1) / mind.tau).unsqueeze(-1)


def hands_do(one, two, at, n: int, feel, work):
    """What several hands of every body do in a moment, (K, n, HEARD + LAGS * SHOWS). one, two: how far each of them turns every finger, and the square of it, (K, fingers); at: whose finger it is; feel, work: what the moves
    of every finger are like, and what it has been found to bring about."""
    k, i = torch.nonzero(two, as_tuple=True)                                                   # most of them turn few of their fingers
    first, square = (torch.sparse_coo_tensor(torch.stack([k * n + at[i], i]), x[k, i], (len(one) * n, len(at)), check_invariants=False) for x in (one, two))
    return torch.cat([first @ feel[:, :HEARD] + square @ feel[:, HEARD:], first @ work], 1).unflatten(0, (len(one), n))


@torch.no_grad()
def called_for(mind: Mind, aim, ticks, lasts, moments: int = REACH):
    """What the goals of bodies call for: a row for each of them, (n, DEED + LAGS * SHOWS), by which what a finger is known to bring about is weighed; its words come first and have no say. That gives how much of the goal it
    would bring about if it were held for so many moments, as far as this can be told in a straight line."""
    run, wish = adds_up(mind, ticks, moments) / mind.tau.sqrt().unsqueeze(-1), (aim[:, :N] @ mind.lead[1].T).unflatten(1, (len(TAU), DEED + SHOWS))
    wish = mind.left(wish, lasts)
    return torch.cat([torch.zeros_like(wish[:, 0, :DEED]), torch.einsum("ntl,ntd->nld", run, wish[..., DEED:]).flatten(1)], 1)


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
