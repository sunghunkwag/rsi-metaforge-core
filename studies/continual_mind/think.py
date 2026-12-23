"""Inner steps: a shared bank of transformations, the router that composes them, and a learned decision to stop.

At every inner step the router looks at the question, the belief, how unsure the mind is and the routine it is trying (a vector out of memory). It picks which places to read, which
transformations to apply and where to write the outcome; the outcome goes back into the same core. Which place to use is decided by the router alone: nothing is weighed by how alike two
contents are. No transformation has a name or a meaning given to it.

The same bank answers the question what would follow: the move under consideration lies on the table beside the last few moves, and they reach the world models only through the operations that
are applied to them. So whatever is learned about how situations answer to moves is learned in the shared operations and in the routines that choose what to read and what to do with it. That a
move takes effect only later, for one, comes down to reading another place, and that is the same for every body.
"""
from __future__ import annotations

from typing import NamedTuple

import torch
import torch.nn as nn
import torch.nn.functional as F

from .core import State

UNDERSTAND, FORESEE = 0, 1                                      # the two questions: what is this? what would follow?


class Trace(NamedTuple):
    """What the router did at one moment."""
    usage: torch.Tensor                                         # [batch, ops], each by the chance that it was used
    written: torch.Tensor                                       # [batch, slots]
    effort: torch.Tensor                                        # [batch], expected number of operations
    order: torch.Tensor                                         # [batch, thoughts * ops], the sequence


class Operations(nn.Module):
    """Every operation takes two things that were read and gives one back. Low rank, with a product inside, so that one operand can gate or turn the other."""

    def __init__(self, cfg):
        super().__init__()
        o, r, d = cfg.ops, cfg.op_rank, cfg.slot
        self.shape = o, r, d
        self.take, self.bias = nn.Parameter(torch.randn(o, 2 * r, 2 * d) / d ** 0.5), nn.Parameter(torch.zeros(o, 2 * r))      # one half of the features, and what turns them
        self.give = nn.Parameter(torch.randn(o, r, d) / r ** 0.5)

    def forward(self, pair, mix, few: int = 0):
        """pair: [batch, 2, slot]; mix: [batch, ops]. With `few`, only the strongest few are carried out."""
        o, r, d = self.shape
        if few and few < o:
            mix, which = mix.topk(few, -1)
            mix = mix / mix.sum(-1, keepdim=True)
            x = torch.einsum("bord,bd->bor", self.take[which], pair.flatten(1)) + self.bias[which]
            h = F.silu(x[..., :r]) * (1 + torch.tanh(x[..., r:]))
            return torch.tanh(torch.einsum("bor,bord,bo->bd", h, self.give[which], mix))
        x = F.linear(pair.flatten(1), self.take.view(-1, 2 * d), self.bias.view(-1)).view(-1, o, 2, r)
        h = F.silu(x[:, :, 0]) * (1 + torch.tanh(x[:, :, 1])) * mix[:, :, None]
        return torch.tanh(torch.mm(h.flatten(1), self.give.view(-1, d)))


class Thought(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        self.cfg, self.places = cfg, cfg.slots + 1 + cfg.echo
        self.ops = Operations(cfg)
        self.question, self.turn_no = nn.Embedding(2, cfg.question), nn.Embedding(cfg.thoughts, 8)
        self.look, self.norm = nn.Linear(cfg.belief + cfg.question + 3 + cfg.ops + 8, cfg.hidden), nn.LayerNorm(cfg.hidden)
        self.habit = nn.Linear(cfg.routine, 2 * cfg.hidden)      # how a routine bends the router
        self.parts = [1, cfg.ops, 2 * self.places, cfg.slots, cfg.slot]
        self.route = nn.Linear(cfg.hidden, sum(self.parts))      # whether to stop; which operations; what to read; where to write; how firmly
        self.desk = nn.Linear(cfg.belief, cfg.slot)              # the belief, as one more place to read from
        self.hands = cfg.hands
        self.weigh, self.weigh_norm = nn.Linear(cfg.belief + cfg.act + 1, cfg.hidden), nn.LayerNorm(cfg.hidden)
        self.grip = nn.Linear(cfg.act + 1, cfg.slot)             # the move under consideration (and how long it will last), as a thing to read
        self.handle = nn.Linear(cfg.hidden, cfg.hands * (cfg.ops + 2 * (self.places + 1)))
        with torch.no_grad():
            self.route.bias[0] = -1.0                            # at birth it thinks on more often than not
            self.route.weight[1:1 + cfg.ops + 2 * self.places].mul_(4), self.handle.weight.mul_(4)          # and has its likings among operations and places
            self.handle.bias[cfg.hands * cfg.ops:].view(cfg.hands, 2, -1)[:, 1, -1] = 3.0                   # when a move is considered, one of the two things in each hand is at first that move

    def forward(self, core, state: State, routine, unsure, question: int, steps: int, few: int = 0, hurry: bool = False):
        """Returns the state after thinking (every state on the way, weighed by the chance of stopping there), its belief and the trace. The first operation is always carried out."""
        n, belief = len(routine), core.read(state)
        push, gain = self.habit(routine).chunk(2, -1)
        gain = 1 + torch.tanh(gain)
        asked, before = self.question.weight[question].expand(n, -1), belief.new_zeros(n, self.cfg.ops)
        going, total = belief.new_ones(n, 1), None               # the chance that it is still thinking; what it has settled for so far
        usage, written, effort, order = 0.0, 0.0, 0.0, []
        for i in range(steps):
            h = self.norm(self.look(torch.cat([belief, asked, unsure, before, self.turn_no.weight[i].expand(n, -1)], -1)))
            stop, pick, read, write, hold = self.route(F.silu(h * gain + push)).split(self.parts, -1)
            if i:
                here = going * torch.sigmoid(stop)
                total = [x * here.view(-1, *[1] * (x.dim() - 1)) + (0 if total is None else total[j]) for j, x in enumerate(state)]
                going = going - here
                if hurry and float(going.detach().max()) < 0.05:
                    break
            mix, where = torch.softmax(pick, -1), torch.softmax(write, -1)
            table = torch.cat([state.slots, self.desk(belief)[:, None], self.grip(state.echo)], 1)
            y = self.ops(torch.bmm(torch.softmax(read.reshape(n, 2, self.places), -1), table), mix, few)
            slots = torch.lerp(state.slots, y[:, None].expand_as(state.slots), where[:, :, None] * torch.sigmoid(hold)[:, None])
            state = core.ponder(state._replace(slots=slots), y)
            belief, before = core.read(state), mix
            usage, written, effort = usage + going * mix, written + going * where, effort + going
            order.append(going * mix)
        if total is not None:
            state = State(*(x * going.view(-1, *[1] * (x.dim() - 1)) + total[j] for j, x in enumerate(state)))
            belief = core.read(state)
        order += [before.new_zeros(n, self.cfg.ops)] * (self.cfg.thoughts - len(order))
        return state, belief, Trace(usage, written, effort[:, 0], torch.cat(order, -1))

    def consider(self, slots, echo, belief, act, elapsed, routine, few: int = 0):
        """What would come of a move: several operations side by side, on what is held, on the belief and on the move. Returns their outcomes and which operations they were."""
        n, j, p = len(belief), self.hands, self.places + 1
        push, gain = self.habit(routine).chunk(2, -1)
        move = torch.cat([act, torch.log(elapsed)[:, None]], -1)
        h = self.weigh_norm(self.weigh(torch.cat([belief, move], -1)))
        pick, read = self.handle(F.silu(h * (1 + torch.tanh(gain)) + push)).split([j * self.cfg.ops, 2 * j * p], -1)
        table = torch.cat([slots, self.desk(belief)[:, None], self.grip(torch.cat([echo, move[:, None]], 1))], 1)
        pairs = torch.bmm(torch.softmax(read.reshape(n, 2 * j, p), -1), table).view(n * j, 2, -1)
        mix = torch.softmax(pick.reshape(n * j, -1), -1)
        return self.ops(pairs, mix, few).view(n, -1), mix
