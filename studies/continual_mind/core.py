"""The recurrent core: a fast state, a slower state and a bank of latent slots, all in continuous time; and an echo of the last few moves, like the copies of motor commands that run back into the
brain along lines of different delay, so that what happens can be tied to the move that caused it and not only to the last one.

Every state moves by   rate = softplus(rate_net(state, input));  gate = 1 - exp(-rate * elapsed);  state += gate * (candidate - state),
with a rate network of its own, so that the core copes with observations that come at any interval, and learns by itself what to hold and for how long.

Slots exchange information over wires whose strength is set by the whole state (as the thalamus gates traffic between areas of the cortex). Slots are not compared with each other: this
repository holds no such mechanism (AGENTS.md, section 9), and the wiring does the same job.
"""
from __future__ import annotations

from typing import NamedTuple

import torch
import torch.nn as nn
import torch.nn.functional as F


def mlp(*sizes: int, out_scale: float = 1.0) -> nn.Sequential:
    layers = []
    for i, (a, b) in enumerate(zip(sizes[:-1], sizes[1:])):
        layers.append(nn.Linear(a, b))
        if i < len(sizes) - 2:
            layers += [nn.LayerNorm(b), nn.SiLU()]
    with torch.no_grad():
        layers[-1].weight.mul_(out_scale)
        layers[-1].bias.zero_()
    return nn.Sequential(*layers)


class State(NamedTuple):
    """What is going on, as the mind has it: [batch, ...]."""
    fast: torch.Tensor
    slow: torch.Tensor
    slots: torch.Tensor                                         # [batch, slots, slot]
    echo: torch.Tensor                                          # [batch, echo, act + 1]: the last moves, the latest first, each with the log of the time it was given

    def map(self, f) -> "State":
        return State(*(f(x) for x in self))

    def detach(self) -> "State":
        return self.map(torch.Tensor.detach)

    @staticmethod
    def where(mask, a: "State", b: "State") -> "State":
        return State(*(torch.where(mask.view(-1, *[1] * (x.dim() - 1)), x, y) for x, y in zip(a, b)))

    @staticmethod
    def cat(parts: list) -> "State":
        return State(*(torch.cat(x) for x in zip(*parts)))


class TimedCell(nn.Module):
    """One population with its own clock, that is with its own rate network."""

    def __init__(self, size: int, inputs: int, hidden: int, rate):
        super().__init__()
        self.size, self.hidden = size, hidden
        self.first = nn.Linear(size + inputs, size + hidden)             # the rate network, and the first layer of the candidate, side by side in one product
        self.norm, self.candidate = nn.LayerNorm(hidden), nn.Linear(hidden, size)
        with torch.no_grad():
            self.first.weight[:size].mul_(0.3)
            rates = torch.tensor(rate, dtype=torch.float32).reshape(-1).repeat_interleave(-(-size // max(1, torch.tensor(rate).numel())))[:size]
            self.first.bias[:size].copy_(torch.log(torch.expm1(rates)))  # softplus(bias) = rate at birth; several rates: a part of the population for each

    def forward(self, state, x, elapsed):
        rate, h = self.first(torch.cat([state, x], -1)).split([self.size, self.hidden], -1)
        gate = -torch.expm1(-F.softplus(rate) * elapsed)
        return torch.lerp(state, torch.tanh(self.candidate(F.silu(self.norm(h)))), gate)


class Slots(nn.Module):
    """A bank of places that can hold something for a while. Where to write, how long to keep and which wires are open is learned; no place has a meaning given to it."""

    def __init__(self, cfg):
        super().__init__()
        self.k, self.d, self.h = cfg.slots, cfg.slot, cfg.hidden // 2
        self.name = nn.Parameter(torch.randn(cfg.slots, 8) * 0.5)        # so that places can differ at all
        self.context = nn.Linear(cfg.fast + cfg.slow, cfg.hidden)
        self.first, self.norm = nn.Linear(cfg.slot + 8 + cfg.hidden, cfg.slot + 1 + self.h), nn.LayerNorm(self.h)      # rate, where to write, first layer of what to write
        self.what, self.wires, self.take = nn.Linear(self.h, cfg.slot), nn.Linear(cfg.hidden, cfg.slots * cfg.slots), nn.Linear(2 * cfg.slot, 2 * cfg.slot)
        with torch.no_grad():
            self.first.bias[:cfg.slot].fill_(-1.0)
            self.wires.bias.fill_(-2.0)                                  # few wires are open at birth
            self.take.bias[:cfg.slot].fill_(-2.0)
        self.register_buffer("others", 1 - torch.eye(cfg.slots), persistent=False)

    def forward(self, slots, fast, slow, elapsed):
        c, b = F.silu(self.context(torch.cat([fast, slow], -1))), len(slots)
        x = torch.cat([slots, self.name.expand(b, -1, -1), c[:, None].expand(-1, self.k, -1)], -1)
        rate, where, h = self.first(x).split([self.d, 1, self.h], -1)
        chosen = torch.softmax(where, 1) * (self.k * 0.5)
        slots = torch.lerp(slots, torch.tanh(self.what(F.silu(self.norm(h)))), -torch.expm1(-F.softplus(rate) * chosen * elapsed[:, None]))
        open_ = torch.sigmoid(self.wires(c)).view(b, self.k, self.k) * self.others
        heard = torch.bmm(open_, slots) / (1 + open_.sum(-1, keepdim=True))
        mix, news = self.take(torch.cat([slots, heard], -1)).chunk(2, -1)
        return torch.lerp(slots, torch.tanh(news), torch.sigmoid(mix) * -torch.expm1(-elapsed)[:, None])


class Core(nn.Module):
    """One moment of the shared core. The same weights run on events from outside and on the mind's own inner steps."""

    def __init__(self, cfg):
        super().__init__()
        self.cfg = cfg
        held = cfg.slots * cfg.slot
        self.outside = nn.Linear(cfg.embed + cfg.act + 4 + held, cfg.hidden)     # sense, last action, utility, cost, whether an episode begins, log of the elapsed time; and what it holds
        self.inside = nn.Linear(cfg.slot + held, cfg.hidden)                     # the outcome of an operation of its own; and what it holds
        self.norm = nn.LayerNorm(cfg.hidden)
        self.fast = TimedCell(cfg.fast, cfg.hidden + cfg.slow, cfg.hidden, rate=1.2)
        self.slow = TimedCell(cfg.slow, cfg.fast, cfg.hidden, rate=0.05)
        self.slots = Slots(cfg)
        self.look, self.look_norm = nn.Linear(cfg.fast + cfg.slow + held + cfg.echo * (cfg.act + 1), cfg.belief), nn.LayerNorm(cfg.belief)
        self.fast0, self.slow0 = nn.Parameter(torch.zeros(cfg.fast)), nn.Parameter(torch.zeros(cfg.slow))
        self.slots0 = nn.Parameter(torch.randn(cfg.slots, cfg.slot) * 0.1)

    def born(self, b: int) -> State:
        return State(torch.tanh(self.fast0).expand(b, -1), torch.tanh(self.slow0).expand(b, -1), torch.tanh(self.slots0).expand(b, -1, -1), self.fast0.new_zeros(b, self.cfg.echo, self.cfg.act + 1))

    def begin(self, state: State, first) -> State:
        """A new episode: events and bindings start afresh, the slow state goes on, since the rules of the field may still hold."""
        if not bool(first.any()):
            return state
        new = self.born(len(first))
        return State.where(first.bool(), new._replace(slow=state.slow), state)

    def _move(self, state: State, x, elapsed) -> State:
        elapsed = elapsed.view(-1, 1)
        fast = self.fast(state.fast, torch.cat([F.silu(self.norm(x)), state.slow], -1), elapsed)
        slow = self.slow(state.slow, fast, elapsed)
        return State(fast, slow, self.slots(state.slots, fast, slow, elapsed), state.echo)

    def event(self, state: State, sense, action, utility, cost, first, elapsed) -> State:
        """Something happened in the world."""
        time = torch.log(elapsed)[:, None]
        x = torch.cat([sense, action, utility[:, None], cost[:, None], first[:, None], time, state.slots.flatten(1)], -1)
        echo = torch.cat([(torch.cat([action, time], -1) * (1 - first)[:, None])[:, None], state.echo[:, :-1]], 1)
        return self._move(state._replace(echo=echo), self.outside(x), elapsed)

    def ponder(self, state: State, outcome, elapsed: float = 1.0) -> State:
        """The mind has worked something out by itself."""
        return self._move(state, self.inside(torch.cat([outcome, state.slots.flatten(1)], -1)), torch.full((len(outcome),), elapsed, device=outcome.device))

    def read(self, state: State):
        return F.silu(self.look_norm(self.look(torch.cat([state.fast, state.slow, state.slots.flatten(1), state.echo.flatten(1)], -1))))
