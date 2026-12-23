"""One mind: the recurrent core with its inner steps, what it foresees, what it values, what it would like to do, and how a stretch of experience changes all of that."""
from __future__ import annotations

import copy
import zlib
from typing import NamedTuple

import torch
import torch.nn as nn
import torch.nn.functional as F

from .core import Core, State, mlp
from .memory import NUMBERS, Response, relations
from .senses import Adapter
from .think import FORESEE, UNDERSTAND, Thought


class Foresight(NamedTuple):
    change: torch.Tensor                                        # [ensemble, batch, embed]: how the code of what is sensed will move, in strides, one per world model
    utility: torch.Tensor
    cost: torch.Tensor
    end: torch.Tensor                                           # logit of the world ending the episode
    noise: torch.Tensor                                         # log of the squared error that has to be expected here


class WorldModels(nn.Module):
    """Several world models on one trunk. They were born different and each has its own part of experience left out, so where they agree, experience has settled the matter."""

    def __init__(self, cfg):
        super().__init__()
        h, e, m = cfg.hidden, cfg.ensemble, cfg.hidden // 2
        self.belief, self.outcome, self.norm = nn.Linear(cfg.belief, h), nn.Linear(cfg.hands * cfg.slot, 2 * h), nn.LayerNorm(h)
        self.one, self.bias = nn.Parameter(torch.randn(e * m, h) / h ** 0.5), nn.Parameter(torch.zeros(e * m))
        self.two = nn.Parameter(torch.randn(e, m, cfg.embed) * 0.5 / m ** 0.5)
        self.rest, self.leave = nn.Linear(h, 4), nn.Linear(h, cfg.embed)
        nn.init.constant_(self.leave.bias, -2.0)
        self.e, self.m = e, m

    def forward(self, belief, outcome, here) -> Foresight:
        """`here`: the code of what is sensed now, in strides. A smooth body moves on from there; after a turn of the head nothing of it is left. Which of the two it is, is foreseen as well."""
        push, gain = self.outcome(outcome).chunk(2, -1)
        h = F.silu(self.norm(self.belief(belief) * (1 + torch.tanh(gain)) + push))
        x = F.silu(F.linear(h, self.one, self.bias)).view(-1, self.e, self.m).transpose(0, 1)
        utility, cost, end, noise = self.rest(h).unbind(-1)
        return Foresight(torch.bmm(x, self.two) - torch.sigmoid(self.leave(h)) * here, utility, cost, end, noise.clamp(-6, 2))


class Mood(NamedTuple):
    """Everything a mind carries from one moment to the next."""
    state: State
    pattern: torch.Tensor                                       # the response pattern so far
    habit: torch.Tensor                                         # the routine so far
    trace: torch.Tensor                                         # what the router did at the last moment
    said: torch.Tensor                                          # the change it foresaw for the next moment
    noise: torch.Tensor                                         # with which error
    ready: torch.Tensor                                         # whether that applies

    def flat(self) -> torch.Tensor:
        return torch.cat([x.flatten(1) for x in (*self.state, *self[1:4])], 1)


class Now(NamedTuple):
    """What reaches the core at one moment (or, with a time axis, during a stretch)."""
    sense: torch.Tensor
    here: torch.Tensor                                          # its code by the slow encoder, whitened, in strides
    moved: torch.Tensor                                         # how that has changed since the last moment
    act: torch.Tensor                                           # the latent action that led here
    told: torch.Tensor                                          # the numbers a response pattern is made of (memory.py)
    utility: torch.Tensor
    cost: torch.Tensor
    first: torch.Tensor
    elapsed: torch.Tensor
    doubt: torch.Tensor

    def at(self, t) -> "Now":
        return Now(*(x[:, t] for x in self))

    def rows(self, n: int) -> "Now":
        return Now(*(x.repeat(n, *[1] * (x.dim() - 1)) for x in self))


class Batch(NamedTuple):
    groups: list                                                # [(socket, slice of rows)]
    sight: list                                                 # one tensor per group
    move: torch.Tensor
    before: torch.Tensor
    numbers: dict
    plan: list
    mood: torch.Tensor
    uid: torch.Tensor


def collate(fragments: list, device) -> tuple:
    """Fragments of any wirings side by side. Returns the batch and the order in which the fragments stand in it."""
    order = sorted(range(len(fragments)), key=lambda i: fragments[i].socket)
    rows, groups, sight, plan = [fragments[i] for i in order], [], [], []
    for socket in sorted({f.socket for f in rows}):
        which = [i for i, f in enumerate(rows) if f.socket == socket]
        groups.append((socket, slice(which[0], which[-1] + 1)))
        sight.append(torch.stack([rows[i].sight for i in which]).to(device))
        plan.append(torch.stack([rows[i].plan for i in which]).to(device))
    numbers = torch.stack([f.numbers for f in rows]).to(device)
    return Batch(groups, sight, torch.stack([f.move for f in rows]).to(device), torch.tensor([f.before for f in rows], device=device), {n: numbers[..., i] for i, n in enumerate(NUMBERS)},
                 plan, torch.stack([f.mood for f in rows]).to(device), torch.tensor([f.uid for f in rows], device=device)), order


class Mind(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        self.cfg = cfg
        self.core, self.thought, self.response, self.world = Core(cfg), Thought(cfg), Response(cfg), WorldModels(cfg)
        self.worth = mlp(cfg.belief, cfg.hidden, 2, out_scale=0.1)                     # delayed utility and delayed cost, apart
        self.urge, self.intent = mlp(cfg.belief, cfg.hidden, cfg.hidden), nn.Linear(cfg.hidden, cfg.act)     # proposals: a wish in the common latent action
        self.bodies = nn.ModuleDict()
        self.register_buffer("swing", torch.ones(()))                                  # how far outcomes swing, for the scale of an advantage
        self.few = 0                                                                   # 0: every operation in the mixture; else only the strongest few

    def meet(self, body) -> bool:
        """A body it has not worn before gets its light wiring. Everything else stays the mind it was."""
        if body.socket in self.bodies:
            return False
        with torch.random.fork_rng(devices=[]):                                        # the same wiring at birth in every copy of the mind
            torch.manual_seed(zlib.crc32(body.socket.encode()))
            self.bodies[body.socket] = Adapter(self.cfg, body).to(next(self.parameters()).device)
        return True

    # -- state of mind
    def born(self, n: int) -> Mood:
        z = lambda *s: next(self.parameters()).new_zeros(n, *s)                        # noqa: E731
        return Mood(self.core.born(n), z(self.response.size), z(self.response.size), z(self.response.trace), z(self.cfg.embed), z(), z())

    def unflat(self, flat) -> Mood:
        c, r, n = self.cfg, self.response, len(flat)
        fast, slow, slots, echo, pattern, habit, trace = flat.split([c.fast, c.slow, c.slots * c.slot, c.echo * (c.act + 1), r.size, r.size, r.trace], 1)
        return Mood(State(fast, slow, slots.view(n, c.slots, c.slot), echo.view(n, c.echo, c.act + 1)), pattern, habit, trace, flat.new_zeros(n, c.embed), flat.new_zeros(n), flat.new_zeros(n))

    # -- one moment
    def surprise(self, mood: Mood, moved):
        """How far off it was, against 1 for having foreseen no change."""
        return (((mood.said - moved) ** 2).mean(-1).clamp(max=4) * mood.ready).detach()

    def moment(self, state: State, routine, now: Now, surprise, noise, steps: int | None = None, hurry: bool = False):
        """An event from outside, and then as much thinking as it asks for."""
        state = self.core.begin(state, now.first)
        state = self.core.event(state, now.sense, now.act, now.utility, now.cost, now.first, now.elapsed)
        unsure = torch.stack([now.doubt, surprise, noise], -1)
        return self.thought(self.core, state, routine, unsure, UNDERSTAND, self.cfg.thoughts if steps is None else steps, self.few, hurry)

    def foresee(self, state, belief, act, elapsed, routine, here) -> Foresight:
        """What would follow, were this move made now."""
        return self.world(belief, self.thought.consider(state.slots, state.echo, belief, act, elapsed, routine, self.few)[0], here)

    def imagined(self, state: State, routine, sense, act, utility, cost, elapsed, noise):
        """An event that did not happen, through the same core. What comes out is never stored."""
        state = self.core.event(state, sense, act, utility, cost, torch.zeros_like(cost), elapsed)
        unsure = torch.stack([torch.zeros_like(noise), torch.zeros_like(noise), noise], -1)
        return self.thought(self.core, state, routine, unsure, FORESEE, self.cfg.thoughts_imagined, self.few)

    def live_through(self, mood: Mood, stretch: Now, act, ahead, over, others: tuple | None = None, hurry: bool = False):
        """A stretch of experience in closed loop. `act`: what was done at every moment; `ahead`: the time until the next one; `over`: 1 where the next moment is a new episode.

        `others`: further readings of the same stretch, side by side with the mind's own: (states to begin from, routines to hold on to), [copies * rows, ...].
        Returns the mood at the end and, for every moment, beliefs, states, the own routine and the traces."""
        rows, wide, fixed = len(act), stretch, None
        if others is not None:
            begin, fixed = others
            copies = 1 + len(fixed) // rows
            none = fixed.new_zeros(len(fixed))
            mood = Mood(State.cat([mood.state, begin]), mood.pattern, mood.habit, mood.trace, torch.cat([mood.said, fixed.new_zeros(len(fixed), self.cfg.embed)]), torch.cat([mood.noise, none]),
                        torch.cat([mood.ready, none]))
            wide, act, ahead, over = stretch.rows(copies), act.repeat(copies, 1, 1), ahead.repeat(copies, 1), over.repeat(copies, 1)
        beliefs, states, routines, traces = [], [], [], []
        for t in range(act.shape[1]):
            now, own = wide.at(t), stretch.at(t)
            surprise = self.surprise(mood, now.moved) * (1 - now.first)
            pattern, habit = self.response(mood.pattern, mood.habit, own.told, surprise[:rows], mood.trace, own.elapsed)
            routine = self.response.routine(habit)
            reading = routine if fixed is None else torch.cat([routine, fixed])
            state, belief, trace = self.moment(mood.state, reading, now, surprise, mood.noise, hurry=hurry)
            with torch.no_grad():
                said = self.foresee(state, belief, act[:, t], ahead[:, t], reading, now.here)
            mine = torch.cat([trace.usage, trace.written, trace.effort[:, None]], -1)[:rows]
            mood = Mood(state, pattern, habit, mine, said.change.mean(0), said.noise, 1 - over[:, t])
            beliefs.append(belief), states.append(state), routines.append(routine), traces.append(trace)
        return mood, torch.stack(beliefs, 1), states, routines, traces

    # -- a batch of fragments
    def prepare(self, slow: "Slow", b: Batch, learn_stats: bool = False):
        """Everything the core will be given, for all rows; and what else the learning rule compares it with."""
        n, t = b.move.shape
        x, sense, codes, here, moved, act, led, scales = b.numbers, [], [], [], [], [], [], []
        for (socket, rows), sight in zip(b.groups, b.sight):
            ad, flat, m, moves = self.bodies[socket], sight.flatten(0, 1), rows.stop - rows.start, b.move[rows]
            with torch.no_grad():
                target = slow.bodies[socket].see(flat)
                if learn_stats:
                    ad.get_used_to(flat, target)
                code = ad.whiten(target).view(m, t, -1)
                if learn_stats:
                    ad.get_used_to_change(code, ad.plain(flat).view(m, t, -1), x["first"][rows])
                here.append(code / ad.stride())
                moved.append(F.pad(here[-1][:, 1:] - here[-1][:, :-1], (0, 0, 1, 0)) * (1 - x["first"][rows])[..., None])
            sense.append(ad.see(flat).view(m, t, -1)), codes.append(code)
            act.append(ad.act(moves)), led.append(ad.act(torch.cat([b.before[rows][:, None], moves[:, :-1]], 1)))
            scales.append(torch.cat([ad.code_mean, ad.spread(), ad.stride()[None]]).expand(m, -1))
        act, code = torch.cat(act), torch.cat(codes)
        led = torch.cat(led) * (1 - x["first"])[..., None]
        told, known, moves = relations(code, led.detach(), x["utility"], x["cost"], x["first"], x["elapsed"])
        return Now(torch.cat(sense), torch.cat(here), torch.cat(moved), led, told, x["utility"], x["cost"], x["first"], x["elapsed"], x["doubt"]), act, code, (known, moves), torch.cat(scales)

    @torch.no_grad()
    def reread(self, slow: "Slow", halves: list):
        """Key and routine of source fragments, as the mind reads them today (going on from what it knew when they began)."""
        batch, order = collate(halves, next(self.parameters()).device)
        stretch, act, *_ = self.prepare(slow, batch)
        ahead = torch.cat([batch.numbers["elapsed"][:, 1:], batch.numbers["elapsed"][:, -1:]], 1)
        mood, *_ = self.live_through(self.unflat(batch.mood), stretch, act, ahead, batch.numbers["last"])
        back = torch.tensor(order).argsort()
        return self.response.key(mood.pattern)[back], self.response.routine(mood.habit)[back]

    def logits(self, belief, socket):
        h = self.urge(belief)
        return self.bodies[socket].wish(h, self.intent(h))


class Codec(nn.Module):
    """The one shared language of the two workers: a few numbers, learned from whether what was heard helps to foresee."""

    def __init__(self, cfg):
        super().__init__()
        self.cfg, self.inputs = cfg, cfg.routine + cfg.key + 3
        self.speak, self.hear = mlp(self.inputs, cfg.hidden // 2, cfg.message), mlp(cfg.message, cfg.hidden // 2, cfg.routine + 1)

    def encode(self, routine, key, doubt, surprise, utility):
        """A routine that serves, the pattern it serves for, what is unresolved, and what it has brought."""
        return torch.tanh(self.speak(torch.cat([routine, key, torch.stack([doubt, surprise, utility], -1)], -1)))

    def decode(self, message):
        """A routine for the listener to try, and how much it should expect of it before any evidence of its own."""
        x = self.hear(message)
        return torch.tanh(x[:, :-1]), F.logsigmoid(x[:, -1])


class Slow(nn.Module):
    """The slowly updated target encoder and the slow values. They are never trained; they follow."""

    def __init__(self, mind: Mind):
        super().__init__()
        self.bodies, self.worth = copy.deepcopy(mind.bodies), copy.deepcopy(mind.worth)
        self.requires_grad_(False)

    def meet(self, mind: Mind, socket: str):
        self.bodies[socket] = copy.deepcopy(mind.bodies[socket]).requires_grad_(False)

    @torch.no_grad()
    def follow(self, mind: Mind, rate: float):
        torch._foreach_lerp_(list(self.bodies.parameters()) + list(self.worth.parameters()), list(mind.bodies.parameters()) + list(mind.worth.parameters()), rate)
