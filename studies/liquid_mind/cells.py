"""The few parts everything is made of: the liquid step, the guard against collapse, the projector, and small helpers.

`SIGReg` is taken from the official code of H-JEPA (github.com/kevinghst/H-JEPA, `h_jepa/loss.py`; MIT License, Copyright (c) 2026 Wancong Zhang, Basile Terver, Mike Rabbat, Yann LeCun,
Randall Balestriero), with fewer directions, random groups of moments in place of one test for every time step, and directions of all widths.

`flow` started from the closed-form cell of ncps (github.com/mlech26l/ncps, `ncps/torch/cfc_cell.py`, mode "pure": `-A * exp(-ts * (|w_tau| + |f|)) * f + A`; Apache License 2.0, Copyright 2022
Mathias Lechner and Ramin Hasani). It was changed: the state itself takes the place of the learned start, the rate is not bounded, and cells come in pairs with a complex rate.
"""
from __future__ import annotations

import math

import torch
import torch.nn as nn
import torch.nn.functional as F


def flow(re, im, goal_re, goal_im, pace, turn, dt):
    """z(t + dt) = goal + exp(-(pace - i turn) dt) (z(t) - goal): one step of any length, exact while the goal holds still. Cells sit in slots (.., slots, pairs); every slot has its own pace."""
    fade, angle = torch.exp(-pace * dt), turn * dt
    c, s = (fade * torch.cos(angle)).unsqueeze(-1), (fade * torch.sin(angle)).unsqueeze(-1)
    u, v = re - goal_re, im - goal_im
    return torch.addcmul(torch.addcmul(goal_re, c, u), s, v, value=-1), torch.addcmul(torch.addcmul(goal_im, c, v), s, u), c, s


def drift(x, goal, rate):
    """The same step for single cells over one moment."""
    return torch.lerp(x, goal, -torch.expm1(-rate))


class SIGReg(nn.Module):
    """Sketched isotropic Gaussian regulariser: samples of a healthy latent look like a standard normal along every direction. Near 0 when healthy, 0.4 when everything is one point.

    A direction that leads through all coordinates sees little more than their mean size, and says nothing when a few of them hold everything and the others hardly move. So some directions lead through all of
    them, some through a few, and some along a single one. And beside those that chance draws there are the very axes along which the latent has been moving lately, the strongest and the weakest: foresight would
    rather give up a direction than fail in it, and only along that direction can be seen that it is about to go."""

    def __init__(self, knots: int = 17, directions: int = 96, through: tuple = (1 << 20, 16, 4, 1)):
        super().__init__()
        self.directions = directions
        self.register_buffer("through", torch.tensor(through).repeat(directions // len(through) + 1)[:directions], persistent=False)
        t = torch.linspace(0, 3, knots, dtype=torch.float32)
        dt = 3 / (knots - 1)
        weights = torch.full((knots,), 2 * dt, dtype=torch.float32)
        weights[[0, -1]] = dt
        window = torch.exp(-t.square() / 2.0)
        self.register_buffer("t", t, persistent=False)
        self.register_buffer("phi", window, persistent=False)
        self.register_buffer("weights", weights * window, persistent=False)

    def forward(self, x, axes, together=None):
        """x: (groups, samples, width); axes: (groups, width, any number). How far from healthy they are along directions drawn by chance, and along these axes. Where several processes compute one update, the test is
        made on the samples of all of them."""
        a = torch.randn(x.size(-1), self.directions, device=x.device)
        if together is not None:
            a = together.mean(a)
        size = a.abs()
        a = a * (size >= size.sort(0, descending=True).values.gather(0, self.through.clamp(max=len(a)).view(1, -1) - 1))    # the largest of its steps, as many as it may lead through
        a = a.div_(a.norm(p=2, dim=0))
        x_t = torch.cat([x @ a, x @ axes], -1).unsqueeze(-1) * self.t
        wave = torch.stack([x_t.cos().mean(-3), x_t.sin().mean(-3)])
        if together is not None:
            wave = together.mean(wave)
        off = ((wave[0] - self.phi).square() + wave[1].square()) @ self.weights
        return off[:, :self.directions].mean(), off[:, self.directions:].mean()


LOUD = 8.                               # so many times the usual spread from the middle is as far as anything counts for the running measure of an encoder


class Projector(nn.Module):
    """How every encoder ends: slot by slot, each slot with weights of its own and a glance at the whole, through a BatchNorm into a free linear layer.

    What comes out is the same in learning as in living: both take the running mean and spread. A part of an update holds a few stretches from a few worlds, and by their own mean and spread the same sight would
    look different every time, and never as it looks to a body. The slope is that of what is really done, too. Were it to run through the mean and spread of the part (batch renormalization), whoever wants all to move
    less would push whatever lies farthest out still farther, because that stretches the spread by which all are divided; but the running spread, by which they really are, follows only fifty updates later, and until
    then the push goes on."""

    def __init__(self, wide_in: int, slots: int, wide_out: int, hidden: int, glance: int = 48):
        super().__init__()
        self.slots, self.per = slots, wide_in // slots
        self.glance = nn.Linear(wide_in, glance)
        self.a = nn.Parameter(torch.randn(slots, self.per + glance, hidden) / math.sqrt(self.per + glance))
        self.norm = nn.BatchNorm1d(slots * hidden, momentum=.002)
        self.b = nn.Parameter(torch.randn(slots, hidden, wide_out) / math.sqrt(hidden))
        self.shift = nn.Parameter(torch.zeros(slots * wide_out))

    def forward(self, x):                                                                      # (rows, wide_in) -> (rows, slots * wide_out)
        n = len(x)
        h = torch.cat([x.view(n, self.slots, self.per), self.glance(x).unsqueeze(1).expand(-1, self.slots, -1)], -1).transpose(0, 1)
        h = torch.bmm(h, self.a.to(h.dtype)).transpose(0, 1).reshape(n, -1).float()
        if self.training:
            o = self.norm
            mean, wide = o.running_mean.clone(), (o.running_var + o.eps).sqrt()
            with torch.no_grad():
                near = h.clamp(mean - LOUD * wide, mean + LOUD * wide)                         # a single stretch louder than anything before would make all others vanish for a long while
                o.running_mean.lerp_(near.mean(0), o.momentum), o.running_var.lerp_(near.var(0), o.momentum)
            h = torch.addcmul(o.bias, (h - mean) / wide, o.weight)
        else:
            h = self.norm(h)
        h = F.gelu(h).view(n, self.slots, -1).transpose(0, 1)
        return torch.bmm(h, self.b).transpose(0, 1).reshape(n, -1) + self.shift


class Column(nn.Module):
    """A small stack of linear layers with smooth gates between them."""

    def __init__(self, *sizes, last: float = 1.0):
        super().__init__()
        self.layers = nn.ModuleList(nn.Linear(a, b) for a, b in zip(sizes[:-1], sizes[1:]))
        with torch.no_grad():
            self.layers[-1].weight.mul_(last)
            self.layers[-1].bias.zero_()

    def forward(self, x):
        for layer in self.layers[:-1]:
            x = F.silu(layer(x))
        return self.layers[-1](x)


def symlog(x):
    return torch.sign(x) * torch.log1p(x.abs())


class Scale(nn.Module):
    """A number told as a spread over fixed marks, so that rare large values do not shake everything else."""

    def __init__(self, top: float = 6., marks: int = 41):
        super().__init__()
        self.top, self.n = top, marks
        self.register_buffer("marks", torch.linspace(-top, top, marks), persistent=False)

    def value(self, logit):
        return (logit.float().softmax(-1) * self.marks).sum(-1)

    def loss(self, logit, x):
        """Cross-entropy against the two marks next to x."""
        at = (x.clamp(-self.top, self.top) + self.top) * ((self.n - 1) / (2 * self.top))
        low = at.floor().clamp(max=self.n - 2)
        up, low = at - low, low.nan_to_num(0.).long()                                          # what is no number stays none, and the update is thrown away instead of life breaking down
        logp = logit.float().log_softmax(-1)
        return -(logp.gather(-1, low.unsqueeze(-1)).squeeze(-1) * (1 - up) + logp.gather(-1, low.unsqueeze(-1) + 1).squeeze(-1) * up)
