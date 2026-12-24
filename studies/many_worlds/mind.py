"""The mind: one set of slow weights that hundreds of bodies wear at the same moment.

sense    the same small recurrent column reads every piece of any sight; what is where is bound together for a whole body
field    one live field of vectors; every body writes to it and reads from it through gates set by its own state, and the field stirs by itself between two moments
core     a fast and a slow state; together with the plastic connections it is the world model that thought consults
law      every plastic connection has a state of its own, changed at every moment by one small recurrent cell that all of them share; no learning formula is written into it
thought  inner steps between two moments, as many as seem worth it; the first one is trained to arrive at once where long thought arrived
hand     buttons, joints and whole moves, each known only by what it has done so far in this visit, in a code kept up by one shared rule

Everything a body does at one moment happens in `moment.py`. With gradients on, sixteen or so moments in a row are one graph, through which `learn.py` sends one fixed gradient rule.
"""
from __future__ import annotations

import math
from contextlib import contextmanager

import torch
import torch.nn as nn
import torch.nn.functional as F

from . import fused
from .config import Size

POS = 20                                                         # numbers that say where in a sight a piece lies
HALF = None                                                      # matrix products in half precision (set by `use_half`)


def use_half(name: str, device: str):
    """Half precision for matrix products, where the processor multiplies such matrices in hardware."""
    global HALF
    HALF = None
    if name and device == "cpu":
        try:
            flags = open("/proc/cpuinfo").read(20000)
        except OSError:
            flags = ""
        if "amx_bf16" in flags or "avx512_bf16" in flags:
            HALF = getattr(torch, name)


def room(n: int) -> int:
    """The processor's matrix kernels are made to measure for every shape. So that a few shapes do for all, lists are rounded up."""
    if n <= 16:
        return 16
    k = 1 << ((n - 1).bit_length() - 1)
    return next(x for x in (k * 5 // 4, k * 3 // 2, k * 7 // 4, 2 * k) if x >= n)


def wide(x):
    if HALF is None:
        return x
    n = len(x)
    m = room(n)
    if m == n:
        return x.to(HALF)
    out = torch.zeros(m, x.shape[1], dtype=HALF)
    out[:n] = x
    return out


class Times(torch.autograd.Function):
    """x W + b, in half precision where that is faster. What the weights are owed is only noted down on the way back and paid in one big product at the end (`Lin.settle`): most lists are short, and the weights are large."""

    @staticmethod
    def forward(ctx, x, w, lin):
        h = wide(x)
        ctx.lin, ctx.x = lin, h if ctx.needs_input_grad[1] else None
        if HALF is None:
            return F.linear(x, lin.now, lin.shift)
        y = torch.mm(h, lin.now.t())[: len(x)].float()
        return y if lin.shift is None else y.add_(lin.shift)

    @staticmethod
    def backward(ctx, g):
        h = wide(g)
        if ctx.x is not None:
            ctx.lin.owed.append((ctx.x, h))
            ctx.lin.many += len(g)
            ctx.lin.owed_b = ctx.lin.owed_b + g.sum(0)
        return torch.mm(h, ctx.lin.now)[: len(g)].float() if ctx.needs_input_grad[0] else None, None, None


class Lin(nn.Module):
    """y = (x - usual) W + b. `usual` is the mean of all that ever came in, so that what is common to all bodies is met by the bias alone and a step of the gradient rule cannot push hundreds of bodies into the same corner. When `usual` moves, the bias
    makes up for it: nothing changes but the geometry in which the weights learn. Where several things come in side by side, `a` is the list of their widths, and each of them has the same say, however narrow it is."""
    held = False                                                 # inside `held()` the weights take no gradient, what flows through them does

    def __init__(self, a, b: int, bias: bool = True, usual: bool = True):
        super().__init__()
        many = a if isinstance(a, (tuple, list)) else [a]
        a = sum(many)
        self.in_features, self.out_features = a, b
        self.weight = nn.Parameter((torch.rand(b, a) * 2 - 1) * (3 / a) ** 0.5)
        self.bias = nn.Parameter((torch.rand(b) * 2 - 1) * 0.3) if bias else None
        self.register_buffer("usual", torch.zeros(a) if usual else None)
        self.register_buffer("say", torch.cat([torch.full((k,), (a / len(many) / k) ** 0.5) for k in many]) if len(many) > 1 else None, persistent=False)
        self.now = self.shift = self.came = None
        self.owed, self.owed_b, self.many = [], 0.0, 0

    def ready(self):
        """Before a window: weights and bias as they are used in it."""
        w = self.weight.detach() if self.say is None else self.weight.detach() * self.say
        self.now = w if HALF is None else w.to(HALF)
        self.shift = None if self.bias is None else self.bias.detach()
        if self.usual is not None:
            self.shift = -(w @ self.usual) if self.shift is None else self.shift - w @ self.usual
        self.owed, self.owed_b, self.many = [], 0.0, 0

    def settle(self):
        """After the way back: the gradient of the weights, and the mean of what came in."""
        self.came = self.usual
        if self.owed:
            if HALF is None:
                x, g = (torch.cat([o[k] for o in self.owed]) for k in (0, 1))
            else:
                many = sum(len(x) for x, _ in self.owed)
                x, g = (torch.zeros(room(many), k, dtype=HALF) for k in (self.in_features, self.out_features))
                torch.cat([o[0] for o in self.owed], out=x[:many]), torch.cat([o[1] for o in self.owed], out=g[:many])
            self.weight.grad = torch.mm(g.t(), x).float()
            if self.usual is not None:
                self.weight.grad -= torch.outer(self.owed_b, self.usual)
                self.came = x.sum(0, dtype=torch.float32) / self.many
            if self.say is not None:
                self.weight.grad *= self.say
            if self.bias is not None:
                self.bias.grad = self.owed_b
        self.owed, self.owed_b, self.many = [], 0.0, 0

    def follow(self, rate: float):
        step = (self.came - self.usual) * rate
        self.usual += step
        if self.bias is not None:
            self.bias.data += self.weight.detach() @ (step if self.say is None else step * self.say)

    def forward(self, x):
        if not torch.is_grad_enabled() and HALF is None:
            return F.linear(x, self.now, self.shift)
        flat = x if x.ndim == 2 else x.reshape(-1, x.shape[-1])
        if len(flat) == 0:
            return x.new_zeros(*x.shape[:-1], self.out_features)
        y = Times.apply(flat, self.weight.detach() if Lin.held else self.weight, self)
        return y if x.ndim == 2 else y.view(*x.shape[:-1], -1)


@contextmanager
def held():
    """Thought and dreams use the world model as it is; they never change it."""
    before, Lin.held = Lin.held, True
    try:
        yield
    finally:
        Lin.held = before


def drift(state, a, bias: float = 0.0):
    """The one recurrent step used everywhere: every number moves as far towards something new as its own gate lets it."""
    gate, new = a.chunk(2, -1)
    return torch.lerp(state, torch.tanh(new), torch.sigmoid(gate + bias))


bump = F.hardswish                                               # the one bend between two products; cheap in both directions


def ln(x):
    return F.layer_norm(x, x.shape[-1:])


def louder(x, much):
    """What hardly ever changes is loud to the senses when it does, but not to the gradient rule: there the same would be multiplied again at every moment."""
    y = x.detach()
    return y * much + (x - y) * much.clamp(max=8.0)


def rms(x):
    return x.square().mean(-1).add(1e-8).sqrt()


def turn(x):
    """A small turn in as many dimensions as there are rows, out of any square of numbers (Cayley)."""
    a, one = 0.05 * (x - x.t()), torch.eye(len(x), device=x.device)
    return torch.linalg.solve(one - a, one + a)


# -- lists that belong to bodies: row i belongs to body b[i]
def seg_max(x, b, n: int):
    return torch.full((n,), -torch.inf, device=x.device, dtype=x.dtype).scatter_reduce(0, b, x, "amax")


def seg_logp(x, b, n: int):
    top = seg_max(x.detach(), b, n)[b]
    e = torch.exp(x - top)
    return x - top - torch.log(torch.zeros(n, device=x.device).index_add(0, b, e)[b])


def seg_pick(x, b, n: int):
    """For every body the place of its largest row, or -1."""
    hit = (x == seg_max(x, b, n)[b]).nonzero()[:, 0]
    out = torch.full((n,), -1, dtype=torch.long, device=x.device)
    out[b[hit]] = hit
    return out


def gumbel(z):
    """Noise that decides, made of normal numbers, so that it can hang together over time without changing how often what is chosen."""
    u = (0.5 * (1 + torch.erf(z / math.sqrt(2)))).clamp(1e-6, 1 - 1e-6)
    return -torch.log(-torch.log(u))


class Layout:
    """Which pieces and which buttons, joints and moves belong to which body: flat lists over all seats. Made by `life.py` whenever somebody enters or leaves a world.

    The effectors of a body stand in this order: its moves, then its buttons (or, for a body with joints, one entry `act`), then its joints."""

    def __init__(self, n: int, device, **lists):
        self.n = n
        for k, v in lists.items():
            setattr(self, k, v if isinstance(v, int) else torch.as_tensor(v, device=device))
        self.scale = self.piece_count.clamp(min=1).float().rsqrt()[:, None]
        self.is_dial, self.is_move = self.eff_kind == 1, self.eff_kind == 2
        self.dial_row = self.is_dial.nonzero()[:, 0]                                                 # the joints among all effectors, their bodies, and back again
        self.dial_body, self.dial_no = self.eff_body[self.dial_row], torch.cumsum(self.is_dial, 0) - 1


class Mind(nn.Module):
    def __init__(self, c: Size):
        super().__init__()
        self.c = c
        state = c.fast + c.slow
        # sense
        self.read_in, self.read_pos, self.read_kind = Lin(c.piece, c.read), Lin(POS, c.read), nn.Embedding(3, c.read)
        self.col_in, self.col_rec, self.col_side = Lin(c.read, 2 * c.col), Lin(c.col, 2 * c.col, bias=False), Lin(c.col, 2 * c.col, bias=False)
        self.col_top = Lin(state, 2 * c.col, bias=False)
        self.con, self.con_pos, self.sight = Lin(c.col, c.bind, bias=False, usual=False), Lin(POS, c.bind), Lin(c.bind, c.sight)
        self.show_in, self.show_pos, self.show_out = Lin(2 * c.sight, c.read), Lin(POS, c.read), Lin(c.read, c.piece)
        self.show_kind = nn.Embedding(3, c.read)
        # field
        self.ear_in, self.ear = Lin(state, 64), Lin(64, c.ears * c.slots)
        self.mouth_in, self.mouth, self.say = Lin(state, 64), Lin(64, c.mouths * c.slots), Lin(state, c.mouths * c.word, bias=False)
        self.wave_places, self.wave_words = (nn.Parameter(torch.randn(k, k) / k ** 0.5) for k in (c.slots, c.word))
        self.waves = None
        # core
        heard = c.ears * c.word
        self.core_in = Lin([c.sight, c.sight, c.sight, c.code, c.code, c.feel, heard, c.post, c.goal], 2 * c.fast)
        self.core_rec = Lin(c.fast, 2 * c.fast, bias=False)
        self.slow_in = Lin([c.fast, c.slow], 2 * c.slow)
        # law
        h = c.cell
        self.plastic_in = Lin([c.fast, c.slow], c.pre, bias=False)
        self.law_z, self.law_o, self.law_b = nn.Parameter(torch.randn(h, c.trace) * 0.5), nn.Parameter(torch.randn(2 * c.trace, h) * 0.4), nn.Parameter(torch.cat([torch.linspace(-1.0, -5.5, c.trace), torch.zeros(c.trace)]))       # some traces are gone after three moments, others after hundreds
        self.law_x, self.law_y, self.law_e = (nn.Parameter(torch.randn(h) * 0.7) for _ in range(3))
        self.law_mood, self.law_err = Lin(6, h), Lin([c.sight, c.code], c.post)
        self.law_read = nn.Parameter(torch.full((c.trace,), 0.8))
        # hand
        self.effect = Lin([c.sight, c.sight, c.feel], c.read)
        self.mark_trace, self.mark_gate, self.mark_old, self.mark_new = Lin(6, c.read), Lin([c.code, c.read, 1], c.code), Lin(c.code, c.read), Lin(c.read, c.code)
        self.dial_code = Lin([c.code, c.code, 2], c.code)
        self.touch_in = Lin([c.code, c.col, 8], c.hand)
        self.mean = Lin([c.fast, c.slow, c.post, c.code, c.goal], 2 * c.hand)            # what this moment makes of every button
        self.hand_mid, self.hand_out, self.hand_dial = Lin(c.hand, c.hand), Lin(c.hand, 1), Lin(c.hand, c.dial)
        self.hint, self.trust = Lin(2, c.hand, bias=False, usual=False), nn.Parameter(torch.full((), 0.5))
        self.undo_goal, self.undo_code, self.undo_out, self.undo_dial = Lin([c.goal, c.goal, c.read], c.hand), Lin(c.code, c.hand), Lin(c.hand, 1), Lin(c.hand, c.dial)
        # moves
        self.stop, self.border = Lin([c.fast, c.slow, c.code], 1), Lin([c.fast, c.slow], 1)
        self.swallow_in, self.swallow_rec, self.swallow_out = Lin([c.code, 64], 2 * c.hand), Lin(c.hand, 2 * c.hand, bias=False), Lin(c.hand, c.code)
        self.swallow_state = Lin(state, 64)
        self.library = nn.Parameter(torch.zeros(c.library, c.code))
        self.register_buffer("price", torch.zeros(()))                            # what one more inner step must be worth, and how sharp that border is: both follow the demand
        self.register_buffer("soft", torch.full((), 0.01))
        self.register_buffer("spread", torch.ones(len(c.gammas)))                 # how far things usually turn out otherwise than expected, at every horizon
        self.register_buffer("level", torch.zeros(c.library, dtype=torch.long))                    # 0: no move there yet; 1: made of buttons; 2: made of moves of level 1 ...
        # what follows from what, and what it is worth
        self.fore_in, self.fore_sight, self.fore_rest = Lin([c.fast, c.slow, c.post, c.sight, c.sight, c.code, 1], 2 * c.sight), Lin(2 * c.sight, c.sight), Lin(2 * c.sight, 4)
        self.critic_in, self.critic = Lin([c.fast, c.slow, c.post, c.code, c.goal], c.sight), Lin(c.sight, len(c.gammas))
        # thought
        self.inner_in, self.inner_rec, self.first_in = Lin([c.fast, c.code, c.post, 10], 2 * c.fast), Lin(c.fast, 2 * c.fast, bias=False), Lin(c.post, 2 * c.fast)
        self.restart, self.worth, self.bend = Lin(c.fast, 1), Lin(c.fast, 1), Lin(c.fast, c.code)
        # goals
        self.phi = Lin(c.sight, c.goal)
        self.draw_in, self.draw_out = Lin([c.goal, c.fast, 8], c.hand), Lin(c.hand, c.goal + 1)
        self.reach_in, self.reach, self.trace_back = Lin([c.goal, c.goal, c.fast], c.hand), Lin(c.hand, 1), Lin(c.goal, 8)
        self.reach_far, self.near = nn.Parameter(torch.zeros(())), nn.Parameter(torch.zeros(()))
        # where a visit begins
        self.f0, self.w0, self.col0 = (nn.Parameter(torch.zeros(k)) for k in (c.fast, c.slow, c.col))
        self.z0 = nn.Parameter(torch.randn(c.trace, 1, c.post, c.pre) * 0.3)
        self.code0 = nn.Parameter(torch.randn(4, c.code) * 0.1)                   # a button, a joint, a move, `act`: nothing known yet
        with torch.no_grad():
            for m in (self.hand_out, self.hand_dial, self.critic, self.fore_sight, self.fore_rest, self.bend, self.worth, self.stop, self.border, self.restart, self.hint, self.reach):
                m.weight.mul_(0.1)
            self.stop.bias.fill_(-2.0)
            self.border.bias.fill_(-1.5)
            self.worth.bias.zero_(), self.mark_new.weight.mul_(3), self.mark_new.bias.zero_()
            self.mark_gate.bias.copy_(torch.linspace(0.0, -3.0, c.code))                              # some of what is known of a button is from just now, some is an account of long standing
            for x, by in ((self.ear_in, 2.5), (self.mouth_in, 2.5), (self.ear, 5.0), (self.mouth, 5.0)):       # ears and mouths are choosy from the beginning, each body in its own way
                x.weight.mul_(by)
            self.ear.bias.fill_(-5.0)
            self.mouth.bias.copy_(torch.linspace(-8.0, -14.0, c.slots).repeat(c.mouths))       # some places are written over at every moment, others hardly ever
            pace = torch.logspace(math.log10(1 / 6), math.log10(1 / 600), c.slow)              # slow states of many speeds
            self.slow_in.bias[: c.slow] = torch.log(pace / (1 - pace))

        self.lins = [x for x in self.modules() if isinstance(x, Lin)]

    @staticmethod
    def weight_of(c: Size) -> int:
        """How many numbers the workers have to agree on after every window."""
        with torch.device("meta"):
            m = Mind(c)
        return sum(p.numel() for p in m.parameters()) + sum(x.in_features for x in m.lins if x.usual is not None) + 2                                         # the last two: what thought asks for

    def ready(self):
        """Before a window. The waves of the field are turns, made once for all moments of it."""
        for x in self.lins:
            x.ready()
        self.waves = [turn(x) for x in (self.wave_places, self.wave_words)]

    def settle(self):
        for x in self.lins:
            x.settle()

    def came(self):
        """The means of what came into every product in this window."""
        return [x.came for x in self.lins if x.usual is not None]

    @torch.no_grad()
    def follow(self, came, rate: float):
        for x, y in zip((x for x in self.lins if x.usual is not None), came):
            x.came = y
            x.follow(rate)

    # -- sense
    def bind_all(self, col, lay):
        return torch.zeros(lay.n, self.c.bind, device=col.device).index_add(0, lay.piece_body, self.con(col) * self.con_pos(lay.piece_pos))

    def sense(self, col, total, state, lay, see):
        idx, x = see[0], see[1]
        b, pos = lay.piece_body[idx], lay.piece_pos[idx]
        e = bump(self.read_in(x) * (1 + self.read_kind(lay.piece_kind[idx])) + self.read_pos(pos))
        old = col[idx]
        near = col.detach()[lay.side[idx].reshape(-1)].view(len(idx), 4, col.shape[1]).mean(1)
        new = drift(old, self.col_in(e) + self.col_rec(old) + self.col_side(near) + self.col_top(state)[b])
        total = total.index_add(0, b, self.con(new - old) * self.con_pos(pos))
        return col.index_copy(0, idx, new), total, ln(self.sight(total * lay.scale))

    @staticmethod
    def apart(s, fit):
        """Senses get used to what never changes: how far a sight is from the usual one of this visit, measured by how far sights usually are. A ball on a still field is as loud as a whole landscape that goes by."""
        return louder(s - fit[0], fit[1])

    def show(self, s, fit, pos, kind):
        """What a piece at this place would look like, out of a whole sight."""
        return self.show_out(bump(self.show_in(torch.cat([s, self.apart(s, fit)], -1)) * (1 + self.show_pos(pos)) + self.show_kind(kind)))

    # -- field
    @staticmethod
    def few(a, k):
        """Of all places those few stand open that a body wants most. A place that everybody writes to holds the mean of all and tells nobody anything."""
        return torch.sigmoid(a - a.detach().topk(k + 1, -1).values[..., -1:])

    def listen(self, field, state):
        gates = self.few(self.ear(torch.tanh(self.ear_in(state))).view(-1, self.c.ears, self.c.slots), self.c.hears)
        clear = field - field.mean(0)                                                                # what is the same at every place says nothing
        heard = torch.einsum("nes,sw->new", gates, clear / (clear.square().mean() + 1e-6).sqrt()) / gates.square().sum(-1, keepdim=True).add(1e-3).sqrt()
        return heard.flatten(1), gates

    def speak(self, state, here):
        """What all bodies write at this moment, added up: how much at every place, and what."""
        c = self.c
        gates = (self.few(self.mouth(torch.tanh(self.mouth_in(state))).view(-1, c.mouths, c.slots), c.tells) * here[:, None, None]).view(-1, c.slots)
        words = torch.tanh(self.say(state)).view(-1, c.word)
        return torch.cat([gates.sum(0)[:, None], gates.t() @ words], 1), gates

    def stir(self, field, said):
        """All write at once, and what all say alike is left out. Between two moments the field moves by itself: waves run through its places and through its words. They turn what stands there into something else and carry it on, but they never make it
        louder or fainter, so no pattern can grow until it fills the whole field. That costs next to nothing for each body, because there is only one field."""
        much, words = said[:, :1], said[:, 1:]
        field = torch.lerp(field, words / (much + 1e-4) - words.sum(0) / (much.sum() + 1e-4), 1 - torch.exp(-much))
        return self.waves[0] @ field @ self.waves[1]

    # -- core
    def core(self, f, w, s, fit, err, code, top, feel, heard, y, goal):
        f = drift(f, self.core_in(torch.cat([s, self.apart(s, fit), err, code, top, feel, heard, y, goal], -1)) + self.core_rec(ln(f)), -1.0)
        gate, new = self.slow_in(torch.cat([f, w], -1)).chunk(2, -1)
        return f, torch.lerp(w, torch.tanh(new), torch.sigmoid(gate))

    # -- law
    def law(self, z, x, y, e, mood):
        """One step in the life of every plastic connection. It is told what came in, what went out, what was foreseen wrongly and how utility moved."""
        k, n, i, j = z.shape
        told = self.law_y[:, None, None] * y + self.law_e[:, None, None] * e + self.law_mood(mood).t()[:, :, None]
        if z.device.type == "cpu" and (k, len(told), j % 16) == (4, 8, 0) and fused.code():
            return fused.Law.apply(z, x, told, self.law_z, self.law_x, self.law_o, self.law_b)
        a = (self.law_z @ z.reshape(k, -1)).view(-1, n, i, j)
        a = torch.tanh(a + self.law_x[:, None, None, None] * x[None, :, None, :] + told[..., None])
        gate, new = (self.law_o @ a.reshape(a.shape[0], -1) + self.law_b[:, None]).view(2 * k, n, i, j).chunk(2, 0)
        return torch.lerp(z, torch.tanh(new), torch.sigmoid(gate))

    def passed(self, f, w):
        """What the core sends through the plastic connections."""
        return torch.tanh(ln(self.plastic_in(torch.cat([f, w], -1))))

    def plastic(self, z, x):
        """What the connections make of this moment. What all connections of one input or of one output have in common is left out, or every body would say the same through all of them; what comes out is the larger, the better the connections fit what
        comes in."""
        a = torch.einsum("k,knij->nij", self.law_read, z)
        a = a - a.mean(1, keepdim=True) - a.mean(2, keepdim=True) + a.mean((1, 2), keepdim=True)
        out = torch.bmm(a, x[:, :, None])[:, :, 0]
        size = out.square().mean(-1) + a.square().mean((1, 2)) * x.square().sum(-1)
        return torch.tanh(1.5 * out * (size[:, None] + 1e-4).rsqrt())

    # -- what follows from what
    def foresee(self, i, w, y, s, fit, code, jump):
        z = bump(self.fore_in(torch.cat([i, w, y, s, self.apart(s, fit), code, jump[:, None]], -1)))
        return ln(s + self.fore_sight(z) / fit[2]), self.fore_rest(z)             # the next sight; utility, cost, an end, how long it takes

    def value(self, *state):
        """Of (i, w, y, top, goal), one by one or already joined."""
        return self.critic(bump(self.critic_in(torch.cat(state, -1) if len(state) > 1 else state[0])))

    def inner(self, i, note):
        return drift(i, self.inner_in(note) + self.inner_rec(ln(i)), -1.0)

    def first_step(self, i, y):
        """Trained to arrive at once where long thought arrived."""
        return drift(i, self.first_in(y) + self.inner_rec(ln(i)), -1.0)

    # -- hand
    def mark(self, old, odd, trace, used):
        """The running account of what a button, a joint or a move does: what changes when it is used and does not change otherwise. The account so far decides how the new is read and how much of it is kept, but it never feeds itself, or soon all
        accounts would say the same."""
        seen = odd * self.mark_trace(torch.cat([trace, trace.abs()], -1))
        gate = torch.sigmoid(self.mark_gate(torch.cat([old, seen, used], -1)))
        return torch.lerp(old, torch.tanh(self.mark_new(seen * (1 + self.mark_old(old)))), gate)

    def touch(self, st, lay, rows):
        """Every button, joint or move as it feels at this moment: what it has done so far, and what is now at the place where it mostly acts."""
        kind = F.one_hot(lay.eff_kind[rows], 4).float()
        used = torch.log1p(st.presses[rows])[:, None] / 4
        place = st.place[rows]
        rest = torch.cat([kind, used, (used == 0).float(), st.level[rows, None].float() / 4, (place >= 0).float()[:, None]], -1)
        known = (place >= 0).nonzero()[:, 0]
        at = torch.zeros(len(rows), self.c.col, device=rest.device).index_copy(0, known, st.col[place[known]])
        return self.touch_in(torch.cat([st.codes[rows], at, rest], -1))

    def weigh(self, felt, ctx, b):
        mul, add = ctx.chunk(2, -1)
        h = bump(felt * (1 + mul[b]) + add[b])
        return bump(self.hand_mid(h)) + h

    def context(self, i, w, y, top, goal):
        return self.mean(torch.cat([i, w, y, top, goal], -1))

    def dial_values(self, bins):
        """Positions of a joint, closer together in the middle."""
        x = bins.float() * (2 / (self.c.dial - 1)) - 1
        return x.sign() * x.abs() ** 1.4

    def joined(self, codes, values, b, n: int):
        """What setting all joints at once amounts to, from what each of them has done so far."""
        v = values[:, None]
        rows = self.dial_code(torch.cat([codes * v, codes * v.abs(), v, v.abs()], -1))
        many = torch.zeros(n, device=v.device).index_add(0, b, torch.ones_like(values))
        return torch.tanh(torch.zeros(n, self.c.code, device=v.device).index_add(0, b, rows) / many.clamp(min=1).sqrt()[:, None])

    # -- moves
    def swallow(self, states, codes, many):
        """A whole course becomes one code."""
        h = torch.zeros(len(codes), self.c.hand, device=codes.device)
        a = self.swallow_in(torch.cat([codes, torch.tanh(self.swallow_state(states))], -1))
        for t in range(codes.shape[1]):
            h = torch.where((t < many)[:, None], drift(h, a[:, t] + self.swallow_rec(h)), h)
        return torch.tanh(self.swallow_out(h))

    # -- goals
    def gist(self, s, fit):
        """The space goals are drawn in: of a sight only what changes in this visit."""
        return ln(self.phi(self.apart(s, fit)))

    def draw_goal(self, phi, i, z, range_):
        """A goal is a way to go in this space, and how far; what else happens meanwhile is free. `range_`: how far the body usually comes in any one direction in a few moments."""
        a = self.draw_out(bump(self.draw_in(torch.cat([phi, i, z], -1))))
        way = a[:, :-1]
        return way / rms(way)[:, None], range_ * (0.7 + F.softplus(a[:, -1:]))

    def along(self, step, goal):
        """How far a step in this space leads along the way of a goal."""
        return (step * goal).sum(-1) / self.c.goal ** 0.5

    def can_reach(self, phi, goal, far, i, range_):
        """Whether a body gets there: that depends on where it is and where it wants to go, and the farther the less."""
        return self.reach(bump(self.reach_in(torch.cat([phi, goal, i], -1))))[:, 0] + 2.0 - F.softplus(self.reach_far) * (far / range_)[:, 0]

    def soon(self, a, b, range_):
        """In this space near means soon."""
        return 2.0 - 4 * F.softplus(self.near) * torch.log1p(((a - b) / range_).square().mean(-1))
