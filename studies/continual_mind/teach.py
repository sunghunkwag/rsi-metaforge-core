"""How two workers become one mind: each tells what it foresees for the same real fragments, and the shared core learns to foresee both, each in its own context.

Nothing is compared inside the heads. Both workers and the shared core speak about what can be observed (the next sight, utility, cost, the end of an episode), about moves and about worth, so
their codes may drift apart in between. Whoever foresaw better what really followed counts for more. Where the two are equally right and yet differ, both stay: the shared core is given the
routine of each and has to foresee as that worker did under it.
"""
from __future__ import annotations

import torch
import torch.nn.functional as F

from .core import State
from .mind import Batch, Mind, Slow


def observable(mind: Mind, batch: Batch, code, change, scales, times: slice):
    """The next sights that foreseen changes stand for, and those that really came: one tensor per group, [copies * rows, time, numbers], in units of how much a sight usually changes in one moment.
    `change`: [copies * n, time, embed], for the moments `times`."""
    n, embed = len(batch.move), mind.cfg.embed
    copies = len(change) // n
    now = code[:, times].repeat(copies, 1, 1)
    ahead, shown, truth = now + change * scales[:, 2 * embed:].repeat(copies, 1)[:, None], [], []
    for (socket, rows), sight in zip(batch.groups, batch.sight):
        ad, which = mind.bodies[socket], torch.cat([torch.arange(rows.start, rows.stop, device=code.device) + c * n for c in range(copies)])
        plain, unit = ad.plain(sight.flatten(0, 1)).view(*sight.shape[:2], -1), ad.sight_step.clamp_min(1e-4).sqrt()
        here = plain[:, times].repeat(copies, 1, 1)
        shown.append(ad.next_sight(here.flatten(0, 1), now[which].flatten(0, 1), ahead[which].flatten(0, 1)).view(*here.shape) / unit)
        truth.append(plain[:, times.start + 1:times.stop + 1] / unit)
    return shown, truth


@torch.no_grad()
def lesson(mind: Mind, slow: Slow, batch: Batch, recalled=None) -> dict:
    """What this mind foresees for the later half of every fragment after living through the earlier one: with its own reading, or with one out of its memory where that does better."""
    n, t = batch.move.shape
    h, x, over = t // 2, batch.numbers, batch.numbers["last"]
    stretch, act, code, _, scales = mind.prepare(slow, batch)
    ahead = torch.cat([x["elapsed"][:, 1:], x["elapsed"][:, -1:]], 1)
    part = lambda a, b: type(stretch)(*(y[:, a:b] for y in stretch))                    # noqa: E731
    mood, *_ = mind.live_through(mind.unflat(batch.mood), part(0, h), act[:, :h], ahead[:, :h], over[:, :h])
    routine = mind.response.routine(mood.habit)
    if callable(recalled):
        recalled = recalled(mind.response.key(mood.pattern))
    others = None if recalled is None else (mood.state, recalled)
    copies = 1 if others is None else 2
    _, belief, states, routines, _ = mind.live_through(mood, part(h, t), act[:, h:], ahead[:, h:], over[:, h:], others)
    reading = torch.stack(routines, 1) if others is None else torch.cat([torch.stack(routines, 1), recalled[:, None].expand(-1, t - h, -1)])
    held, wide = State(*(torch.stack(y[:-1], 1).flatten(0, 1) for y in zip(*states))), lambda y: y.repeat(copies, *[1] * (y.dim() - 1))
    f = mind.foresee(held, belief[:, :-1].flatten(0, 1), wide(act[:, h:-1]).flatten(0, 1), wide(ahead[:, h:-1]).flatten(0, 1), reading[:, :-1].flatten(0, 1),
                     wide(stretch.here[:, h:-1]).flatten(0, 1))
    grid = lambda y: y.view(copies, n, h - 1, *y.shape[1:])                             # noqa: E731
    change, utility, cost, end = f.change.mean(0).view(copies * n, h - 1, -1), grid(f.utility), grid(f.cost), grid(torch.sigmoid(f.end))
    later = slice(h, t - 1)
    shown, truth = observable(mind, batch, code, change, scales, later)
    ok = 1 - over[:, h:-1]
    gap = [((s.view(copies, -1, *s.shape[1:]) - y) ** 2).mean(-1) for s, y in zip(shown, truth)]
    error = torch.cat(gap, 1) + 2 * ((utility - x["utility"][:, h + 1:]) ** 2 + (cost - x["cost"][:, h + 1:]) ** 2)
    error = (error * ok).sum(-1) / ok.sum(-1).clamp_min(1)                               # [copies, n]
    best = error.argmin(0)
    line = torch.arange(n, device=best.device)
    choose = lambda y: y[best, line]                                                     # noqa: E731
    wishes = [F.softmax(mind.logits(belief.view(copies, n, t - h, -1)[best[rows], line[rows]], socket), -1) for socket, rows in batch.groups]
    out = {"routine": routine if recalled is None else torch.where(best[:, None] == 0, routine, recalled), "error": choose(error), "utility": choose(utility), "cost": choose(cost), "end": choose(end),
           "seen": [s.view(copies, -1, *s.shape[1:])[best[rows], line[:rows.stop - rows.start]].half() for s, (_, rows) in zip(shown, batch.groups)], "wish": wishes,
           "worth": choose(mind.worth(belief).view(copies, n, t - h, 2)), "recalled": best}
    return out


def merge_lessons(lessons: list, retained: dict) -> list:
    """The two workers' lessons; where the shared core itself, as it was before, foresees better than both, it takes the place of the worse one."""
    a, b = lessons
    better = retained["error"] < torch.minimum(a["error"], b["error"])
    out, start = [], 0
    for mine, other in ((a, b), (b, a)):
        swap = better & (mine["error"] >= other["error"])
        new = {k: torch.where(swap.view(-1, *[1] * (v.dim() - 1)), retained[k], v) for k, v in mine.items() if torch.is_tensor(v)}
        for k in ("seen", "wish"):
            new[k], start = [], 0
            for x, y in zip(mine[k], retained[k]):
                s = swap[start:start + len(x)].view(-1, *[1] * (x.dim() - 1))
                new[k].append(torch.where(s, y.to(x.dtype), x))
                start += len(x)
        out.append(new)
    return out


def distil(mind: Mind, batch: Batch, code, scales, foreseen: dict, belief, lessons: list, over):
    """How far the shared core is from what the teachers foresee: under each teacher's routine from that teacher, and with retrieval masked (its own reading alone) from whoever was right.

    `foreseen`: change, utility, cost, end of the later half, [3 * n, h - 1, ...]; `belief`: [3 * n, h, belief]; the first n rows are its own reading, the others hold the teachers' routines."""
    n, t = batch.move.shape
    h = t // 2
    later, ok = slice(h, t - 1), 1 - over[:, h:-1]
    error = torch.stack([y["error"] for y in lessons])                                   # [teachers, n]
    trust = torch.softmax(-error / (0.1 * error.min(0).values + 0.02), 0)                # who foresaw what really came
    shown, _ = observable(mind, batch, code, foreseen["change"], scales, later)
    worth, total = mind.worth(belief).view(3, n, t - h, 2), 0.0
    line = lambda name: foreseen[name].view(3, n, h - 1)                                 # noqa: E731
    going = 1 - over[:, h:]
    for reading in range(3):
        if reading:
            weight, aim = trust[reading - 1], lessons[reading - 1]
            take = lambda k: aim[k]                                                      # noqa: E731, B023
            parts = lambda k, i, rows: aim[k][i].float()                                 # noqa: E731, B023
        else:
            weight = torch.ones(n, device=error.device)
            take = lambda k: sum(trust[w].view(-1, *[1] * (lessons[w][k].dim() - 1)) * lessons[w][k] for w in range(2))              # noqa: E731
            parts = lambda k, i, rows: sum(trust[w][rows].view(-1, 1, 1) * lessons[w][k][i].float() for w in range(2))              # noqa: E731
        loss = 2 * ((line("utility")[reading] - take("utility")) ** 2 + (line("cost")[reading] - take("cost")) ** 2)
        loss = loss + 0.5 * F.binary_cross_entropy_with_logits(line("end")[reading], take("end"), reduction="none")
        loss = ((loss * ok).sum(1) / ok.sum(1).clamp_min(1) * weight).mean()
        loss = loss + ((F.smooth_l1_loss(worth[reading], take("worth"), reduction="none", beta=0.5).sum(-1) * going).mean(1) * weight).mean()
        for i, (socket, rows) in enumerate(batch.groups):
            m = rows.stop - rows.start
            gap = ((shown[i].view(3, m, h - 1, -1)[reading] - parts("seen", i, rows)) ** 2).mean(-1)
            loss = loss + 0.5 * ((gap * ok[rows]).sum(1) / ok[rows].sum(1).clamp_min(1) * weight[rows]).sum() / n
            aimed = parts("wish", i, rows).clamp_min(1e-6)
            logp = F.log_softmax(mind.logits(belief.view(3, n, t - h, -1)[reading][rows], socket), -1)
            loss = loss + 0.3 * (((aimed * (torch.log(aimed) - logp)).sum(-1) * going[rows]).mean(1) * weight[rows]).sum() / n
        total = total + loss / 3
    return total


@torch.no_grad()
def weigh_changes(before: dict, after: list, matter: list) -> dict:
    """One candidate for the core to start from: every number moves as the workers moved it, each worker counting by how much that number mattered to it (its mean squared gradient). It is used
    only if it foresees the common observations best."""
    out, level = {}, [sum(float(v.sum()) for v in m.values()) / max(1, sum(v.numel() for v in m.values())) + 1e-30 for m in matter]          # so that the louder worker does not drown the other
    for name, old in before.items():
        moved = [a.get(name, old) - old for a in after]
        if not old.is_floating_point():
            out[name] = old.clone()
            continue
        weights = [m[name] / x + 1e-6 if name in m else torch.full_like(old, 1e-6) for m, x in zip(matter, level)]
        if all(name not in m for m in matter):                   # running means and other numbers without a gradient: from the one in which they have moved
            weights = [w * (1 + 1e8 * d.abs()) for w, d in zip(weights, moved)]
        out[name] = old + sum(w * d for w, d in zip(weights, moved)) / sum(weights)
    return out

