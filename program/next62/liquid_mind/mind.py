"""The slow weights of the mind and what happens in one moment.

A moment: what the body just did is read off the codes of the fingers it used; every level foresees its own latent from its last anchor, over the time that has passed and the moves made since; what it
sees corrects the state; surprise says how fast. What has come of a move is written into the codes of the fingers that made it. So every level hears of the moves in the words that it knew at its anchor: in
later words it would be told what came of them, and nobody would have to know beforehand what a finger does. One small liquid cell does all of it, on every level, for one moment or for five hundred. Living and learning call the very same `beat`.

Beside the slow weights every body has thin sheets of plastic connections, one for every level and one for hope. They add to what is foreseen and to what is done, and all of them change at every moment by one
shared law, itself a small liquid cell that is only told what passed through, what was not foreseen, and how utility moved. Surprise rewrites them faster and lets a level take in faster what has come; what goes on by
itself in a level it does not touch: that runs on at a pace of its own. And every body writes notes for itself and for all others at the places it comes through (see notes.py), and reads what lies where it
stands, through gates set by its own state.

What a finger brings about is found out twice over within every visit, from every other time that it was used, number by number for the moment itself and for those after it; what both tables say is its work, and
goes a straight way into what is foreseen.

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
from .kinds import APART, FAR, PAYS, WORTH
from .worlds import FINGERS, PIECE, WHERE

LEVELS, SLOTS, PAIRS = 3, 16, 8
N = SLOTS * PAIRS
MINE = 4 * PAIRS                        # so many numbers of every latent, those of its first slots, are where the hand is to be seen
WIDE = 256                              # the hidden layer of the liquid cell, and the core that moves are drawn from
GIVE = 24                               # what one piece gives to a slot
SIGHT = SLOTS * GIVE
CODE, DEED, SIGN = 32, 16, 8            # what a finger has turned out to do; the last numbers of that, which say what it brings about; and a mark without meaning that tells untried fingers apart
WORDS = LEVELS * CODE                   # what is known of a finger now, and what was known of it when the steps began that the upper levels are in
LATE = 3                                # for so many moments more a finger hears what comes, for much of what hands do shows only later
TOUCH, KNOT = 32, 16                    # what the levels make of a move, and a stretch of moves as one code
HEARD = TOUCH + DEED                    # a move as they hear of it: that, and what its fingers bring about, as it is
SHOWS, LAGS = N + MINE, 1 + LATE        # and after it the same number by number, as the lowest level sees it, and as it is seen through the hand (see grasp.py); and in so many moments it may show: at once, or in those after
MOVE = HEARD + SHOWS
TAU = (1., 6., 40., 250.)               # how long the traces of moves last
PAID, SUMS, WAVES = 10, 4, 96           # what a finger is told of what it has brought when hands were tried out (see habits.py), what of that is told of a whole hand, and how many waves run over its words
SHEET = (4.4, 234., .69, .03, 2.17, 1.24, 2.59, .6, 1.29)    # the law by which that is learned within a visit, as it begins: how much noise there is, after how many moments it fades, how much slower connections become
                                                       # through which much has passed, and all of them together; and how loud the turns of joints are, their squares, how hard a hand presses, the waves, and buttons
PLAIN = (10., 10., 10., 10., 10., 10., 1., 1., 1.)    # how loud it is
WAY = len(TAU) * (MOVE - TOUCH)         # and the traces of the latter go beside that code: what hands bring about adds up, finger by finger
TURNED, GAIN = [0, 3, 4, 5], .075       # where it is written how far a finger was turned now, and in the moments before; and how much of what was not foreseen of a moment goes into what is known of a finger
SIDES = 1 + LEVELS                      # what is known of its work: two halves, each learned from moments of its own; and what was believed of it when the steps began that the upper levels are in
NEWS = 8
HAND = 48
NOTE, GIVEN = 32, 2                     # what the mind writes down for itself at a place; and what the world gave there and took
READ = NOTE + 2 * GIVEN                 # what a body makes of all that lies where it stands: of the notes, and of what was given to itself and to all
SHEETS, WAYS, KEYS = LEVELS + 1, 16, 16  # plastic connections: a thin sheet for every level and one for hope, each from its keys to its ways out
EVER, ALWAYS = LEVELS * N, .5           # and one to every number of every latent from a key that is always there, and how loud it is: for what comes otherwise than foreseen wherever the body stands
PLASTIC, LINKS = 4, SHEETS * WAYS * KEYS + EVER  # numbers in the state of a connection, and how many of them a body has
SHEET_OF = [i for i in range(SHEETS) for _ in range(WAYS * KEYS)] + [i for i in range(LEVELS) for _ in range(N)]    # which sheet each of them belongs to
TOLD = PLASTIC + 6                      # what the law is told of each
LOUD = 3.                               # no level is driven louder than so many times what is usual for it
LOUDEST = 4.                            # and nothing that is seen through the hand is louder than that; what it usually is, is one
FARTHEST = 48.                          # no goal of a liquid cell lies farther off than this: some times as far as any does in a mind that is sound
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
        self.lead = nn.Parameter(self.led())                                                   # the straight way from what the fingers do to where it leads
        self.bare = nn.Parameter(torch.zeros(LEVELS, 1, WIDE))                                 # and what has to do where there is only a code: a skill, a wish, a thought
        self.newborn = nn.Parameter(torch.zeros(CODE))
        self.effect, self.effect_y = nn.Linear(N, HAND), nn.Linear(N + NEWS, HAND)
        self.hand_in, self.hand_out = nn.Linear(CODE + SIGN + 3, HAND), nn.Linear(HAND, 2 * (CODE - DEED))
        # and to what they bring about: the slots kept for the hand, how they move, and what sets a body apart there from its copies since they have parted
        self.deed_seen, self.deed_first = nn.Linear(3 * LEVELS * MINE + 1, HAND), nn.Linear(LEVELS * MINE, HAND, bias=False)
        self.deed_in, self.deed_out = nn.Linear(CODE + 3 + LATE, HAND), nn.Linear(HAND, 2 * DEED)
        # from the core to moves and to what they are worth
        self.core_in, self.core_mid = nn.Linear(CONTEXT, WIDE), nn.Linear(WIDE, WIDE)
        self.finger_core, self.finger_code, self.finger_out = nn.Linear(WIDE, HAND), nn.Linear(CODE + SIGN, 2 * HAND), nn.Linear(HAND, 2)
        self.paid_out, self.paid_in, self.paid_more = nn.Linear(PAID - 1, 2, bias=False), nn.Linear(PAID - 1, KNOT, bias=False), nn.Linear(KNOT, 2, bias=False)    # how it leans to a finger for what that has brought in this visit
        self.paid_hand, self.paid_calm = nn.Linear(SUMS, 1, bias=False), nn.Linear(3, 1, bias=False)    # and what a hand will bring, as that tells it; and how loud all else is that is foreseen of it
        self.sheet_law, self.sheet_phase = nn.Parameter(torch.tensor(SHEET).log()), nn.Parameter(2 * math.pi * torch.rand(WAVES))    # the law itself
        self.sheet_tempo = nn.Parameter(torch.zeros(1))                                        # and beside how loud a button is, how loud it is that a hand goes over to another
        self.sheet_waves = nn.Parameter(torch.randn(WAVES, MINE + 1) * torch.tensor([2.] * MINE + [.3]))
        self.kind_pays, self.kind_apart = nn.Parameter(torch.tensor(PAYS)), nn.Parameter(torch.tensor(APART))    # the same for hands with buttons
        self.kind_worth, self.kind_far = nn.Parameter(torch.tensor(WORTH)), nn.Parameter(torch.tensor(FAR))    # what kinds of hands are worth trying out, and what it counts how far a hand is from those taken already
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
        self.trust = nn.Parameter(torch.zeros(LINKS))                                          # and how far each of them is believed by a body whose wires run otherwise
        self.law_in, self.law_out = nn.Linear(TOLD, 24), nn.Linear(24, 2 * PLASTIC)
        self.law_own = nn.Parameter(torch.zeros(SHEETS + LEVELS, TOLD + 2, 2 * PLASTIC))       # and what every kind of sheet makes of it by itself, in a straight line; the last: those from the key that is always there
        self.mood = nn.Linear(WIDE, 1)
        self.loud = nn.Parameter(torch.zeros(2, LEVELS))                                       # how loud every level hears itself: its own state, and what its connections say
        self.drive = nn.Parameter(torch.zeros(LEVELS))                                         # and how strongly it drives itself, whatever surprises it
        self.doubt = nn.Parameter(torch.zeros(LEVELS))                                         # how little what hands have brought about in one part of a visit is to be trusted in another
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
        self.register_buffer("usual", torch.zeros(LEVELS))                                     # how loud every level is driven by what comes in, as it is usual
        self.register_buffer("spread", torch.ones(LEVELS))                                     # how much each latent changes within a visit
        self.register_buffer("common", torch.eye(N).repeat(LEVELS, 1, 1))                      # and what changes together in it
        self.register_buffer("size", torch.ones(STREAMS))                                      # how large advantages usually are
        with torch.no_grad():
            self.out.weight[:2 * N].mul_(.3)
            self.out.weight[2 * N:].mul_(.1)
            self.out.bias.zero_()
            self.out.bias[-3:] = torch.tensor([-1.5, .5, 2.])
            self.hand_out.bias[CODE - DEED:] = -.5
            self.deed_out.bias.copy_(torch.tensor([0.] * DEED + [-2.] * DEED))
            for head in (self.finger_out, self.worth, self.outcome, self.fares, self.learnable, self.mood):
                head.weight.mul_(.05)
                head.bias.zero_()
            self.fares.bias[-1] = -4
            for layer in (self.paid_out, self.paid_more, self.paid_hand, self.paid_calm):      # nothing is made of it before that has been learned
                layer.weight.zero_()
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

    @staticmethod
    def through(y, shown, sure):
        """In the slots kept for the hand the sight is shown as it is seen through the hand (see grasp.py), as far as the code of this visit is believed; the rest there, and all else, as the eye shows it. y:
        (L, .., N); shown: (.., MINE); sure: (..)."""
        shown = Mind.bent(shown).expand(LEVELS, *shown.shape)
        return torch.cat([torch.lerp(y[..., :MINE], shown, sure.unsqueeze(-1).expand(shown.shape)), y[..., MINE:]], -1)

    @staticmethod
    def bent(shown):
        """Brought within bounds, wherever a body may be thrown."""
        return shown / (1 + (shown / LOUDEST).square().square()).sqrt().sqrt()

    @staticmethod
    def own_doing(x, kin, parted):
        """What sets a body apart from the mean of its copies. Until a moment ago they were one, and nothing but their hands has parted them: so this has been done by its hand, and by nothing else in the world.
        x: (bodies, ..); kin: the same number for all copies of a body; parted: 1 for whoever has gone its own way and knows where it is. Nothing for all others."""
        x = x * parted.unsqueeze(1)
        many = torch.zeros_like(parted).index_add(0, kin, parted).clamp_min(1)
        return (x - (torch.zeros_like(x).index_add(0, kin, x) / many.unsqueeze(1)).index_select(0, kin)) * parted.unsqueeze(1)

    def ready(self, x, dx, y, y_last, news, kin, parted):
        """All of perceiving that does not depend on the state: what goes into the cell on every level, into the hand, and into what the hand has brought about."""
        pre, step = torch.bmm(y, self.from_y), 4 * (y - y_last)
        first = pre[:1] + self.from_sight(torch.cat([x, dx, news], -1)).unsqueeze(0)
        hand, moves = (v[..., :MINE].transpose(0, 1).flatten(1) for v in (y, step))
        seen = self.deed_seen(torch.cat([self.own_doing(torch.cat([hand, moves], 1), kin, parted), moves, parted.unsqueeze(1)], 1))
        return torch.cat([first, pre[1:]]), self.effect_y(torch.cat([step[0], news], -1)), seen

    # ------------------------------------------------------------------------------------------------------------------------------------------------------------------ the liquid cell
    def cell(self, inp, re, im, base, dt, quick, bias):
        """One step of the liquid cell, whatever for: the goal lies around `base`, the hidden partners settle on their own. A level hears itself, and a thousand weights that tremble can make this loop louder than
        it should be: then every state would lead to a larger one, without end. So goals bend back before they get far out of reach; whatever a sound mind aims at they leave as it is."""
        h = F.silu(inp)
        h = h + F.silu(self.mid(h))
        o = self.out(h)
        shape = re.shape
        goals, pace, turn, clock = o.split((2 * N, SLOTS, SLOTS, 3), -1)
        goal_re, goal_im = (goals / (1 + (goals / FARTHEST).square().square()).sqrt().sqrt()).chunk(2, -1)
        pace = F.softplus(pace + bias) * quick
        turn = 3 * pace * torch.tanh(turn)
        re, im, c, s = flow(re, im, base + goal_re.reshape(shape), goal_im.reshape(shape), pace, turn, dt.unsqueeze(-1))
        return re, im, h, clock, c, s

    def calm(self, inp):
        """What drives a level, (L, bodies, WIDE), and how loud that was. The louder its cells are driven, the more they make of whatever they hear: so where a body sees a loud world, what a level hears of itself comes
        back louder than it was, until it hears nothing else. What is far louder than usual is turned down, all of it alike, and with it what the level hears of itself. The rest stays as it is."""
        size = inp.square().mean(-1, keepdim=True).sqrt()
        much = size / torch.where(self.usual > 0, LOUD * self.usual, torch.inf).view(-1, 1, 1)
        return inp / (1 + much.square().square()).sqrt().sqrt(), size.detach().squeeze(-1)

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

    @staticmethod
    def led():
        """How the straight way begins, (LEVELS, WAY, N): what the fingers have been found to bring about on the lowest level is there for some moments; what it means to the others they have yet to learn. What they do to
        what is seen through the hand they do on every level, and how long it lasts every body knows by itself; the later, the less of it is to be relied upon."""
        lead, tau = torch.zeros(LEVELS, len(TAU), DEED + SHOWS, N), torch.tensor(TAU).sqrt().view(-1, 1, 1)
        lead[0, :2, DEED:DEED + N] = .5 * tau[:2] * torch.eye(N)
        lead[:, :, DEED + N:, :MINE] = torch.tensor([[.6, 1., .6, .6], [.6, .9, .55, .25], [.6, .9, .5, .25]]).view(LEVELS, len(TAU), 1, 1) * tau * torch.eye(MINE)
        return lead.flatten(1, 2)

    @staticmethod
    def work(feats):
        """What fingers bring about, as far as that is to be believed: (.., SIDES, LAGS, N) -> (.., LAGS, N). Either half was learned from moments of its own. What both have in common is its work; what each has for
        itself is chance, or came by itself. So a finger that was used once has done nothing yet that is known, and one whose halves gainsay each other nothing at all."""
        one, two = feats[..., 0, :, :], feats[..., 1, :, :]
        mean = (one + two) / 2
        return mean * ((one * two).sum(-1, keepdim=True) / mean.square().sum(-1, keepdim=True).clamp_min(1e-9)).clamp(0, 1)

    @staticmethod
    @torch.no_grad()
    def find_out(now: dict, miss):
        """The one rule by which all fingers find out what they bring about: of what was foreseen neither by the levels nor by what a half says already, some goes into the half whose turn it is, into every finger as far
        as it was turned. All that a moment tells goes into the same half: what was chance in it must not be found in the other as well. now: see beat; miss: what the lowest level did not foresee, (bodies, N). Changes
        the tables where they are."""
        body, turned = now["body"], now["w"][:, TURNED].unsqueeze(-1)
        place, every = now["rows"] * SIDES + now["half"].index_select(0, body), now["feats"].flatten(0, 1)
        half = every.index_select(0, place)                                                    # (used fingers, LAGS, N)
        said = torch.zeros_like(miss).index_add(0, body, (turned * half).sum(1))
        off = (miss - said).nan_to_num().clamp(-8, 8) * (now["sure"] * ~now["jump"]).unsqueeze(-1)
        every.index_copy_(0, place, half + GAIN * turned * off.index_select(0, body).unsqueeze(1))
        now["touched"].index_fill_(0, now["rows"], True)

    @torch.no_grad()
    def renew(self, feats, touched, tick, owner):
        """Where an upper level has ended its step, it goes on with what is believed by now of the work of its fingers. Until it ends the next one it hears of nothing newer: what is known of them grows by what comes
        meanwhile, and whoever told a move in later words would tell along with it what came of it. tick: (L, bodies); owner: whose finger every row is, or a number beyond all bodies."""
        row, level = torch.nonzero(F.pad(tick[1:], (0, 1)).index_select(1, owner).T & touched.unsqueeze(1), as_tuple=True)
        feats[row, 2 + level] = self.work(feats[row, :2])

    def stretch(self, run, dt):
        """The moves made in so long a time, as one code, and after it the straight way: (.., KNOT + WAY). run: the trace that they have left since it began."""
        seg = run[..., :TOUCH] / (1 - self.tau * torch.expm1(-dt.unsqueeze(-1) / self.tau)).unsqueeze(-1)
        return torch.cat([self.knit_norm(self.knit(torch.cat([seg.flatten(-2), torch.log1p(dt).unsqueeze(-1)], -1))), self.straight(run[..., TOUCH:])], -1)

    def straight(self, run):
        """What fingers bring about, added up along the traces that their moves have left: (.., len(TAU), DEED + SHOWS) -> (.., WAY)."""
        return (F.pad(run[..., DEED:], (DEED, 0)) / self.tau.sqrt().unsqueeze(-1)).flatten(-2)     # the words of fingers are heard with the code of a move, and have no part in the straight way

    @staticmethod
    def left(work, lasts):
        """What is left in every trace of what hands have brought about, (.., len(TAU), SHOWS) or more before that: how much stays of what they do to what is seen through the hand, every body knows by itself. lasts:
        (.., len(TAU), MINE)."""
        return torch.cat([work[..., :-MINE], work[..., -MINE:] * lasts], -1)

    def feel(self, words, sign):
        """What the moves of fingers are like, by what is known of them: (.., 2 * HEARD), first what counts as far as a finger is turned, then what counts however it is turned, which goes with the square of that."""
        x, deed = self.touch(torch.cat([words, sign], -1)), words[..., CODE - DEED:]
        return torch.cat([x[..., :TOUCH], deed, x[..., TOUCH:], torch.zeros_like(deed)], -1)

    def move(self, words, sign, w, body, bodies: int):
        """What bodies did, from the codes of the fingers they used and how far they turned them, as every level hears of it: (L, bodies, HEARD)."""
        f = self.feel(words.view(-1, LEVELS, CODE).transpose(0, 1), sign.expand(LEVELS, -1, -1))
        return torch.zeros(LEVELS, bodies, HEARD, device=f.device).index_add(1, body, f[..., :HEARD] * w[:, :1] + f[..., HEARD:] * w[:, 1:2])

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

    def drives(self):
        """How fast every level goes on by itself from what it last knew, next to what its cells make of the moment: (L, 1, 1)."""
        return 2 * Ajar.apply(SWIFT * self.drive - .3).view(LEVELS, 1, 1)

    def doubts(self):
        return 30 * Ajar.apply(SWIFT * self.doubt - .8)

    # -------------------------------------------------------------------------------------------------------------------------------------------------------------------- one moment
    def start(self, bodies: int, device=None) -> dict:
        """The state of a body that has just arrived. Codes and marks of its fingers are kept apart, because bodies have different numbers of them."""
        z, by = torch.zeros(LEVELS, bodies, SLOTS, PAIRS, device=device), {"device": device}
        return {"re": z, "im": z.clone(), "a_re": z.clone(), "a_im": z.clone(), "q": torch.ones(LEVELS, bodies, SLOTS, **by), "trace": torch.zeros(LEVELS, bodies, len(TAU), MOVE, **by),
                "since": torch.zeros(LEVELS, bodies, **by), "clock": torch.zeros(LEVELS, bodies, 3, **by),
                "felt": torch.zeros(LEVELS, bodies, 3, **by), "want": torch.zeros(LEVELS, bodies, KNOT, **by), "read": torch.zeros(bodies, READ, **by),
                "heed": torch.zeros(bodies, 3, **by),
                "links": self.born.detach().expand(bodies, -1, -1).clone(), "way": torch.zeros(bodies, KEYS, **by), "hint": torch.zeros(bodies, WAYS, **by), "hope": torch.zeros(bodies, **by)}

    def lent(self, links):
        """Connections (.., LINKS, PLASTIC) as they are taken over from a body whose wires run otherwise: each as far as the like of it has held for others, the rest as one is born."""
        born = self.born.detach()
        return born + torch.sigmoid(8 * self.trust).unsqueeze(-1) * (links - born)

    @staticmethod
    def sheets(links):
        """The plastic connections as they lie between keys and ways out: (bodies, SHEETS, WAYS, KEYS). Of the numbers in the state of a connection two act: one that is quick, and one that lasts."""
        return (links[:, :-EVER, 0] + links[:, :-EVER, -1]).unflatten(1, (SHEETS, WAYS, KEYS))

    @staticmethod
    def ever(links):
        """What those from the key that is always there add to every level, wherever the body stands: (bodies, LEVELS, N). No louder than the others either."""
        return 3 * torch.tanh((links[:, -EVER:, 0] + links[:, -EVER:, -1]) * ALWAYS / 3).unflatten(1, (LEVELS, N))

    @staticmethod
    def crossed(half, thin):
        """Which connections a dreamed body has from the first of its parents: those that come from its half of the threads, thin (rows, KEYS), and lead to its half of the slots, half (rows, SLOTS)."""
        return torch.cat([thin.repeat(1, SHEETS * WAYS), half.repeat_interleave(PAIRS, 1).repeat(1, LEVELS)], 1).unsqueeze(-1)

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

    def foresee(self, level: int, re, im, mu, above, read, links, dt):
        """Rows of bodies, one level, any distance: where its latent will be, and the hidden layer that knows what will come of it. Leading dimensions before the rows are other moves for the same rows.
        mu: the moves, with the straight way or as nothing but a code."""
        anchor, (mu, way) = torch.cat([re.flatten(-2), im.flatten(-2)], -1), mu.split((KNOT, mu.shape[-1] - KNOT), -1)
        inp = self.fore(torch.cat([anchor, mu, above, read[..., :NOTE]], -1)) + self.level[0, level] + self.bare[level] * (way == 0).all(-1, keepdim=True)
        ahead, side, h, _, _, _ = self.cell(inp, re, im, re, dt, self.drives()[level], self.pace[0, level])
        if way.shape[-1]:
            ahead = ahead + (way @ self.lead[level]).view_as(ahead)
        k = self.turn_to(torch.cat([anchor, mu], -1) @ self.key[level] + self.key_off[level])
        return ahead + (self.lean_on(k, self.sheets(links)[:, level]) @ self.tell[level] + self.ever(links)[:, level]).view_as(ahead), side, h

    def change(self, links, k, p, d, ever, off, moved, q):
        """The law. It is told what passed through every connection, the gradient of what was just not foreseen (and for the last sheet, of what was not hoped for), how utility moved, the surprise, which
        kind of sheet it is, and the connection's own state. What it is told is taken as it comes: the slow weights learn from what its changes lead to, not from how they might have changed what it is told.
        k: (bodies, SHEETS, KEYS); p, d: (bodies, SHEETS, WAYS); ever, off: what the key that is always there has said to every number, and what was not foreseen of it, (bodies, LEVELS, N)."""
        wide, side = (len(links), SHEETS, WAYS, KEYS), torch.ones(LINKS, device=links.device)
        side[(SHEETS - 1) * WAYS * KEYS:SHEETS * WAYS * KEYS] = -1
        d, off = d * (1 - (p / 3).square()), off * (1 - (ever / 3).square())
        k, p, d = (torch.cat([a.expand(wide).flatten(1), b.flatten(1)], 1) for a, b in ((k.unsqueeze(2), torch.full_like(ever, ALWAYS)), (p.unsqueeze(3), ever), (d.unsqueeze(3), off)))
        x = torch.cat([links, torch.stack([k, p, torch.asinh(8 * d * k), moved.view(-1, 1).expand_as(k), q.view(-1, 1).expand_as(k), side.expand_as(k)], -1)], -1)
        own, laws = torch.cat([x, (d * k).clamp(-1, 1).unsqueeze(-1), torch.ones_like(x[..., :1])], -1), 8 * self.law_own
        own = torch.cat([(own[:, :-EVER].unflatten(1, (SHEETS, WAYS * KEYS)) @ laws[:SHEETS]).flatten(1, 2), (own[:, -EVER:].unflatten(1, (LEVELS, N)) @ laws[SHEETS:]).flatten(1, 2)], 1)
        goal, rate = (self.law_out(F.silu(self.law_in(x))) + own).chunk(2, -1)
        return drift(links, 3 * torch.tanh(links / 3 + goal), F.softplus(rate) * q.view(-1, 1, 1))

    def beat(self, s: dict, codes, now: dict):
        """state, codes of all fingers, and what came -> state and codes afterwards, and what else is worth keeping of this moment. first: what slow weights and plastic connections alone did not foresee. What the
        fingers have been found to bring about, now["feats"], and of which of them anything is known, now["touched"], change where they are; now["half"]: which half of it this moment teaches. See also renew. now["does"],
        now["lasts"]: what every finger does to what is seen through the hand, and how much of that is left in every trace."""
        dt, words, bodies = now["dt"], codes.index_select(0, now["rows"]), s["trace"].shape[1]
        m = self.move(words, now["sign"], now["w"], now["body"], bodies) + F.pad(self.call_move(now["want"][1] * now["begun"].unsqueeze(-1)), (0, DEED))
        half = now["feats"].index_select(0, now["rows"])
        known = torch.cat([self.work(half).unsqueeze(1), half[:, 2:]], 1)                       # as every level knows them: (used fingers, L, LAGS, N)
        work = torch.zeros(bodies, LEVELS, N, device=m.device).index_add(0, now["body"], torch.einsum("kl,kvln->kvn", now["w"][:, TURNED], known))
        seen = torch.zeros(bodies, MINE, device=m.device).index_add(0, now["body"], torch.einsum("kl,kln->kn", now["w"][:, TURNED], now["does"].index_select(0, now["rows"])))
        m = torch.cat([m, work.transpose(0, 1), seen.expand(LEVELS, -1, -1)], -1).unsqueeze(2).expand(-1, -1, len(TAU), -1)
        trace = s["trace"] * torch.exp(-dt.unsqueeze(-1) / self.tau).unsqueeze(-1) + self.left(m, now["lasts"])
        since = s["since"] + dt
        mu, way = self.stretch(trace, since).split((KNOT, WAY), -1)
        read = s["read"]                                                                       # what was written where it stood a moment ago
        # every level foresees from its anchor; what this body has learned in this visit adds to it
        above, anchor = self.above(s["re"], s["im"], now["want"]), torch.cat([s["a_re"].flatten(-2), s["a_im"].flatten(-2)], -1)
        inp = self.fore(torch.cat([anchor, mu, above, read[:, :NOTE].expand(LEVELS, -1, -1)], -1)) + self.level[0] + self.bare * (way == 0).all(-1, keepdim=True)
        re, im, h_fore, _, _, _ = self.cell(inp, s["a_re"], s["a_im"], s["a_re"], since, self.drives(), self.pace[0])
        re = re + torch.bmm(way, self.lead).view_as(re)
        k = torch.cat([self.turn_to(torch.baddbmm(self.key_off, torch.cat([anchor, mu], -1), self.key)).transpose(0, 1), s["way"].unsqueeze(1)], 1)     # the last: the keys by which the last moment's hope came
        p = self.lean_on(k, self.sheets(s["links"]))
        ever = self.ever(s["links"])
        adds = torch.bmm(p[:, :LEVELS].transpose(0, 1), self.tell) + ever.transpose(0, 1)
        # and what the field says of the place where it stands
        y, said = now["y"].view_as(re), 0. if now.get("said") is None else now["said"].view_as(re)
        first = y - (re + adds.view_as(re))
        with torch.no_grad():                                                                  # what was foreseen of the work of its fingers is put back for them, who are to learn all of it, but for what the code of this visit says
            back = way[0].unflatten(-1, (len(TAU), -1))[..., DEED:DEED + N].flatten(-2) @ self.lead[0].unflatten(0, (len(TAU), -1))[:, DEED:DEED + N].flatten(0, 1)
            self.find_out(now, first[0].flatten(-2) + back)
        # and is surprised, by all that it knows
        wrong = (first - said).square().mean(-1)
        sure = now["sure"]
        with torch.no_grad():
            expect = self.expected(s["clock"], since)
            q = torch.log2(1 + wrong / (expect * self.spread[:, None] + .02).unsqueeze(-1)) * sure.unsqueeze(-1) + (1 - sure.unsqueeze(-1))
            quick = q[0].mean(-1)
        # it takes in what has come, all the faster the more that surprised it, and hears itself as loud as it has learned to
        own, says = self.hears()
        re = re + (says * adds).view_as(re) + said
        inp, driven = self.calm(self.per(torch.cat([own * re.flatten(-2), own * im.flatten(-2), (y - re).flatten(-2)], -1)) + now["pre"] + self.level[1])
        re, im, h_per, clock, _, _ = self.cell(inp, re, im, y, torch.ones_like(since), self.quicken(q), self.pace[1])
        # a step ends, an anchor moves
        tick = now["tick"].unsqueeze(-1)
        wide = tick.unsqueeze(-1)
        h = h_per.mean(0)
        # how utility moved, and what the connections make of all this
        here = self.here(re, im)
        hope = (self.mood(h) + self.lean_on(here, self.sheets(s["links"])[:, -1]) @ self.tell_hope).squeeze(-1)
        moved = (now["gain"] + now["fade"] * hope - s["hope"]).detach().clamp(-4, 4)
        off = first.flatten(-2) * sure.view(1, -1, 1)
        d = torch.cat([torch.bmm(off, self.tell.transpose(1, 2)).transpose(0, 1), (moved.unsqueeze(-1) * self.tell_hope.T).unsqueeze(1)], 1)
        told = [v.detach() for v in (k, p, d, ever, off.transpose(0, 1))] + [moved, quick]
        links = checkpoint(self.change, s["links"], *told, use_reentrant=False, preserve_rng_state=False) if torch.is_grad_enabled() else self.change(s["links"], *told)
        scribe = self.scribe(h)
        new = {"re": re, "im": im, "a_re": torch.where(wide, re, s["a_re"]), "a_im": torch.where(wide, im, s["a_im"]), "q": q, "trace": trace.masked_fill(wide, 0),
               "since": since.masked_fill(now["tick"], 0), "clock": torch.where(tick, clock, s["clock"]), "felt": clock, "want": now["want"], "read": read,
               "heed": Ajar.apply(scribe[:, :3]), "links": links, "way": here, "hint": self.lean_on(here, self.sheets(links)[:, -1]), "hope": hope}
        # the fingers learn what they have done; and by a rule of its own what they bring about in the slots kept for the hand, which a body that has parted from its copies sees as nobody else can
        code, learned = words[:, :CODE], []
        for part, about, eff, out in ((code[:, :CODE - DEED], self.hand_in(torch.cat([code, now["sign"], now["w"][:, :3]], 1)), now["effect"] + self.effect(first[0].flatten(-2)), self.hand_out),
                                      (code[:, CODE - DEED:], self.deed_in(torch.cat([code, now["w"]], 1)), now["deed"] + self.deed_first(first[:, :, :MINE // PAIRS].transpose(0, 1).flatten(1)), self.deed_out)):
            goal, rate = out(F.silu(about) * F.silu(eff).index_select(0, now["body"])).chunk(2, -1)
            learned.append(drift(part, 4 * torch.tanh(goal / 4), F.softplus(rate) * now["w"][:, 2:3]))    # a code is part of what it is told next: without a bound it would grow by itself
        known = codes[:, :CODE].index_add(0, now["rows"], torch.cat(learned, 1) - code)
        # and where an upper level has ended its step, it goes on with the words as they are by now
        late = F.pad(now["tick"][1:], (0, 1)).index_select(1, now["owner"]).T.unsqueeze(-1)
        codes = torch.cat([known, torch.where(late, known.unsqueeze(1), codes[:, CODE:].view(-1, LEVELS - 1, CODE)).flatten(1)], 1)
        return new, codes, {"wrong": wrong, "h_fore": h_fore[0], "note": 2 * torch.tanh(.5 * scribe[:, 3:]), "moved": moved, "did": mu, "first": first.flatten(-2), "adds": adds.detach(), "driven": driven}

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

    def fingers(self, wish, code, sign, row, paid=None):
        """How much a body would like to use a finger, or how far to turn it: a * v + b * v^2 for a turn of v (a button is turned by 1). What a finger has turned out to do is a gate for what is wished."""
        a, gate = self.finger_code(torch.cat([code, sign], 1)).chunk(2, 1)
        ab = self.finger_out(F.silu(wish.index_select(0, row) + a) * (1 + 2 * gate))
        return (ab if paid is None else ab + self.pays(paid)) * 4

    def pays(self, paid):
        """How much more a body leans to a finger for what that has brought in this visit whenever hands were tried out."""
        x = paid[:, :-1] * paid.new_tensor(PLAIN)
        return self.paid_out(x) + self.paid_more(F.silu(self.paid_in(x)))

    def sheet(self) -> dict:
        """The law by which a body learns within a visit what its hands bring, in plain numbers (habits.py: Sheet)."""
        noise, tau, slow, every, *loud = self.sheet_law.detach().double().exp().tolist()
        return {"noise": noise, "tau": tau, "slow": slow, "all": every, "loud": loud, "tempo": float(self.sheet_tempo.detach().double().exp()), "waves": self.sheet_waves.detach().double().cpu().numpy(), "phase": self.sheet_phase.detach().double().cpu().numpy()}

    def worth_trying(self, kinds, far, presses: bool = False):
        """What it is worth to try a hand of such a kind, when the nearest of those taken already is so far from it (the mean over its joints, which go from -1 to 1; or, of a hand that presses, the share of the moments in
        which another button is pressed): any shape, the same for both."""
        x, (worth, apart) = torch.log(far.clamp(0, 2) + .02) / 2, (self.kind_pays, self.kind_apart) if presses else (self.kind_worth, self.kind_far)
        return worth[kinds] + x * apart[0] + x * x * apart[1] / 2

    def reckons(self, guess, paid, turned, at, hums=None):
        """What hands will bring: what is foreseen of them otherwise, guess (K, n), and what may be expected of their fingers after all that was tried out in this visit. turned: how far every finger is turned or whether it is
        pressed, (K, fingers); at: whose finger it is; hums: what is told of a hand beside that of its fingers, (K, n)."""
        n, body = guess.shape[1], torch.zeros(guess.shape[1], PAID, device=guess.device).index_put((at,), paid)
        hand = torch.zeros(len(guess), n, 2, device=guess.device).index_add(1, at, torch.stack([turned * paid[:, i] + turned.square() * paid[:, i + 1] + turned.abs() * paid[:, i + 2] for i in (0, 3)], -1))
        if hums is not None:
            hand = hand + hums.unsqueeze(-1) * torch.cat([body[:, 6:7], torch.ones_like(body[:, :1])], 1)
        hand = hand - hand.mean(0)
        hand = torch.cat([hand, hand * body[:, 8:9]], -1)                                      # and the more it counts the more often hands were tried out
        calm = self.paid_calm(torch.cat([torch.ones_like(body[:, :1]), body[:, 6:7], body[:, 8:9]], 1) * (body[:, 8:9] > 0)).squeeze(-1)
        middle = guess.mean(0)
        calm = torch.where(calm < 0, torch.tanh(calm), .2 * torch.tanh(5 * calm))              # at most next to nothing is heard of it, or a few times as much; and it can always be learned to hear it again
        return middle + (guess - middle) * torch.exp(5 * calm) + body[:, 9] * 5 * self.paid_hand(hand).squeeze(-1)

    def values_of(self, h):
        return self.worth(h).unflatten(-1, (STREAMS, self.scale.n))

    def lean(self, wish, code, sign, free: dict):
        """What the bodies are inclined to do. Buttons: log-chances of the fingers under the hand, (rows of wish, FINGERS). Joints: log-chances of the turns of every joint, (joints, values)."""
        ab = self.fingers(wish, code, sign, free["at"], free.get("paid"))
        b, j = free["button"], free["joint"]
        x = torch.full((wish.shape[0], FINGERS), -1e9, device=wish.device)
        x = x.index_put((free["at"][b], free["slot"][b]), ab[b].sum(1))
        ab = ab[j]
        return x.log_softmax(-1), (ab[:, :1] * self.values + ab[:, 1:] * self.values * self.values).log_softmax(-1)
