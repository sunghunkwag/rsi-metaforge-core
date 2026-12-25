"""The slow weights of the mind and what happens in one moment.

A moment: what the body just did is read off the codes of the fingers it used; every level foresees its own latent from its last anchor, over the time that has passed and the moves made since; what it
sees corrects the state; surprise says how fast. One small liquid cell does all of it, on every level, for one moment or for five hundred. Living and learning call the very same `beat`.

Beside the slow weights every body has thin sheets of plastic connections, one for every level and one for hope. They add to what is foreseen and to what is done, and all of them change at every moment by one
shared law, itself a small liquid cell that is only told what passed through, what was not foreseen, and how utility moved. While surprise rewrites them, what goes on by itself in a level goes quiet where it was
surprised, and comes back in the moments after that: what comes in is taken in all the faster, but a wrong lesson does not run on through the loop while it is still being learned. And every body writes notes
for itself and for all others at the places it comes through (see notes.py), and reads what lies where it stands, through gates set by its own state.

Between two moments the core may run on by itself, as far as it finds that worthwhile, through a bank of nameless inner operations; one of them asks the world model what a stretch of moves would lead to.
Such a stretch, one code, is also what a skill is: it can be called like a finger, holds for as long as it lasts, and may call others.

Shapes: L levels, B bodies, S slots of D pairs each, N = S * D.
"""
from __future__ import annotations

import math

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.checkpoint import checkpoint

from .cells import Column, Projector, Scale, drift, flow
from .worlds import FINGERS, PIECE, WHERE

LEVELS, SLOTS, PAIRS = 3, 16, 8
N = SLOTS * PAIRS
WIDE = 256                              # the hidden layer of the liquid cell, and the core that moves are drawn from
GIVE = 24                               # what one piece gives to a slot
SIGHT = SLOTS * GIVE
CODE, SIGN = 16, 8                      # what a finger has turned out to do, and a mark without meaning that tells untried fingers apart
TOUCH, KNOT = 32, 16                    # a move as the levels hear of it, and a stretch of moves as one code
TAU = (1., 6., 40., 250.)               # how long the traces of moves last
NEWS = 8
HAND = 48
NOTE, GIVEN = 32, 2                     # what the mind writes down for itself at a place; and what the world gave there and took
READ = NOTE + 2 * GIVEN                 # what a body makes of all that lies where it stands: of the notes, and of what was given to itself and to all
SHEETS, WAYS, KEYS = LEVELS + 1, 16, 16  # plastic connections: a thin sheet for every level and one for hope, each from its keys to its ways out
PLASTIC, LINKS = 4, SHEETS * WAYS * KEYS  # numbers in the state of a connection, and how many of them a body has
TOLD = PLASTIC + 6                      # what the law is told of each
OPS, WAIST, DEEP = 12, 16, 6            # inner operations, how wide each of them is, and the most inner steps between two moments
OFFER = 8                               # skills within reach of a body
STREAMS = 4                             # utility, cost, what can still be learned, own goals
SWIFT = 30.                             # by how much faster than one weight among many a number learns that stands alone
VALUES = torch.linspace(-1, 1, 9)       # how far a joint can be turned
CONTEXT = LEVELS * (2 * N + KNOT + SLOTS + 2) + NEWS + WAYS + READ + N + 1


class Ajar(torch.autograd.Function):
    """A gate that is never quite shut and never quite open, and so always feels which way it should go. An ordinary one that has once shut tightly stays shut for good."""

    @staticmethod
    def forward(ctx, x):
        gate = torch.sigmoid(x.clamp(-3, 3))
        ctx.save_for_backward(x, gate)
        return gate

    @staticmethod
    def backward(ctx, g):
        x, gate = ctx.saved_tensors
        return g * gate * (1 - gate) * ~(((x > 3) & (g < 0)) | ((x < -3) & (g > 0)))          # but nothing pushes it any further beyond the end


class Mind(nn.Module):
    def __init__(self):
        super().__init__()
        # sense
        self.eye = Column(PIECE + WHERE, 160, 160, SLOTS + GIVE)
        self.stir = Column(2 * PIECE + WHERE, 96, 96, SLOTS + GIVE)                            # and another one for what has moved in a piece since it was last read
        self.encoders = nn.ModuleList([Projector(SIGHT, SLOTS, PAIRS, 48)] + [Projector(N, SLOTS, PAIRS, 32) for _ in range(LEVELS - 1)])
        # the liquid cell and what feeds it
        self.fore = nn.Linear(2 * N + KNOT + 48 + KNOT + NOTE, WIDE)
        self.per = nn.Linear(3 * N, WIDE)
        self.from_sight = nn.Linear(2 * SIGHT + NEWS, WIDE)
        self.from_y = nn.Parameter(torch.randn(LEVELS, N, WIDE) / math.sqrt(2 * N))
        self.level = nn.Parameter(.3 * torch.randn(3, LEVELS, 1, WIDE))                        # foreseeing, perceiving, thinking on every level
        self.mid = nn.Linear(WIDE, WIDE)
        self.out = nn.Linear(WIDE, 2 * N + 2 * SLOTS + 3)
        self.pace = nn.Parameter(torch.stack([torch.linspace(-2.5, .5, SLOTS), torch.linspace(1., 4., SLOTS), torch.linspace(-1.5, .5, SLOTS)])[:, None, None].repeat(1, LEVELS, 1, 1))
        self.up = nn.Linear(2 * N, 48)
        # moves
        self.touch = Column(CODE + SIGN, 64, 2 * TOUCH)
        self.knit = Column(len(TAU) * TOUCH + 1, 96, KNOT)
        self.knit_norm = nn.LayerNorm(KNOT)
        self.newborn = nn.Parameter(torch.zeros(CODE))
        self.effect, self.effect_y = nn.Linear(N, HAND), nn.Linear(N + NEWS, HAND)
        self.hand_in, self.hand_out = nn.Linear(CODE + SIGN + 3, HAND), nn.Linear(HAND, 2 * CODE)
        # from the core to moves and to what they are worth
        self.core_in, self.core_mid = nn.Linear(CONTEXT, WIDE), nn.Linear(WIDE, WIDE)
        self.finger_core, self.finger_code, self.finger_out = nn.Linear(WIDE, HAND), nn.Linear(CODE + SIGN, 2 * HAND), nn.Linear(HAND, 2)
        self.between = Column(4 * N, WIDE, HAND)                                               # from states to the moves that lay between them
        self.kin = nn.Parameter(torch.tensor([1.5, 0.]))                                       # how sharply moves are told by their likes, and how far the likes are trusted
        self.scale = Scale()
        self.worth = nn.Linear(WIDE, STREAMS * self.scale.n)
        self.outcome = nn.Linear(WIDE, 2 * self.scale.n + 1)                                   # gain, cost and an end, as foreseen
        self.fares = nn.Linear(2 * WIDE, 2 * self.scale.n + 1)                                 # the same of a whole stretch of moves: what is gained on the way, what it costs, and whether life ends there
        self.learnable = nn.Linear(WIDE, 1)
        # the plastic sheets: keys, what the ways out add to every level and to hope, how the connections are born, and the law by which they change
        self.key, self.key_off = nn.Parameter(2 * torch.randn(LEVELS, 2 * N + KNOT, KEYS) / math.sqrt(2 * N + KNOT)), nn.Parameter(torch.zeros(LEVELS, 1, KEYS))
        self.key_here = nn.Linear(4 * N, KEYS)                                                 # the keys of the sheet of hope: from the two lower states, which ghosts have as well
        self.tell, self.tell_hope = nn.Parameter(torch.linalg.qr(torch.randn(LEVELS, N, WAYS))[0].transpose(1, 2).contiguous()), nn.Parameter(torch.randn(WAYS, 1) / math.sqrt(WAYS))
        self.born = nn.Parameter(torch.zeros(LINKS, PLASTIC))
        self.law_in, self.law_out = nn.Linear(TOLD, 24), nn.Linear(24, 2 * PLASTIC)
        self.law_own = nn.Parameter(torch.zeros(SHEETS, TOLD + 2, 2 * PLASTIC))                # and what every kind of sheet makes of it by itself, in a straight line
        self.mood = nn.Linear(WIDE, 1)
        self.loud = nn.Parameter(torch.zeros(2, LEVELS))                                       # how loud every level hears itself: its own state, and what its connections say
        self.rest = nn.Parameter(torch.zeros(3, LEVELS))                                       # how strongly it drives itself, how far this goes quiet where it was surprised, and how fast it comes back
        # notes that it leaves at the places for itself: gates for listening to its own and to those of all, and for writing; and what is written
        self.scribe = nn.Linear(WIDE, 3 + NOTE)
        # thought: the inner operations and their gates, which stretch of moves to imagine and for how long, what comes back, and how far thought would still go
        self.op_in, self.op_gate, self.op_out = nn.Linear(WIDE, OPS * WAIST), nn.Linear(WIDE, OPS + 2), nn.Linear(OPS * WAIST, WIDE, bias=False)
        self.ask, self.seen, self.more = nn.Linear(WIDE, KNOT + 1), nn.Linear(N + WIDE, WIDE), nn.Linear(WIDE, 1)
        self.recall = nn.Linear(N + READ + WAYS, WIDE)                                         # and what the mind remembers of the place where it would then stand
        # calling a skill
        self.call_core, self.call_code, self.call_out = nn.Linear(WIDE, HAND), nn.Linear(KNOT + 1, 2 * HAND), nn.Linear(HAND, 1)
        self.call_move = nn.Linear(KNOT, TOUCH, bias=False)                                    # a call leaves its trace like any other move, so that skills can be made of skills
        self.register_buffer("tau", torch.tensor(TAU), persistent=False)
        self.register_buffer("values", VALUES.clone(), persistent=False)
        self.register_buffer("spread", torch.ones(LEVELS))                                     # how much each latent changes within a visit
        self.register_buffer("common", torch.eye(N).repeat(LEVELS, 1, 1))                      # and what changes together in it
        self.register_buffer("size", torch.ones(STREAMS))                                      # how large advantages usually are
        with torch.no_grad():
            self.out.weight[:2 * N].mul_(.3)
            self.out.weight[2 * N:].mul_(.1)
            self.out.bias.zero_()
            self.out.bias[-3:] = torch.tensor([-1.5, .5, 2.])
            self.hand_out.bias[CODE:] = -.5
            for head in (self.finger_out, self.worth, self.outcome, self.fares, self.learnable, self.mood):
                head.weight.mul_(.05)
                head.bias.zero_()
            self.fares.bias[-1] = -4
            nn.init.normal_(self.key_here.weight, std=1 / math.sqrt(N))
            self.law_out.weight.zero_()                                                        # the law begins without a word, and finds out for itself what to make of what it is told
            self.law_out.bias.copy_(torch.tensor([0.] * PLASTIC + [-2.] * (PLASTIC - 1) + [-3.]))
            # what an engine adds begins at nothing: the ways from it into the rest of the mind are closed until they have learned
            self.fore.weight[:, -NOTE:] = 0
            self.core_in.weight[:, -(WAYS + READ + N + 1):] = 0
            for layer in (self.op_out, self.seen, self.recall, self.stir.layers[-1]):
                layer.weight.zero_()
            self.seen.bias.zero_()
            self.recall.bias.zero_()
            self.call_out.weight.mul_(.05)
            self.call_out.bias.fill_(-6)

    # ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ sense
    def look(self, piece, where):
        """The same small column reads every piece, whatever it is cut from."""
        x = torch.cat([piece.float().mul_(2 / 255).sub_(1), where], 1)
        with torch.autocast("cpu", dtype=torch.bfloat16, enabled=x.device.type == "cpu"):
            o = self.eye(x)
        return o.float()

    def notice(self, new, old, where):
        """What has moved in a piece since it was last read."""
        new, old = new.float(), old.float()
        x = torch.cat([new * (2 / 255) - 1, (new - old) * (2 / 255), where], 1)
        with torch.autocast("cpu", dtype=torch.bfloat16, enabled=x.device.type == "cpu"):
            o = self.stir(x)
        return o.float()

    @staticmethod
    def give(o):
        """What a piece gives to every slot, through a gate for each: (pieces, SIGHT). A sight is the sum over its pieces."""
        return (torch.sigmoid(o[:, :SLOTS, None]) * o[:, SLOTS:].unsqueeze(1)).flatten(1)

    def latents(self, x, v=None):
        """(rows, SIGHT) -> (L, rows, N). From the sight of one moment alone, so that no state can foresee itself. v: what has just moved; only the lowest level hears of it, the others see the still scene."""
        first = self.encoders[0](x if v is None else torch.cat([x + v, x]))
        first, up = (first, first) if v is None else first.chunk(2)
        out = [first]
        for e in self.encoders[1:]:
            up = e(up)
            out.append(up)
        return torch.stack(out)

    def ready(self, x, dx, y, y_last, news):
        """All of perceiving that does not depend on the state: what goes into the cell on every level, and into the hand."""
        pre = torch.bmm(y, self.from_y)
        first = pre[:1] + self.from_sight(torch.cat([x, dx, news], -1)).unsqueeze(0)
        return torch.cat([first, pre[1:]]), self.effect_y(torch.cat([4 * (y[0] - y_last[0]), news], -1))

    # ------------------------------------------------------------------------------------------------------------------------------------------------------------------ the liquid cell
    def cell(self, inp, re, im, base, dt, quick, bias):
        """One step of the liquid cell, whatever for: the goal lies around `base`, the hidden partners settle on their own."""
        h = F.silu(inp)
        h = h + F.silu(self.mid(h))
        o = self.out(h)
        shape = re.shape
        goal_re, goal_im, pace, turn, clock = o.split((N, N, SLOTS, SLOTS, 3), -1)
        pace = F.softplus(pace + bias) * quick
        turn = 3 * pace * torch.tanh(turn)
        re, im, c, s = flow(re, im, base + goal_re.reshape(shape), goal_im.reshape(shape), pace, turn, dt.unsqueeze(-1))
        return re, im, h, clock, c, s

    @staticmethod
    def expected(clock, dt):
        """What a level expects to be wrong by after `dt`: something at once, and more the longer it goes on."""
        e = F.softplus(clock)
        return e[..., 0] + e[..., 1] * -torch.expm1(-dt / (.5 + 8 * e[..., 2]))

    @staticmethod
    def lasts(clock):
        """How long a step of every level lasts, (L, ..): on the lowest one a moment, on the next until what was known at its beginning has lost half of its worth, and on every further one half of what was left
        then. So a step has its length also where little can be foreseen at all."""
        return (.5 + 8 * F.softplus(clock[..., 2])) * math.log(2) * torch.arange(len(clock), device=clock.device).view(-1, *[1] * (clock.dim() - 2))

    def late(self, s: dict, dt):
        """Whether the steps that the levels are in will be past their middle after dt: (L, n)."""
        return 2 * (s["since"] + dt) > self.lasts(s["clock"])

    def ceiling(self, clock):
        """What a level expects to be wrong by in the very end, (L, n). Whoever is still more wrong than that is lost, and a new step begins."""
        return F.softplus(clock[..., :2]).sum(-1) * self.spread.view(-1, *[1] * (clock.dim() - 2))

    def stretch(self, now, then, dt):
        """The moves made between two times, as one code; both traces run from the beginning of the visit."""
        fade = torch.exp(-dt.unsqueeze(-1) / self.tau)
        seg = (now - fade.unsqueeze(-1) * then) / (1 + self.tau * (1 - fade)).unsqueeze(-1)
        return self.knit_norm(self.knit(torch.cat([seg.flatten(-2), torch.log1p(dt).unsqueeze(-1)], -1)))

    def move(self, code, sign, w, body, bodies: int):
        """What bodies did, from the codes of the fingers they used and how far they turned them."""
        f = self.touch(torch.cat([code, sign], 1))
        return torch.zeros(bodies, TOUCH, device=f.device).index_add(0, body, f[:, :TOUCH] * w[:, :1] + f[:, TOUCH:] * w[:, 1:2])

    def above(self, re, im, want):
        """What every level hears from the one above it: its state, and what it wants."""
        x = torch.cat([self.up(torch.cat([re.flatten(-2), im.flatten(-2)], -1)), want], -1)
        return F.pad(x[..., 1:, :, :], (0, 0, 0, 0, 0, 1))

    @staticmethod
    def quicken(q):
        return .5 + .5 * q

    def hears(self):
        """How loud every level hears its own state, and what its connections say, when it takes in what has come: (2, L, 1, 1). A thousand weights that all tremble a little make a loop louder than it should be, and
        none of them can tell; one number for all of them can."""
        return 2 * Ajar.apply(SWIFT * self.loud).view(2, LEVELS, 1, 1)

    def rests(self) -> tuple:
        """How strongly every level drives itself when nothing has surprised it, how far this goes quiet in great surprise, as a share of it, and at which rate it comes back: (L, 1, 1) each."""
        return tuple(x.view(LEVELS, 1, 1) for x in (2 * Ajar.apply(SWIFT * self.rest[0] - .3), Ajar.apply(SWIFT * self.rest[1] - 1), .05 + F.softplus(SWIFT * self.rest[2] - .7)))

    def stands(self, still, dt, level=slice(None)):
        """For how much of the next dt moments a level will stand still: its drive is as quiet as the last surprises have left it, and comes back on the way. still: (.., SLOTS), of all levels or of one."""
        way = self.rests()[2][level] * dt.unsqueeze(-1).clamp_min(1e-3)
        return still * -torch.expm1(-way) / way

    def drive(self, still, dt, level):
        """How fast a level goes on by itself from a state in which its drive is that quiet."""
        return self.rests()[0][level] * (1 - self.stands(still, dt, level))

    # -------------------------------------------------------------------------------------------------------------------------------------------------------------------- one moment
    def start(self, bodies: int, device=None) -> dict:
        """The state of a body that has just arrived. Codes and marks of its fingers are kept apart, because bodies have different numbers of them."""
        z, by = torch.zeros(LEVELS, bodies, SLOTS, PAIRS, device=device), {"device": device}
        return {"re": z, "im": z.clone(), "a_re": z.clone(), "a_im": z.clone(), "q": torch.ones(LEVELS, bodies, SLOTS, **by), "trace": torch.zeros(bodies, len(TAU), TOUCH, **by),
                "a_trace": torch.zeros(LEVELS, bodies, len(TAU), TOUCH, **by), "since": torch.zeros(LEVELS, bodies, **by), "clock": torch.zeros(LEVELS, bodies, 3, **by),
                "felt": torch.zeros(LEVELS, bodies, 3, **by), "still": torch.zeros(LEVELS, bodies, SLOTS, **by), "stood": torch.zeros(LEVELS, bodies, SLOTS, **by), "want": torch.zeros(LEVELS, bodies, KNOT, **by), "read": torch.zeros(bodies, READ, **by),
                "heed": torch.zeros(bodies, 3, **by),
                "links": self.born.detach().expand(bodies, -1, -1).clone(), "way": torch.zeros(bodies, KEYS, **by), "hint": torch.zeros(bodies, WAYS, **by), "hope": torch.zeros(bodies, **by)}

    @staticmethod
    def sheets(links):
        """The plastic connections as they lie between keys and ways out: (bodies, SHEETS, WAYS, KEYS). Of the numbers in the state of a connection two act: one that is quick, and one that lasts."""
        return (links[..., 0] + links[..., -1]).unflatten(1, (SHEETS, WAYS, KEYS))

    @staticmethod
    def turn_to(x):
        """Keys are always of the same length, so that a step of the law means the same in every world."""
        return F.normalize(torch.tanh(x), dim=-1)

    @staticmethod
    def lean_on(k, sheet):
        """What plastic connections (bodies, .., WAYS, KEYS) make of keys (bodies, .., KEYS); it never gets louder than 3."""
        return 3 * torch.tanh((sheet @ k.unsqueeze(-1)).squeeze(-1) / 3)

    def here(self, re, im):
        """The keys by which hope is asked for in a state, whether it is lived or a ghost has come to it: (.., L, n, slots, pairs) -> (.., n, KEYS)."""
        x = torch.cat([re[..., :2, :, :, :].flatten(-2), im[..., :2, :, :, :].flatten(-2)], -1)
        return self.turn_to(self.key_here(x.movedim(-3, -2).flatten(-2)))

    def foresee(self, level: int, re, im, mu, above, read, links, dt, drive=None):
        """Rows of bodies, one level, any distance: where its latent will be, and the hidden layer that knows what will come of it. Leading dimensions before the rows are other moves for the same rows.
        drive: how fast it goes on by itself on the way; if nothing is said, as when nothing has surprised it."""
        anchor = torch.cat([re.flatten(-2), im.flatten(-2)], -1)
        inp = self.fore(torch.cat([anchor, mu, above, read[..., :NOTE]], -1)) + self.level[0, level]
        ahead, side, h, _, _, _ = self.cell(inp, re, im, re, dt, self.rests()[0][level] if drive is None else drive, self.pace[0, level])
        k = self.turn_to(torch.cat([anchor, mu], -1) @ self.key[level] + self.key_off[level])
        return ahead + (self.lean_on(k, self.sheets(links)[:, level]) @ self.tell[level]).view_as(ahead), side, h

    def change(self, links, k, p, d, moved, q):
        """The law. It is told what passed through every connection, the gradient of what was just not foreseen (and for the last sheet, of what was not hoped for), how utility moved, the surprise, which
        kind of sheet it is, and the connection's own state. What it is told is taken as it comes: the slow weights learn from what its changes lead to, not from how they might have changed what it is told."""
        wide = (len(links), SHEETS, WAYS, KEYS)
        side = torch.ones(SHEETS, device=links.device)
        side[-1] = -1
        k, p, d = k.unsqueeze(2), p.unsqueeze(3), (d * (1 - (p / 3).square())).unsqueeze(3)
        told = [k, p, torch.asinh(8 * d * k), moved.view(-1, 1, 1, 1), q.view(-1, 1, 1, 1), side.view(1, -1, 1, 1)]
        x = torch.cat([links, torch.stack([v.expand(wide) for v in told], -1).flatten(1, 3)], -1)
        own = torch.cat([x, (d * k).clamp(-1, 1).flatten(1).unsqueeze(-1), torch.ones_like(x[..., :1])], -1).unflatten(1, (SHEETS, WAYS * KEYS)) @ (8 * self.law_own)
        goal, rate = (self.law_out(F.silu(self.law_in(x))) + own.flatten(1, 2)).chunk(2, -1)
        return drift(links, 3 * torch.tanh(links / 3 + goal), F.softplus(rate) * q.view(-1, 1, 1))

    def beat(self, s: dict, codes, now: dict):
        """state, codes of all fingers, and what came -> state and codes afterwards, and what else is worth keeping of this moment. first: what slow weights and plastic connections alone did not foresee."""
        bodies = s["trace"].shape[0]
        code = codes.index_select(0, now["rows"])
        m = self.move(code, now["sign"], now["w"], now["body"], bodies) + self.call_move(now["want"][1] * now["begun"].unsqueeze(-1))
        dt = now["dt"]
        trace = s["trace"] * torch.exp(-dt.unsqueeze(-1) / self.tau).unsqueeze(-1) + m.unsqueeze(1)
        since = s["since"] + dt
        mu = self.stretch(trace, s["a_trace"], since)
        read = s["read"]                                                                       # what was written where it stood a moment ago
        # every level foresees from its anchor; what this body has learned in this visit adds to it
        above, anchor = self.above(s["re"], s["im"], now["want"]), torch.cat([s["a_re"].flatten(-2), s["a_im"].flatten(-2)], -1)
        inp = self.fore(torch.cat([anchor, mu, above, read[:, :NOTE].expand(LEVELS, -1, -1)], -1)) + self.level[0]
        strong, deep, back = self.rests()
        stood = s["stood"] + self.stands(s["still"], dt) * dt.unsqueeze(-1)                    # how long, all in all, it has stood still since then
        re, im, h_fore, _, _, _ = self.cell(inp, s["a_re"], s["a_im"], s["a_re"], since, strong * (1 - stood / since.unsqueeze(-1).clamp_min(1e-3)), self.pace[0])
        k = torch.cat([self.turn_to(torch.baddbmm(self.key_off, torch.cat([anchor, mu], -1), self.key)).transpose(0, 1), s["way"].unsqueeze(1)], 1)     # the last: the way by which the last moment's hope came
        p = self.lean_on(k, self.sheets(s["links"]))
        adds = torch.bmm(p[:, :LEVELS].transpose(0, 1), self.tell)
        # and what the field says of the place where it stands
        y, said = now["y"].view_as(re), 0. if now.get("said") is None else now["said"].view_as(re)
        first = y - (re + adds.view_as(re))
        # and is surprised, by all that it knows
        wrong = (first - said).square().mean(-1)
        sure = now["sure"]
        with torch.no_grad():
            expect = self.expected(s["clock"], since)
            q = torch.log2(1 + wrong / (expect * self.spread[:, None] + .02).unsqueeze(-1)) * sure.unsqueeze(-1) + (1 - sure.unsqueeze(-1))
            quick = q[0].mean(-1)
        # where it was surprised its own drive goes quiet, while the same surprise rewrites the connections; a new life does not begin with the quiet of the last
        still = 1 - (1 - s["still"] * torch.exp(-back * dt.unsqueeze(-1)) * sure.unsqueeze(-1)) * (1 + deep * torch.expm1(-(q - 1).clamp_min(0)))
        # it takes in what has come, all the faster the more that surprised it, and hears itself as loud as it has learned to
        own, says = self.hears()
        re = re + (says * adds).view_as(re) + said
        inp = self.per(torch.cat([own * re.flatten(-2), own * im.flatten(-2), (y - re).flatten(-2)], -1)) + now["pre"] + self.level[1]
        re, im, h_per, clock, _, _ = self.cell(inp, re, im, y, torch.ones_like(since), self.quicken(q), self.pace[1])
        # a step ends, an anchor moves
        tick = now["tick"].unsqueeze(-1)
        wide = tick.unsqueeze(-1)
        h = h_per.mean(0)
        # how utility moved, and what the connections make of all this
        way = self.here(re, im)
        hope = (self.mood(h) + self.lean_on(way, self.sheets(s["links"])[:, -1]) @ self.tell_hope).squeeze(-1)
        moved = (now["gain"] + now["fade"] * hope - s["hope"]).detach().clamp(-4, 4)
        d = torch.bmm(first.flatten(-2) * sure.view(1, -1, 1), self.tell.transpose(1, 2)).transpose(0, 1)
        told = [v.detach() for v in (k, p, torch.cat([d, (moved.unsqueeze(-1) * self.tell_hope.T).unsqueeze(1)], 1))] + [moved, quick]
        links = checkpoint(self.change, s["links"], *told, use_reentrant=False, preserve_rng_state=False) if torch.is_grad_enabled() else self.change(s["links"], *told)
        scribe = self.scribe(h)
        new = {"re": re, "im": im, "a_re": torch.where(wide, re, s["a_re"]), "a_im": torch.where(wide, im, s["a_im"]), "q": q, "trace": trace, "a_trace": torch.where(wide, trace, s["a_trace"]),
               "since": since.masked_fill(now["tick"], 0), "clock": torch.where(tick, clock, s["clock"]), "felt": clock, "still": still, "stood": stood.masked_fill(tick, 0), "want": now["want"],
               "read": read,
               "heed": Ajar.apply(scribe[:, :3]), "links": links, "way": way, "hint": self.lean_on(way, self.sheets(links)[:, -1]), "hope": hope}
        # the fingers learn what they have done
        eff = F.silu(now["effect"] + self.effect(first[0].flatten(-2)))
        u = F.silu(self.hand_in(torch.cat([code, now["sign"], now["w"]], 1))) * eff.index_select(0, now["body"])
        goal, rate = self.hand_out(u).chunk(2, -1)                                             # a code is part of what it is told next: without a bound it would grow by itself
        codes = codes.index_add(0, now["rows"], drift(code, 4 * torch.tanh(goal / 4), F.softplus(rate) * now["w"][:, 2:]) - code)
        return new, codes, {"wrong": wrong, "h_fore": h_fore[0], "note": 2 * torch.tanh(.5 * scribe[:, 3:]), "moved": moved, "did": mu, "first": first.flatten(-2), "adds": adds.detach()}

    @staticmethod
    def listen(heed, lies):
        """What a body makes of all that lies at a place, its own and that of all, (.., bodies, 2, NOTE + GIVEN): of the notes as much as its gates let through, and of what was given and taken there everything."""
        return torch.cat([(heed[..., :2].unsqueeze(-1) * lies[..., :NOTE]).sum(-2), torch.asinh(10 * lies[..., NOTE:]).flatten(-2)], -1)

    # ------------------------------------------------------------------------------------------------------------------------------------------------------- moves and what they are worth
    def context(self, s: dict, news, aim=None):
        """Everything a move may depend on, in one row for every body: (.., CONTEXT). aim: the change on the second level that is wished for, and whether there is any; only its direction is told."""
        lead = news.shape[:-1]
        if aim is not None:
            aim = torch.cat([aim[..., :N] / aim[..., :N].square().mean(-1, keepdim=True).clamp_min(1e-12).sqrt(), aim[..., N:]], -1)
        parts = [torch.cat([s["re"].flatten(-2), s["im"].flatten(-2), s["want"], s["q"], torch.log1p(s["since"]).unsqueeze(-1), s["clock"][..., 2:]], -1).movedim(-3, -2).flatten(-2), news,
                 s["hint"], s["read"][..., :NOTE], torch.zeros(*lead, N + 1, device=news.device) if aim is None else aim, s["read"][..., NOTE:]]
        return torch.cat(parts, -1)

    def core(self, x):
        h = F.silu(self.core_in(x))
        return h + F.silu(self.core_mid(h))

    # --------------------------------------------------------------------------------------------------------------------------------------------------------------------- thought
    def asks(self, h):
        """The stretch of moves a thought has in mind, as a code, and how long it would last."""
        x = self.ask(h)
        return F.layer_norm(x[..., :KNOT], (KNOT,)), 1 + 4 * F.softplus(x[..., KNOT])

    def think(self, h, stand: tuple, ground: tuple, world: "Mind", look):
        """One inner step. The operations string themselves together through their gates. One of them asks `world`, the world model as it is, what the stretch in mind would lead to, and remembers what is written
        there and what this visit has taught of such a place; thought then stands there, as far as another gate lets it, and may go on from there: so it walks through places where the body is not. It may turn
        wherever it likes, but it grows no larger: the first step learns to arrive where long thought arrived, and what only grew would grow without end.
        h: (rows, WIDE); stand: where thought stands on the two lower levels, latents and their partners, (2, rows, slots, pairs); ground: what stays as it is meanwhile; look: see notes.py."""
        gate = Ajar.apply(self.op_gate(h))
        want, lasts = self.asks(h)
        above, read, heed, links = ground
        ends = [world.foresee(level, stand[0][level], stand[1][level], want, above[level], read, links, lasts) for level in (0, 1)]
        ahead, side = (torch.stack([e[i] for e in ends]) for i in (0, 1))
        lies = self.listen(heed, look(ahead, side).detach())
        told = [lies[:, :NOTE], self.lean_on(world.here(ahead, side), self.sheets(links)[:, -1]), lies[:, NOTE:]]
        go = gate[:, OPS:OPS + 1].unsqueeze(-1)
        stand = (torch.lerp(stand[0], ahead, go), torch.lerp(stand[1], side, go))
        ops = F.silu(self.op_in(h)).unflatten(1, (OPS, WAIST)) * gate[:, :OPS].unsqueeze(-1)
        new = h + self.op_out(ops.flatten(1)) + gate[:, OPS + 1:] * (self.seen(torch.cat([ahead[0].flatten(1), ends[0][2]], 1)) + self.recall(torch.cat([ahead[1].flatten(1), *told], 1)))
        was, size = (x.square().mean(1, keepdim=True) + 1e-6 for x in (h, new))
        return new * (was / size).clamp_max(1).sqrt(), stand

    def further(self, h):
        """How far thought would still go from here, as it has learned."""
        return F.softplus(self.more(h)).squeeze(-1)

    def calls(self, h, codes, lasts):
        """How much bodies would like to call skills: h (rows, WIDE), codes (rows, skills, KNOT) -> log-chances of calling none and each of them. A skill that is all zeros is none."""
        a, gate = self.call_code(torch.cat([codes, torch.log1p(lasts).unsqueeze(-1)], -1)).chunk(2, -1)
        x = self.call_out(F.silu(self.call_core(h).unsqueeze(1) + a) * (1 + 2 * gate)).squeeze(-1)
        return F.pad(x.masked_fill(codes.abs().amax(-1) == 0, -1e9), (1, 0)).log_softmax(-1)

    def fingers(self, wish, code, sign, row):
        """How much a body would like to use a finger, or how far to turn it: a * v + b * v^2 for a turn of v (a button is turned by 1). What a finger has turned out to do is a gate for what is wished."""
        a, gate = self.finger_code(torch.cat([code, sign], 1)).chunk(2, 1)
        return self.finger_out(F.silu(wish.index_select(0, row) + a) * (1 + 2 * gate)) * 4

    def values_of(self, h):
        return self.worth(h).unflatten(-1, (STREAMS, self.scale.n))

    def lean(self, wish, code, sign, free: dict):
        """What the bodies are inclined to do. Buttons: log-chances of the fingers under the hand, (rows of wish, FINGERS). Joints: log-chances of the turns of every joint, (joints, values)."""
        ab = self.fingers(wish, code, sign, free["at"])
        b, j = free["button"], free["joint"]
        x = torch.full((wish.shape[0], FINGERS), -1e9, device=wish.device)
        x = x.index_put((free["at"][b], free["slot"][b]), ab[b].sum(1))
        ab = ab[j]
        return x.log_softmax(-1), (ab[:, :1] * self.values + ab[:, 1:] * self.values * self.values).log_softmax(-1)
