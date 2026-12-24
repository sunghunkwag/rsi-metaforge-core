"""Thought as a whole course that settles (after PALM, arXiv 2612.27954).

All states along an imagined course are set free at once, on two levels, with their gaps and impossible jumps, and so are the moves, as mixtures of stretches that can be done, and the length of every step.
They pull one another into place until the course holds together and has brought about what the body wants. It begins with states that were really lived in this visit (arXiv 2612.11606).
"""
from __future__ import annotations

import torch
import torch.nn.functional as F

from .mind import KNOT, SLOTS

STEPS, OUTER, INNER = 4, 8, 4
HOLD, PULL = 40., .1                    # how firmly the course must hold together, and how fast the multipliers follow


def settle(still, re, im, above, read, links, aim, left, codes, lasts, lived, dice: torch.Generator | None = None) -> tuple:
    """re, im: (2, n, S, D), levels 1 and 2 as they are; above: what comes from there to level 2; aim, left: (n, N), (n,), a change on level 1 (see ahead.py), and how much of it has still to be brought about;
    codes, lasts: (n, m, KNOT), (n, m), stretches that can be done;
    lived: (2, 2, n, k, S, D), partners first, states this visit has been through, or None. Gives the codes and spans of the steps, and how far the course still falls apart, against what is usual."""
    n, m = codes.shape[:2]
    dev, weight = re.device, torch.linspace(0, 1, STEPS + 1, device=re.device)[1:]
    size = aim.square().sum(1).clamp_min(1e-9)
    now, goal = torch.stack([re, im]), torch.stack([torch.stack([re[0] + (aim * (left / size).unsqueeze(1)).view(n, SLOTS, -1), re[1]]), im])   # (partner, level, n, S, D): the shortest way there
    amiss = lambda x: (left - ((x[0, 0, -1] - re[0]).flatten(1) * aim).sum(1)).square() / size / aim.shape[1]                                                                                # noqa: E731
    line = now.unsqueeze(2) + (goal - now).unsqueeze(2) * weight.view(1, 1, -1, 1, 1, 1)                 # (partner, level, step, n, S, D)
    if lived is not None:                                                                      # every state of the course begins at the lived one that lies closest to the straight way
        far = (line[0, 0].unsqueeze(2) - lived[0, 0].unsqueeze(0)).square().mean((-1, -2))     # (step, n, k)
        near = far.argmin(-1)
        line[:, :, :-1] = lived[:, :, torch.arange(n, device=dev), near].reshape(line.shape)[:, :, :-1]
    z = line.clone().requires_grad_()
    mix = (.1 * torch.randn(STEPS, n, m, device=dev, generator=dice)).requires_grad_()
    long = torch.log(lasts.mean(1).clamp(2, 60)).expand(STEPS, n).clone().requires_grad_()
    push = torch.optim.Adam([{"params": [z], "lr": .06}, {"params": [mix], "lr": .3}, {"params": [long], "lr": .1}], betas=(.8, .95))
    hold = torch.zeros_like(line)
    first = lambda x: torch.cat([now.unsqueeze(2), x[:, :, :-1]], 2)                                                                                                                     # noqa: E731
    read_, links_, quick = read.repeat(STEPS, 1), links.repeat(STEPS, 1, 1), torch.ones(STEPS * n, SLOTS, device=dev)

    def gaps():
        a = first(z).flatten(2, 3)                                                             # (partner, level, STEPS * n, S, D)
        code = F.layer_norm((mix.softmax(-1).unsqueeze(-1) * codes).sum(2), (KNOT,)).flatten(0, 1)
        dt = long.clamp(0, 5.5).exp().flatten()
        up = still.above(torch.stack([a[0, 0], a[0, 0], a[0, 1]]), torch.stack([a[1, 0], a[1, 0], a[1, 1]]), torch.stack([torch.zeros_like(code), code, torch.zeros_like(code)]))[1]
        out = []
        for i, u in enumerate((up, above.repeat(STEPS, 1))):
            r, s, _ = still.foresee(i + 1, a[0, i], a[1, i], code, u, read_, links_, dt, quick)
            out.append(torch.stack([r, s]))
        return z - torch.stack(out, 1).view_as(z), dt
    with torch.enable_grad():
        for _ in range(OUTER):
            for _ in range(INNER):
                c, dt = gaps()
                end = amiss(z).sum()
                loss = (hold * c).mean((-1, -2)).sum() + HOLD / 2 * c.square().mean((-1, -2)).sum() + 10 * end + .002 * dt.sum()
                push.zero_grad()
                loss.backward()
                push.step()
            with torch.no_grad():
                hold += PULL * HOLD * gaps()[0]
    with torch.no_grad():
        c, _ = gaps()
        loose = (c[0, 0].square().mean((-1, -2)) / still.spread[1]).amax(0) + amiss(z) / still.spread[1]
        code = F.layer_norm((mix.softmax(-1).unsqueeze(-1) * codes).sum(2), (KNOT,))
        return code.transpose(0, 1), long.clamp(0, 5.5).exp().T, loose
