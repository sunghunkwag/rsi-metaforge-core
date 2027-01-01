"""How the slow weights learn: stretches of life are lived through once more with the present weights, and one fixed gradient rule pushes all of them at once.

Foresight in latent space is the main teacher. Only what was really lived trains it; reckoned what-ifs train nothing but skill. The gradient runs through the plastic connections and the law that changes
them, and through the notes that lie at the places, from whoever reads one back to whoever wrote it. Where copies of one body used their hands otherwise from the same moment on, everything that tells them
apart afterwards is what their hands have done: there the mind learns to see it, and hope to tell which of several futures is the better one.

Skill learns from what came of the moves that were made, from what would have come of others, from the same moves seen once more as if their outcome had been wanted, and from practice in dreamed worlds
that are crossed from two unrelated ones. Thought learns through what it leads to, and the first inner step learns to arrive at once where long thought arrived.
"""
from __future__ import annotations

import math

import numpy as np
import torch
import torch.nn.functional as F

from .ahead import AFTER_END, BEYOND, FADE, GHOSTS, LOOK, NEARER, REACH, ask, carried, changes, go, hands_do, held, how_good
from .cells import SIGReg
from .grasp import NAMES, WORD
from .habits import pressed
from .memory import HALVES, PER_LEVEL, T, put_together
from .mind import CODE, DEED, HEARD, KEYS, KNOT, LAGS, LATE, LEVELS, MINE, N, NOTE, OFFER, PAIRS, READ, SHEETS, SHOWS, SIGHT, SLOTS, STREAMS, TURNED, WAVES, WAY, Mind
from .kinds import GOES
from .notes import KINDS, Rewritten
from .places import Within
from .worlds import FINGERS

CHAIN = .95                                                                                    # how far credit is handed back
WEIGHTS = ((1., -.5, .3, 0.), (0., -.5, .3, 1.))                                               # utility, cost, what can still be learned, own goals: how they are weighed by a body that plays the game, and by one that has goals of its own
STOOD = 8                                                                                      # so many copies of a body may try out hands at the same time
FAR = ((1, 16), (4, 63), (16, 63))                                                             # moments ahead a level is asked about, besides its own steps
SAMPLES, IFS, TWO, LATER, SPANS = 384, 256, 8, 24, 8                                          # the first three for every 16 stretches of a part: a machine that takes more of them at once asks as much about each
ASKED = 16                                                                                     # so often a body is asked what may be hoped for where it was foreseen to come to
ONLY = .25                                                                                     # so often foresight has to make do with the code of a stretch of moves
STEADY, WHILE = 10., (1, 4, 8)                                                                  # how much it counts that a finger does the same each time; and over so many moments every level looks for it
DREAMS = 48                                                                                    # dreamed bodies for every 16 stretches
KEPT = ("re", "im", "q", "want", "since", "clock", "felt", "read", "heed", "links", "way", "hint", "hope")
RECKONED = ("what_if", "practice", "dream", "ahead", "thought", "invent")                                # what ghosts, dreams and inner steps have to say, and the weights it is for
SKILL = ("core_", "finger_", "op_", "seen.", "recall.", "ask.", "more.", "call_core.", "call_code.", "call_out.")


def news_of(gain, cost, ended, jump, dt, count, age):
    return torch.stack([gain, gain.abs().sqrt(), cost, ended.float(), jump.float(), torch.log1p(dt) - .7, torch.log1p(count.float()) / 3, torch.log1p(age) / 8], -1)


def pressed_in(ways):
    """In which of its moments a hand presses a finger, one bit for each: (..) -> (.., LOOK)."""
    return (ways.unsqueeze(-1) >> torch.arange(LOOK, device=ways.device)) & 1 > 0


def fade_of(dt, ended):
    return FADE ** dt * torch.where(ended, AFTER_END, 1.)


class Moves:
    """What bodies did in a stretch, told from any moment on in the words that were known then. What has come of a move is written into the codes of the fingers that made it: whoever told it in later words would tell
    along with it what came of it. Then foresight learns to read that, looks as if it knew every hand, and knows none before it moves."""

    def __init__(self, mind: Mind, b: dict, time):
        """time: the clock of every body at every moment, (T, B)."""
        dev, bodies = time.device, b["bodies"]
        self.used, place = torch.unique(b["rows"], return_inverse=True)                        # the fingers that were used at all
        self.mind, self.time, self.signs, self.known, self.works = mind, time, b["signs"][self.used], [], []    # known: what was known of each of them after every moment; works: and what they had been found to bring about
        self.row, self.before = torch.full((len(b["codes"]),), -1, dtype=torch.long, device=dev).index_put((self.used,), torch.arange(len(self.used), device=dev)), mind.work(b["feats"][self.used])    # before: that of those that were used, when the stretch began
        self.feats = b["feats"]                                                                # and what is known of a finger that is not used stays as it is
        self.does, self.lasts = b["does"], b["lasts"]                                          # what every finger does to what is seen through the hand, and how much of that is left in every trace: that stays as it is for a stretch
        body = b["owner"][self.used]                                                           # the table goes body after body, and so do they
        slot = torch.arange(len(self.used), device=dev) - torch.searchsorted(body, torch.arange(bodies, device=dev))[body]
        self.many = int(slot.max()) + 1 if len(slot) else 1
        self.finger = torch.zeros(bodies, self.many, dtype=torch.long, device=dev).index_put((body, slot), torch.arange(len(self.used), device=dev))
        # how far each of them was turned in every moment, and in the moments before, and the square of it; and which skill was called
        when, which = torch.arange(T, device=dev).repeat_interleave(torch.tensor(b["cut"], device=dev).diff()), slot[place]
        turned = torch.zeros(T, bodies, LAGS + 1, self.many, device=dev)
        for i, j in enumerate([*TURNED, 1]):
            turned.index_put_((when, b["body"], torch.full_like(which, i), which), b["w"][:, j], accumulate=True)
        does = torch.cat([turned.flatten(2), b["want"][:, 1] * b["begun"].unsqueeze(-1)], -1).unsqueeze(2)
        fade, run, runs = torch.exp(-b["dt"].unsqueeze(-1) / mind.tau).unsqueeze(-1), torch.zeros_like(does[0]), []
        for t in range(T):
            run = run * fade[t] + does[t]
            runs.append(run)
        self.runs = torch.stack(runs)                                                          # (T, B, TAU, ..): what is left of all that from the beginning of the stretch on

    def __call__(self, t0, t1, who, known=None, words=None) -> tuple:
        """What bodies `who` did after t0 and until t1, as one code and the straight way, (n, KNOT + WAY), in the words of t0, or of another moment; or in quite other words, one for each finger that was used. And how
        long it took."""
        mind, dt = self.mind, self.time[t1, who] - self.time[t0, who]
        much = self.runs[t1, who] - torch.exp(-dt.unsqueeze(-1) / mind.tau).unsqueeze(-1) * self.runs[t0, who]
        much, called = much[..., :-KNOT].unflatten(-1, (LAGS + 1, self.many)), much[..., -KNOT:]
        i, j = torch.nonzero((much.abs() > 1e-5).flatten(1, 2).any(1), as_tuple=True)
        row, much = self.finger[who[i], j], much[i, :, :, j]
        code, work = (x[(t0 if known is None else known)[i], row] for x in (self.known, self.works)) if words is None else (x[row] for x in words)
        feel = mind.feel(code, self.signs[row]).unsqueeze(1)
        does = torch.cat([much[..., :1] * feel[..., :HEARD] + much[..., -1:] * feel[..., HEARD:], much[..., :LAGS] @ self.whole(work, self.used[row])], -1)
        return mind.stretch(mind.left(F.pad(mind.call_move(called), (0, DEED + SHOWS)).index_add(0, i, does), self.lasts[who]), dt), dt

    def straight(self, u: int, who, words=None):
        """What copies of one body brought about after the moment u, seen from every moment after it, as what was known of their fingers by then has it, or some other words: (moments, copies, WAY)."""
        gone = torch.exp(-(self.time[u + 1:, who] - self.time[u, who]).unsqueeze(-1) / self.mind.tau).unsqueeze(-1)
        run = (self.runs[u + 1:, who, :, :-KNOT] - gone * self.runs[u, who, :, :-KNOT]).unflatten(-1, (LAGS + 1, self.many))
        code, work = ((self.known[u], self.works[u]) if words is None else words)
        code, work = code[self.finger[who]][..., CODE - DEED:], self.whole(work, self.used)[self.finger[who]]    # (copies, fingers, DEED), (copies, fingers, LAGS, SHOWS); where there is no such finger nothing was done
        return self.mind.straight(self.mind.left(torch.cat([torch.einsum("tcqf,cfd->tcqd", run[..., 0, :], code), torch.einsum("tcqlf,cfln->tcqn", run[..., :LAGS, :], work)], -1), self.lasts[who]))

    def whole(self, work, rows):
        """What these fingers bring about as the lowest level sees it, (.., LAGS, N), and as it is seen through the hand: (.., LAGS, SHOWS)."""
        return torch.cat([work, self.does[rows]], -1)

    def work(self, t, row):
        """What fingers had been found to bring about after the moments t, those that were never used in this stretch as well: (rows, LAGS * SHOWS)."""
        i = self.row[row]
        still = self.mind.work(self.feats[row, :2])
        return self.whole(torch.where((i < 0).view(-1, 1, 1), still, self.works[t, i.clamp_min(0)] if len(self.used) else still), row).flatten(1)


STANDS = ("re", "im", "a_re", "a_im")   # where a body stands on every level, and where it stood when the step began: through these its past comes back to it


class Evened(torch.autograd.Function):
    """The state of all bodies as it is, (L, bodies, ..). But what later moments ask of it goes back through the loops by which it came about, and where these are about to grow by themselves it grows with every
    moment: one such body would drown all others. So none asks for much more than is usual. asks: the most that the middle body asks for at any moment, as it is usual, and this time; and how often one was held."""

    @staticmethod
    def forward(ctx, x, asks):
        ctx.asks = asks
        return x.view_as(x)

    @staticmethod
    def backward(ctx, g):
        size, (usual, most, held) = g.flatten(2).norm(dim=-1), ctx.asks
        much = size / torch.where(usual > 0, 10 * usual, torch.inf).unsqueeze(1)
        most.copy_(torch.maximum(most, size.median(1).values))
        held.add_((much > 1).float().mean(1))
        return g / much.clamp_min(1).view(*size.shape, *[1] * (g.ndim - 2)), None


class EvenedWords(torch.autograd.Function):
    """The words of all fingers as they are, (rows, ..). What a body does is told in them, and what has come of it is written into them: that is a loop as well, and where a body flails with all its joints it runs wild.
    So here none asks at any moment for more than the middle body does at its loudest. owner: whose finger every row is, or a number beyond all bodies."""

    @staticmethod
    def forward(ctx, codes, owner, bodies: int, asks):
        ctx.owner, ctx.bodies, ctx.asks = owner, bodies, asks
        return codes.view_as(codes)

    @staticmethod
    def backward(ctx, g):
        size, (usual, most, held) = g.new_zeros(ctx.bodies + 1).index_add(0, ctx.owner, g.square().sum(1)).sqrt(), ctx.asks[:, LEVELS:]
        much = size / torch.where(usual > 0, usual, torch.inf)
        most.copy_(torch.maximum(most, size[:-1].median()))
        held.add_((much[:-1] > 1).float().mean())
        return g / much.clamp_min(1).index_select(0, ctx.owner).unsqueeze(1), None, None, None


class Learner:
    """Computes what a part of an update wants of the slow weights. `together` lets the parts share the means they need."""

    def __init__(self, mind: Mind, seed: int = 0, together=None):
        self.mind, self.together = mind, together
        self.device = next(mind.parameters()).device
        self.still = Mind().to(self.device)                                                    # the same weights, but nothing that goes through them can change them: the world model as thought and dreams use it
        for a, z in [*zip(self.still.parameters(), mind.parameters()), *zip(self.still.buffers(), mind.buffers())]:
            a.data = z.data
        self.still.requires_grad_(False)
        self.skill = [p for name, p in mind.named_parameters() if name.startswith(SKILL)]
        self.sig = SIGReg().to(self.device)
        self.dice = np.random.default_rng([seed, 5])
        self.many = 1                                                                          # how many times 16 stretches there are in an update
        self.asks = torch.zeros(3, LEVELS + 1, device=self.device)                             # what later moments ask of the state of a body on every level, and of the words of its fingers: as it is usual, this time, and how often it was too much

    # ------------------------------------------------------------------------------------------------------------------------------------------------------------- living it once more
    def sights(self, b: dict):
        """The whole sight at every moment as a sum over pieces, from the moment before the stretch on; how it changed; the sights at the glimpses; and what moved at every moment."""
        many = (T + 1) * b["bodies"]
        f = self.mind.give(self.mind.look(b["piece"], b["where"]))
        d = torch.zeros(many + b["n_far"] + 1, SIGHT, device=f.device).index_add(0, b["on"], f).index_add(0, b["off"], f, alpha=-1)
        size = b["size"].rsqrt().unsqueeze(-1)
        grid = d[:many].view(T + 1, b["bodies"], SIGHT) * size[:b["bodies"]]
        stir = self.mind.give(self.mind.notice(b["piece"][b["new"]], b["piece"][b["was"]], b["where"][b["new"]]))
        stir = torch.zeros(many, SIGHT, device=f.device).index_add(0, b["stirs"], stir).view_as(grid)[1:] * size[:b["bodies"]]
        x = grid.cumsum(0)
        if "ends" in b:                                                                        # where hands that were tried out have led: what lies there in the end takes the place of what lay before the eye
            e, moved = b["ends"], (b["piece"][b["ends"]["new"]].float() - b["ends"]["was"].float()).abs().mean(-1, keepdim=True) > .3
            row = e["at"].repeat_interleave(GHOSTS)
            nothing, size = torch.zeros(len(row), SIGHT, device=f.device), size[row % b["bodies"]]
            e["x"] = x.flatten(0, 1)[row + b["bodies"]] + nothing.index_add(0, e["to"], f[e["new"]]).index_add(0, e["of"], f[e["old"]], alpha=-1) * size
            e["stir"] = nothing.index_add(0, e["to"], self.mind.give(self.mind.notice(b["piece"][e["new"]], e["was"], b["where"][e["new"]])) * moved) * size
        return x, grid[1:], d[many:-1] * b["size"].rsqrt().unsqueeze(-1)[b["bodies"]:], torch.cat([b["moved"].unsqueeze(0), stir])

    def latents(self, b: dict, x, x_far, stir) -> tuple:
        """What the eye makes of the sights, by itself and with what is seen through the hand (see grasp.py): (L, T + 1, bodies, N) and (L, glimpses, N) each. A state was told as the sight was seen then: where that is
        another way now, the state and where its step began are told anew, for the world has not moved."""
        mind, bodies, far = self.mind, b["bodies"], b["n_far"]
        many, e = (T + 1) * bodies, b.get("ends", {"x": x_far[:0], "stir": x_far[:0]})
        own = mind.latents(torch.cat([x.flatten(0, 1), x_far, e["x"]]), torch.cat([stir.flatten(0, 1), torch.zeros_like(x_far), e["stir"]]))    # all in one, for the encoders measure what they are shown
        own, theirs = own[:, :many + far], own[:, many + far:]
        d = torch.zeros(many + far + 1, MINE, device=own.device).index_add(0, b["on"], b["shows"]).index_add(0, b["off"], b["shows"], alpha=-1)
        shown = (d[:many].view(T + 1, bodies, MINE).cumsum(0) + b["whole"]).flatten(0, 1)
        y = mind.through(own, torch.cat([shown, d[many:-1] + b["far_whole"]]), torch.cat([b["grasped"][:bodies].repeat(T + 1), b["grasped"][bodies:]]))
        if "ends" in b:
            row = e["at"].repeat_interleave(GHOSTS)
            shown = shown[row + bodies] + torch.zeros(len(row), MINE, device=own.device).index_add(0, e["to"], b["shows"][e["new"]]).index_add(0, e["of"], b["shows"][e["old"]], alpha=-1)
            e["y"] = mind.through(theirs, shown, b["grasped"][row % bodies]).view(LEVELS, -1, GHOSTS, N)
        with torch.no_grad():
            first = torch.cat([torch.arange(bodies, device=own.device), torch.arange(many, many + far, device=own.device)])
            by = F.pad((y[:, first] - mind.through(own[:, first], b["told"], b["told_sure"]))[..., :MINE], (0, N - MINE)).unflatten(-1, (SLOTS, PAIRS))
        for name, part in (("state", by[:, :bodies]), ("far", by[:, bodies:])):
            if b[name] is not None:
                b[name] = {**b[name], **{k: b[name][k] + part for k in ("re", "a_re")}}
        return *(v[:, :many].view(LEVELS, T + 1, bodies, N) for v in (own, y)), *(v[:, many:] for v in (own, y))

    def _ready(self, b: dict, x, dx, y, news) -> tuple:
        n = b["bodies"]
        kin = (torch.arange(T, device=self.device).unsqueeze(1) * n + b["kin"]).flatten()
        pre, effect, deed = self.mind.ready(x[1:].flatten(0, 1), dx.flatten(0, 1), y[:, 1:].flatten(1, 2), y[:, :-1].flatten(1, 2), news.flatten(0, 1), kin, b["parted"].flatten())
        return pre.view(LEVELS, T, n, -1), effect.view(T, n, -1), deed.view(T, n, -1)

    def live_again(self, b: dict) -> dict:
        mind, bodies = self.mind, b["bodies"]
        x, dx, x_far, stir = self.sights(b)
        own, y, own_far, y_far = self.latents(b, x, x_far, stir)
        clock = b["state_clock0"] + b["dt"].cumsum(0)
        news = news_of(b["gain"], b["cost"], b["ended"], b["jump"], b["dt"], b["count"], clock)
        pre, effect, deed = self._ready(b, x, dx, y, news)
        fade = fade_of(b["dt"], b["ended"])
        fresh = b["fresh"].view(-1, 1, 1)                                                      # bodies that had just arrived: how they were born can still be changed
        s, signs = {**b["state"], "links": torch.where(fresh, mind.born, b["state"]["links"])}, b["signs"]
        moves, codes = Moves(mind, b, clock), torch.where(b["fresh"][b["owner"]].unsqueeze(1), mind.newborn.repeat(LEVELS), b["codes"])
        found, halves = {k: b.pop(k) for k in ("feats", "touched")}, torch.from_numpy(HALVES).to(y.device)    # they change where they are, and nobody else may take them for what was known when the stretch began
        sign, sure, kept = signs[b["rows"]], b["sure"].float(), {k: [] for k in KEPT + ("wrong", "h_fore", "first", "adds", "held", "went", "code", "did", "driven")}
        places = Within(b["round"][0], T, y.device)
        lies = [Rewritten(places.side, places.chair, places.sides, b["sure"], b["ended"] | b["jump"], *kind) for kind in KINDS]
        given = torch.stack([b["gain"], b["cost"]], -1).clamp(-4, 4)
        # one moment at a time, each lying in memory for itself: whoever melts the steps of a moment into few would take it for a mark of the moment where in a whole stretch it lay
        every = {"y": y[:, 1:].unbind(1), "pre": pre.unbind(1), "effect": effect.unbind(0), "deed": deed.unbind(0), **{k: v.unbind(0) for k, v in (("dt", b["dt"]), ("jump", b["jump"]), ("gain", b["gain"]), ("fade", fade), ("tick", b["tick"]), ("sure", sure), ("want", b["want"]),
                                                                                                                       ("begun", b["begun"]))}}
        for t in range(T):
            i, j = b["cut"][t], b["cut"][t + 1]
            kept["held"].append(s["clock"])
            kept["went"].append(s["since"] + b["dt"][t])
            said = places.read(s["a_re"], s["a_im"], mind.late(s, b["dt"][t]))
            now = {**{k: v[t] for k, v in every.items()}, "owner": b["owner"], "rows": b["rows"][i:j], "body": b["body"][i:j], "w": b["w"][i:j], "sign": sign[i:j], "said": torch.zeros_like(s["a_re"]) if said is None else said, "half": halves[t].expand(bodies)}
            s, codes, o = mind.beat(s, codes, {**{k: v.clone() for k, v in now.items()}, **found, "does": b["does"], "lasts": b["lasts"]})
            mind.renew(**found, tick=b["tick"][t], owner=b["owner"])
            s.update(zip(STANDS, Evened.apply(torch.stack([s[k] for k in STANDS], 2), self.asks[:, :LEVELS]).unbind(2)))
            codes = EvenedWords.apply(codes, b["owner"], bodies, self.asks)
            places.write(o["first"], sure[t])
            at = [x.at(s["re"].detach(), s["im"].detach()) for x in lies]
            s["read"] = mind.listen(s["heed"], torch.cat([x.read(i) for x, i in zip(lies, at)], -1))
            for x, i, what, weight in zip(lies, at, (o["note"], given[t]), (s["heed"][:, 2], torch.ones_like(sure[t]))):
                x.write(i, what, weight, b["sure"][t] | b["ended"][t])
            for k in KEPT:
                kept[k].append(s[k])
            for k in ("wrong", "h_fore", "first", "adds", "did", "driven"):
                kept[k].append(o[k])
            kept["code"].append(codes[:, :CODE].index_select(0, b["free"]["row"][b["free_cut"][t]:b["free_cut"][t + 1]]))
            moves.known.append(codes[:, :CODE].index_select(0, moves.used))
            moves.works.append(mind.work(found["feats"].index_select(0, moves.used)))
        code, moves.known, moves.works = torch.cat(kept.pop("code")), torch.stack(moves.known), torch.stack(moves.works)
        out = {k: torch.stack(v) for k, v in kept.items()}
        out.update(last=(s, codes), lies=lies, moves=moves, codes=codes[:, :CODE], **found, y=y, y_far=y_far, own=own, own_far=own_far, news=news, time=clock, life=b["state_lives0"] + b["jump"].cumsum(0), code=code, sign=signs[b["free"]["row"]])
        return out

    @staticmethod
    def look(o: dict, body, upto):
        """What lies where states of these bodies stand, as far as it was written in so many moments: see notes.py."""
        return lambda re, im: torch.cat([x.read(x.at(re, im), body, upto) for x in o["lies"]], -1)

    # ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ foresight
    def pairs(self, b: dict, o: dict) -> tuple:
        """Any moment to any later one, on every level: in the stretch, and to or from other times of the visit. One evaluation of the cell for each. The partners of the latents are foreseen as well: a state without
        the right ones is none that ever occurs, and whoever is sent there, a ghost or a thought, would ask and read in the wrong place. And from some of the foreseen states it is foreseen once more how it goes on.
        The moves are told in the words of the first moment, and now and then by nothing but their code, as those of skills and thoughts are. What was done between this stretch and another time of the visit nobody can
        tell from here: there is nothing where they would stand."""
        mind, bodies, dice, dev, many = self.mind, b["bodies"], self.dice, self.device, b["n_far"]
        beside = torch.zeros((), device=dev)
        time, life = torch.cat([o["time"].flatten(), b["far_clock0"]]), torch.cat([o["life"].flatten(), b["far_lives0"]])
        sure = torch.cat([b["sure"].flatten(), torch.ones(many, dtype=torch.bool, device=dev)])
        above, wrong, expect, count = mind.above(o["re"], o["im"], o["want"]), [], [], []
        if many:
            far_above, of = mind.above(b["far"]["re"], b["far"]["im"], b["far"]["want"]), b["far_of"].cpu().numpy()
            far_first = b["far_clock0"].cpu().numpy() < b["state_clock0"].cpu().numpy()[of] + 1e-3

        def told(does):
            return torch.cat([does[:, :KNOT], does[:, KNOT:] * torch.from_numpy(dice.random((len(does), 1)) > ONLY).to(dev)], 1)
        for level, (lo, hi) in enumerate(FAR):
            n = bodies * 24
            t0, b0 = dice.integers(0, T - 1, n), np.tile(np.arange(bodies), 24)
            t1 = np.minimum(t0 + np.maximum(1, np.exp(dice.uniform(math.log(lo), math.log(hi + 1), n))).astype(int), T - 1)
            src, dst = t0 * bodies + b0, t1 * bodies + b0                                      # flat places: (t, body) in the stretch, or beyond it the glimpses
            if many and level:
                g = np.arange(many).repeat(3 if level == 1 else 5)
                t = dice.integers(0, T, len(g)) * bodies + of[g]
                src, dst = np.concatenate([src, np.where(far_first[g], T * bodies + g, t)]), np.concatenate([dst, np.where(far_first[g], t, T * bodies + g)])
            src, dst = torch.from_numpy(src).to(dev), torch.from_numpy(dst).to(dev)
            ok = (life[src] == life[dst]) & sure[src] & sure[dst] & (time[dst] > time[src])
            src, dst = src[ok], dst[ok]

            def at(name, per_level=True, place=src, level=level):
                x = o[name] if name != "above" else above
                x = (x[:, level] if per_level else x).flatten(0, 1)
                if many:
                    y = b["far"][name] if name != "above" else far_above
                    x = torch.cat([x, y[level] if per_level else y])
                return x[place]
            y, dt = torch.cat([o["y"][level, 1:].flatten(0, 1), o["y_far"][level]])[dst].view(-1, SLOTS, PAIRS), time[dst] - time[src]
            near = torch.nonzero(torch.maximum(src, dst) < T * bodies).squeeze(-1)
            mu = torch.zeros(len(src), KNOT + WAY, device=dev).index_copy(0, near, told(o["moves"](src[near] // bodies, dst[near] // bodies, src[near] % bodies)[0]))
            ahead, side, _ = mind.foresee(level, at("re"), at("im"), mu, at("above"), at("read", False), at("links", False), dt)
            wrong.append((y - ahead).square().mean((-1, -2)))
            beside = beside + (at("im", True, dst).detach() - side).square().mean((-1, -2)).sum() / max(len(src), 1)
            # and on from there, as thought goes
            on = torch.nonzero((dst < (T - 1) * bodies) & (src < T * bodies) & (torch.arange(len(dst), device=dev) < bodies * 8)).squeeze(-1)
            t = dst[on] // bodies
            last = torch.minimum(t + torch.from_numpy(np.maximum(1, np.exp(dice.uniform(math.log(lo), math.log(hi + 1), len(on)))).astype(int)).to(dev), torch.tensor(T - 1, device=dev)) * bodies + dst[on] % bodies
            fine = (life[last] == life[dst[on]]) & sure[last]
            on, last = on[fine], last[fine]
            if len(on):
                does, more = o["moves"](dst[on] // bodies, last // bodies, last % bodies, src[on] // bodies)
                then, side, _ = mind.foresee(level, ahead[on], side[on], told(does), at("above", True, src[on]), at("read", False, src[on]), at("links", False, src[on]), more)
                beside = beside + .5 * ((o["y"][level, 1:].flatten(0, 1)[last].view_as(then) - then).square() + (at("im", True, last).detach() - side).square()).mean((-1, -2)).mean()
            expect.append(mind.expected(at("felt"), dt))
            count.append(len(src))
        return wrong, expect, count, beside

    def asked(self, b: dict, o: dict, goal, value) -> tuple:
        """What a ghost has to tell, asked of the moves that were really made. How it fares on the way: what was gained there, what it cost and whether life ended is known by now. And what may be hoped for where it
        comes to: there it stands in a state that nobody has lived but only foreseen; so hope is asked in such states too, and learns from all that has come from there on. Gives back what the answers have in common with
        what has come (gain, cost, end), and with what hope says where the body really is by then (utility, cost, what can still be learned): 1 when they are the same."""
        mind, dev, n = self.mind, self.device, ASKED * b["bodies"]
        t0 = self.dice.integers(0, T - 2, n)
        t1 = np.minimum(t0 + np.exp(self.dice.uniform(0, math.log(T), n)).astype(int), T - 2)
        t0, t1, who = (torch.from_numpy(x).to(dev) for x in (t0, t1, np.tile(np.arange(b["bodies"]), ASKED)))
        s = {k: o[k][t0, :, who].transpose(0, 1) if k in PER_LEVEL else o[k][t0, who] for k in ("re", "im", "q", "want", "since", "clock", "read", "heed", "links")}
        re, im, (told, _) = go(mind, s, *(x.unsqueeze(0) for x in o["moves"](t0, t1, who)))
        # how it fared, until it came there or life was over
        with torch.no_grad():
            over, away = (self.next_tick(b[k])[t0, who] for k in ("ended", "jump"))
            died = (over >= 0) & (over <= t1)
            stop = torch.where(died, over, t1)
            fine = (b["sure"][t0, who] & ((away < 0) | (away > stop) | (died & (away == stop)))).float()
            time = (b["dt"] * ~b["jump"]).cumsum(0)                                            # no span that counts holds a flight; and with one in it the sums below would run out of digits
            count = FADE ** (time - time[:1])                                                  # what a moment counts, seen from the first one
            since = torch.cat([count[:1], count[:-1]])
            came = [((x * since).cumsum(0)[stop, who] - (x * since).cumsum(0)[t0, who]) / count[t0, who] for x in (b["gain"], b["cost"])]
        gain, cost, end = told[0].split((mind.scale.n, mind.scale.n, 1), -1)
        loss = [.2 * ((mind.scale.loss(gain, came[0]) + mind.scale.loss(cost, came[1]) + F.binary_cross_entropy_with_logits(end.squeeze(-1), died.float(), reduction="none")) * fine).sum() / fine.sum().clamp_min(1)]
        with torch.no_grad():
            alike = [float(F.cosine_similarity(*((x - (x * fine).sum() / fine.sum().clamp_min(1)) * fine for x in pair), 0)) for pair in zip((mind.scale.value(gain), mind.scale.value(cost), end.squeeze(-1).sigmoid()), (*came, died.float()))]
        # what may be hoped for from there on
        ok = torch.nonzero((o["life"][t0, who] == o["life"][t1, who]) & b["sure"][t0, who] & b["sure"][t1, who]).squeeze(-1)
        if not len(ok):
            return [*loss, torch.zeros((), device=dev)], alike, [0.] * 3
        t0, t1, who = t0[ok], t1[ok], who[ok]
        s = {k: v[:, ok].detach() if k in PER_LEVEL else v[ok] for k, v in s.items()}
        worth = ask(mind, s, re[:, :, ok].detach(), im[:, :, ok].detach(), o["news"][t0, who], o["aim"][t0, who], self.look(o, who, t0 + 1))[0]
        same = (o["aim"][t0, who] == o["aim"][t1, who]).all(-1) & b["own"][who]                # what may be hoped for of a goal, as long as it is the same one
        loss.append(.2 * (mind.scale.loss(worth, goal[t1, who]) * torch.stack([torch.ones_like(same)] * 3 + [same], -1)).mean(0).sum())
        with torch.no_grad():
            told, true = (x[..., :3] for x in (mind.scale.value(worth), value[t1, who]))
            many = torch.zeros(b["bodies"], device=dev).index_add(0, who, torch.ones(len(ok), device=dev)).clamp_min(1).unsqueeze(1)
            told, true = (x - (torch.zeros(b["bodies"], 3, device=dev).index_add(0, who, x) / many)[who] for x in (told, true))
        return loss, alike, F.cosine_similarity(told, true, 0).tolist()

    def fork(self, o: dict, b: dict) -> tuple:
        """Copies of one body that were one until a moment and then used their hands otherwise. What all of them have in common cancels out: from the state they shared it is foreseen where the hand of each of them
        leads, and that has to be what sets them apart: not more, or foresight would make too much of every hand. What is not foreseen is measured against how far they come apart, above a floor that lies under both: so an
        eye that looks away has foreseen nothing.
        Gives back how surely it could be told from where they have come to whose hand that was, on every level, 0 by chance and 1 for sure; and how much of what sets them apart was foreseen, and how much there was."""
        mind, dev, loss, known, many, seen = self.mind, self.device, torch.zeros((), device=self.device), np.zeros(LEVELS), np.zeros(LEVELS), np.zeros((LEVELS, 2))
        for u, who in b["forks"]:
            k, one = len(who), who[0]
            who = torch.tensor(who, device=dev)
            above = mind.above(o["re"][:u + 1, :, one].transpose(0, 1), o["im"][:u + 1, :, one].transpose(0, 1), o["want"][:u + 1, :, one].transpose(0, 1)).transpose(0, 1)
            for level, (_, hi) in enumerate(FAR):
                t0 = torch.from_numpy(u - np.minimum(np.exp(self.dice.uniform(0, math.log(hi + 1), SPANS)).astype(int) - 1, u)).to(dev)
                t1 = torch.from_numpy(np.minimum(u + np.exp(self.dice.uniform(0, math.log(hi + 1), SPANS)).astype(int), T - 1)).to(dev)
                ok = (o["life"][t1][:, who] == o["life"][t0][:, who]) & b["sure"][t1][:, who] & b["sure"][t0][:, who]    # (spans, k)
                fine = torch.nonzero(ok.sum(1) > 1).squeeze(-1)
                if not len(fine):
                    continue
                t0, t1, ok = t0[fine], t1[fine], ok[fine]
                every = lambda x: x.unsqueeze(0).expand(k, *x.shape)                           # noqa: B023, E731
                does, dt = (x.view(k, len(fine), *x.shape[1:]) for x in o["moves"](t0.repeat(k), t1.repeat(k), who.repeat_interleave(len(fine))))
                ahead, _, _ = mind.foresee(level, *(every(o[x][t0, level, one]) for x in ("re", "im")), does, every(above[t0, level]), every(o["read"][t0, one]), o["links"][t0, one], dt)
                y, ahead = (x - (x * ok.unsqueeze(-1)).sum(1, keepdim=True) / ok.sum(1).view(-1, 1, 1) for x in (o["y"][level, 1:][t1][:, who], ahead.flatten(-2).transpose(0, 1)))    # (spans, k, N)
                left, all_ = ((x.square().sum(-1) * ok).sum(1) for x in (y - ahead, y))
                least, much = .01 * N * mind.spread[level] * ok.sum(1), 1 / (t1 - u + 1)       # the later, the farther they have come apart
                loss = loss + ((left + least) * much).sum() / ((all_ + least) * much).sum()
                with torch.no_grad():
                    off = (y.unsqueeze(2) - ahead.unsqueeze(1)).square().sum(-1)               # where each has come to, against where the hand of each leads, both seen from the middle of them all
                    like = (-off / (left / ok.sum(1) + 1e-6).view(-1, 1, 1)).masked_fill(~(ok.unsqueeze(1) & ok.unsqueeze(2)), -1e4)
                    by_chance = 1 / ok.sum(1)
                    known[level] += float((((like.softmax(2).diagonal(dim1=1, dim2=2) * ok).sum(1) / ok.sum(1) - by_chance) / (1 - by_chance)).mean())
                    many[level] += 1
                    seen[level] += [float((x * ok.unsqueeze(-1)).sum()) for x in (2 * y * ahead - ahead.square(), y.square())]
        return loss / max(many.sum() / LEVELS, 1), (known / np.maximum(many, 1)).tolist(), seen

    def lesson(self, o: dict, b: dict, forks: list) -> tuple:
        """What fingers bring about is told in a straight line from what is known of them, and has to be what sets copies of one body apart in the slots kept for the hand: in every moment since they parted, as long as at
        least two of them are still in that life. forks: when, who, and in which words what they did is told if not in those of the moment. Gives back how much of it was told on every level, 1 for all of it and 0 for
        nothing."""
        mind, loss, known = self.mind, [], []
        for u, who, words in forks:
            who = torch.tensor(who, device=self.device)
            on = b["parted"][u + 1:, who]                                                      # (moments, copies)
            on = on * (on.sum(1, keepdim=True) > 1)
            many = on.sum(1)
            if (many > 0).sum() < 4:
                continue
            told = torch.einsum("tcw,lwm->ltcm", o["moves"].straight(u, who, words), mind.lead[:, :, :MINE])
            y, told = ((x - (x * on.unsqueeze(-1)).sum(2, keepdim=True) / many.clamp_min(1).view(-1, 1, 1)) * on.unsqueeze(-1) for x in (o["y"][:, u + 2:, who, :MINE], told))
            left, all_ = (x.square().sum((2, 3)) for x in (y - told, y))                       # (L, moments)
            least = .01 * MINE * mind.spread[:, None] * many + 1e-9                            # where they hardly come apart there is little to tell, and next to nothing has been told
            much = 1 / torch.arange(1, len(on) + 1, device=self.device)                        # the later, the farther they have come apart
            left, all_ = (((x + least) * much).sum(1) for x in (left, all_))                   # a share of sums, so that nothing is gained by coming apart in few moments only
            loss.append((left / all_).sum())
            known.append((1 - left.detach() / all_.detach()).clamp(-1, 1))
        if not loss:
            return torch.zeros((), device=self.device), []
        return torch.stack(loss).mean(), torch.stack(known).mean(0).tolist()

    def daily(self, b: dict, o: dict, sign: bool = False) -> tuple:
        """A finger does the same each time: the eye is to see the world in such a way that this is so, and every moment of every visit teaches it. What each finger has brought about in one part of a visit is read off in a
        straight line, and must tell in a straight line what hands bring about in another part of it: at another time, for copies of one body live through the same time much alike. What was done and what came of it count
        only as far as the situation does not tell them: which stretch it was, and what the slots kept for the hand showed just before; for what would have come anyway, and only happened while the hand did what it does in
        such a place, is not its work. What is not told is measured against all that there was to tell, above a floor that lies under both: so an eye that sees nothing of the hands has told nothing. Gives back how far what
        was told goes with what came, on every level: 1 where it is the same. But a little of that is owed to chance: what one part owes to it is found again in the other when both are freed together, and copies have a past in
        common. That does no harm to the lesson; where it is to be a sign, 0 for chance, either part is freed by itself, what copies lived as one counts once, and those that lived through the same time stand on one side."""
        dev, base, doubt, loss, known = self.device, torch.tensor(b["base"], device=self.device), self.mind.doubts(), [], [[] for _ in range(LEVELS)]
        when, half = torch.arange(T, device=dev).repeat_interleave(torch.tensor(b["cut"], device=dev).diff()), torch.arange(T, device=dev) // (T // 2)
        good = b["sure"] & ~b["jump"]
        good = good & F.pad(good[:-1], (0, 0, 1, 0))
        for u, who in b["forks"] if sign else ():
            good[:u + 1, torch.tensor(who[1:], device=dev)] = False
        for who in b["hands"]:                                                                 # bodies with the same fingers
            many, at = len(who), torch.tensor(who, device=dev)
            mine = torch.nonzero(torch.isin(b["body"], at)).squeeze(-1)
            row = torch.zeros(b["bodies"], dtype=torch.long, device=dev).index_put((at,), torch.arange(many, device=dev))[b["body"][mine]]
            use = torch.zeros(T, many, int(base[who[0] + 1] - base[who[0]]), device=dev).index_put((when[mine], row, b["rows"][mine] - base[b["body"][mine]]), b["w"][mine, 0], accumulate=True)
            part = half.unsqueeze(1) * many + torch.arange(many, device=dev)                   # (T, stretches): half stretches, and from one half of the times something is learned that is asked of the others
            times = np.unique([b["k"][i] for i in who], return_inverse=True)[1] if sign else np.arange(many)
            first = np.isin(np.arange(2 * (times.max() + 1)), self.dice.permutation(2 * (times.max() + 1))[:times.max() + 1])
            first = torch.from_numpy(first[np.concatenate([times, times + times.max() + 1])]).to(dev)
            for level, span in enumerate(WHILE):
                n = T - span + 1
                ok = good[:, at].unfold(0, span, 1).all(-1) & (part[:n] == part[span - 1:])
                ok = torch.cat([torch.nonzero((ok & side).flatten()).squeeze(-1) for side in (first[part[:n]], ~first[part[:n]])])
                one, two = (torch.nonzero(first[part[:n].flatten()[ok]] == side).squeeze(-1) for side in (True, False))
                if min(len(one), len(two)) < 16:
                    continue
                did = torch.cat([use.unfold(0, span, 1).sum(-1)] + [F.pad(use, (0, 0, 0, 0, late, 0))[:n] for late in range(1, 1 + LATE)], -1).flatten(0, 1)[ok]
                was, came = (y[:, at, :MINE].flatten(0, 1)[ok] for y in (o["y"][level, :n], o["y"][level, span:]))
                rest = []
                for some in (one, two) if sign else (slice(None),):
                    x = was[some] - was[some].mean(0)
                    there = torch.cat([F.one_hot(part[:n].flatten()[ok][some], 2 * many).float(), x / x.square().mean(0).clamp_min(1e-6).sqrt()], 1)
                    tells = torch.linalg.solve_ex(there.T @ there + torch.eye(there.shape[1], device=dev), there.T)[0]
                    rest.append((did[some] - there.detach() @ (tells.detach() @ did[some]), came[some] - there @ (tells @ came[some])))
                did, came = (torch.cat(x) for x in zip(*rest))                                 # one side after the other, as they lay before
                like = did @ did.T
                size = like.diagonal().mean()
                if size < 1e-6:
                    continue
                for i, j in ((one, two), (two, one)):
                    guess, most = like[j][:, i] / size @ torch.linalg.solve_ex(like[i][:, i] / size + doubt[level] * torch.eye(len(i), device=dev), came[i])[0], came[j].square().sum()
                    least = .01 * MINE * self.mind.spread[level] * len(j)
                    loss.append(((came[j] - guess).square().sum() + least) / (most + least))
                    known[level].append([float(x.detach()) for x in ((guess * came[j]).sum(), guess.square().sum(), most + least)])
        if not loss:
            return torch.zeros((), device=dev), []
        both = [np.sum(x, 0) if x else np.zeros(3) for x in known]
        return STEADY * torch.stack(loss).mean(), [float(x[0] / max(np.sqrt(x[1] * x[2]), 1e-9)) for x in both]

    def lessons(self, b: dict, o: dict) -> list:
        """What bodies have found out about their fingers by the end of one stretch, all copies together, is tried where they part a later time, with nothing of what was learned in between. A finger learns only after
        a parting what sets one apart from the others, and only the next one tells whether that was worth learning. The same as `lesson` takes."""
        if not b["tried"]:
            return []
        out, moves, dev = [], o["moves"], self.device
        when = torch.arange(T, device=dev).repeat_interleave(torch.tensor(b["cut"], device=dev).diff())
        for u, who, early, since, left in b["tried"]:
            n, late = b["base"][who[0] + 1] - b["base"][who[0]], when > since
            use = torch.zeros(len(b["codes"]), device=dev).index_add(0, b["rows"][late], b["w"][late, 2])
            use, codes = (torch.stack([x[b["base"][e]:b["base"][e] + n] for e in early]) for x in (use.unsqueeze(1), o["codes"]))
            most = use.sum(0)
            found = torch.where(most > 0, (codes * use).sum(0) / most.clamp_min(1e-6), codes[0])    # (fingers, CODE), as it is where copies come together again
            feats = torch.stack([o["feats"][b["base"][e]:b["base"][e] + n] for e in early])
            feats = torch.where((most > 0).view(-1, 1, 1, 1), (feats * use.view(*use.shape[:2], 1, 1, 1)).sum(0) / most.clamp_min(1e-6).view(-1, 1, 1, 1), feats[0])
            work = self.mind.work(torch.cat([feats[..., :MINE] * left, feats[..., MINE:]], -1))
            words, works = moves.known[-1], moves.works[-1]
            for w in who:
                mine = torch.nonzero(b["owner"][moves.used] == w).squeeze(-1)
                words, works = (x.index_copy(0, mine, y[moves.used[mine] - b["base"][w]]) for x, y in ((words, found), (works, work)))
            out.append((u, who, (words, works)))
        return out

    @staticmethod
    def fates(b: dict, hope, came) -> tuple:
        """Ghosts ask hope one thing only: which of several futures of one body is the better one. It learns that from copies of one body and what has become of them; both weighed, (T, bodies). Gives back how much
        alike the two are, 1 for the same."""
        apart = [x[u + 1:-1, who] for x in (hope, came) for u, who in b["forks"] if u < T - 2]    # (moments, copies) for every fork
        if not apart:
            return torch.zeros((), device=came.device), 0.
        return Learner.told_apart(apart[:len(apart) // 2], apart[len(apart) // 2:])

    @staticmethod
    def told_apart(guess: list, came: list) -> tuple:
        """(.., copies) each: how much better or worse than its siblings a copy was thought to fare, against how it really fared."""
        guess, came = (torch.cat([(x - x.mean(-1, keepdim=True)).flatten() for x in v]) for v in (guess, came))
        most = torch.maximum(came.square().sum(), guess.detach().square().sum())               # who thinks copies far apart that fared alike is not told so louder than anybody else
        return .3 * (guess - came).square().sum() / (most + .01 * len(came)), float(F.cosine_similarity(guess.detach(), came, 0))

    def ghosts(self, *more) -> tuple:
        told, true = self.sent(*more)
        return self.told_apart(told, true) if told else (torch.zeros((), device=self.device), 0.)

    def sent(self, b: dict, o: dict, came, value, fade, weigh) -> tuple:
        """Ghosts have one thing to do: to tell which hand leads to the better future. Where copies of one body parted, a ghost is sent along with the moves that each of them has really made, and what it tells is
        held against what has really come of them: what came on the way, and from where the ghost was left, the mean of what still came and of what was to be hoped for there. came, value: (T, bodies, streams); fade:
        what the next moment counts. Gives back both, (SPANS, copies) for every parting."""
        mind, dev, told, true = self.mind, self.device, [], []
        run = F.pad(fade.clamp_min(1e-9).log().cumsum(0), (0, 0, 0, 0, 1, 0))
        for u, who in b["forks"]:
            if u > T - 4:
                continue
            t1 = torch.from_numpy(np.minimum(u + np.exp(self.dice.uniform(math.log(2), math.log(LATER * 2), SPANS)).astype(int), T - 2)).to(dev)
            one, who = who[0], torch.tensor(who, device=dev)
            s = {k: (o[k][u, :, one].unsqueeze(1) if k in PER_LEVEL else o[k][u, one].unsqueeze(0)).expand(*([LEVELS] if k in PER_LEVEL else []), SPANS, *o[k].shape[3 if k in PER_LEVEL else 2:])
                 for k in ("re", "im", "q", "want", "since", "clock", "read", "heed", "links")}
            re, im, way = go(mind, s, *(x.view(len(who), SPANS, *x.shape[1:]) for x in o["moves"](torch.full((len(who) * SPANS,), u, device=dev), t1.repeat(len(who)), who.repeat_interleave(SPANS))))
            ground = (x[u, one].unsqueeze(0).expand(SPANS, -1) for x in (o["news"], o["aim"]))
            good, done = how_good(mind, {k: v.detach() for k, v in s.items()}, re.detach(), im.detach(), way, *ground, weigh[one], self.look(o, torch.full((SPANS,), one, device=dev), torch.full((SPANS,), u + 1, device=dev)))
            told.append((good + (weigh[one, 3] - NEARER) * done).T)                            # how much of a goal was brought about counts here as it does for skill
            rest = (run[t1][:, who] - run[u, who]).exp() * (value[t1][:, who] - came[t1][:, who]) / 2
            true.append(((came[u, who] + rest) * weigh[one]).sum(-1))
        return told, true

    # ----------------------------------------------------------------------------------------------------------------------------------------------------------------- one part of an update
    def _put(self, batch: list, glimpses: list, now: int) -> dict:
        return put_together(batch, glimpses, now, {k: (v[:, 0] if k in PER_LEVEL else v[0]).cpu().numpy() for k, v in self.mind.start(1, self.device).items()}, self.device)

    @torch.no_grad()
    def relive(self, batch: list, links, now: int) -> tuple:
        """Stretches lived through once more with other plastic connections, all side by side: links (tries, bodies, ..). How wrong every sheet of each of them was, against the spread, and the last one in its
        hopes, over every four moments of the last three quarters: (parts, tries, bodies, SHEETS). And what became of the connections."""
        mind, many, b = self.mind, len(links), self._put(batch, [], now)
        used, place = torch.unique(b["rows"], return_inverse=True)                             # of the fingers only those that were used: a board may have thousands
        n, each, whose, signs = b["bodies"], len(used), b["owner"][used], b["signs"][used]
        x, dx, x_far, stir = self.sights(b)
        y = self.latents(b, x, x_far, stir)[1]
        news = news_of(b["gain"], b["cost"], b["ended"], b["jump"], b["dt"], b["count"], b["state_clock0"] + b["dt"].cumsum(0))
        pre, effect, deed = self._ready(b, x, dx, y, news)
        fade = fade_of(b["dt"], b["ended"])

        def side(v, d=0):                                                                      # the same for every try
            return v.repeat(*[many if i == d else 1 for i in range(v.ndim)])
        s = {**{k: side(v, 1 if k in PER_LEVEL else 0) for k, v in b["state"].items()}, "links": links.flatten(0, 1).to(self.device)}
        found, does, lasts, halves = {k: side(b[k][used]) for k in ("feats", "touched")}, side(b["does"][used]), side(b["lasts"]), torch.from_numpy(HALVES).to(self.device)
        codes, shift, err = side(b["codes"][used]), torch.arange(many, device=self.device).unsqueeze(1), torch.zeros(T // 4, many, n, SHEETS, device=self.device)
        for t in range(T):
            i, j = b["cut"][t], b["cut"][t + 1]
            rows, sure, owner = place[i:j], b["sure"][t].float(), (whose + shift * n).flatten()
            s, codes, o = mind.beat(s, codes, {"owner": owner, "rows": (rows + shift * each).flatten(), "body": (b["body"][i:j] + shift * n).flatten(), "w": side(b["w"][i:j]), "sign": side(signs[rows]), "dt": side(b["dt"][t]),
                                               "y": side(y[:, t + 1], 1), "pre": side(pre[:, t], 1), "gain": side(b["gain"][t]), "fade": side(fade[t]), "effect": side(effect[t]), "deed": side(deed[t]), "tick": side(b["tick"][t], 1), "sure": side(sure),
                                               "want": side(b["want"][t], 1), "begun": side(b["begun"][t]), "jump": side(b["jump"][t]), "half": halves[t].expand(many * n), "does": does, "lasts": lasts, **found})
            mind.renew(**found, tick=side(b["tick"][t], 1), owner=owner)
            err[t // 4] += torch.cat([(o["wrong"].mean(-1) / mind.spread[:, None]), o["moved"].square().unsqueeze(0)]).view(SHEETS, many, n).movedim(0, -1) * sure.unsqueeze(-1)
        return err[T // 16:].cpu(), s["links"].view(links.shape).cpu()

    def gradient(self, batch: list, glimpses: list, now: int, taught: tuple | None = None, looks: list = ()) -> dict:
        """What these stretches want of the slow weights is added to their gradients. taught: what has helped in unrelated worlds; looks: visits in which hands were tried out (looks.py). Gives back the vital signs."""
        mind, dev = self.mind, self.device
        mind.train()
        b = self._put(batch, glimpses, now)
        apart = lambda r, q: "fork" not in r or "fork" not in q or r["fork"] != q["fork"]                                                                                                       # noqa: E731
        litter = {r["visit"]: r["fork"][0] for r in batch if "fork" in r}                      # copies of one body share its wires: what one of them leaves to another is not passed on, it lasts
        body = [litter.get(r["visit"], r["visit"]) for r in batch]
        b["two"] = [(i, j, body[i] == body[j]) for i, r in enumerate(batch) for j, q in enumerate(batch) if i != j and r["name"] == q["name"] and r["round"][0] <= q["round"][0] and apart(r, q)]    # an earlier and a later time
        self.many = max(1, len(batch) // 16)
        b["two"] = [b["two"][i] for i in sorted(self.dice.permutation(len(b["two"]))[:TWO * self.many].tolist())]
        o = self.live_again(b)
        bodies, sure, jump = b["bodies"], b["sure"].float(), b["jump"]
        loss, sign = {}, {}
        # foresight, step by step and at every distance; what slow weights and plastic connections foresee alone, and what is foreseen with the field, count the same
        wrong, raw = o["wrong"].mean(-1), o["first"].square().mean(-1)                         # (T, L, B)
        weight = torch.where(b["tick"], 1., .1) * sure.unsqueeze(1)
        by_level, by_field = ((x * weight).sum((0, 2)) / weight.sum((0, 2)).clamp_min(1) for x in (raw, wrong))
        far, expect, count, loss["beside"] = self.pairs(b, o)
        far_level = torch.stack([x.sum() / max(n, 1) for x, n in zip(far, count)])
        loss["foresight"] = .5 * (by_level + by_field).sum() + far_level.sum()
        loss["fork"], whose, hand = self.fork(o, b)
        hand = (hand[:, 0] / np.maximum(hand[:, 1], 1e-9)).clip(-1, 1).tolist()                # 1 for all of it, 0 for nothing and less for what is worse than nothing
        loss["deeds"], told = self.lesson(o, b, [(*x, None) for x in b["forks"]])
        loss["lesson"], found = self.lesson(o, b, self.lessons(b, o))
        loss["steady"], same = self.daily(b, {"y": o["own"]})                                  # what the eye shows by itself
        sign.update(forks=float(len(b["forks"])), **({"whose": whose, "hand": hand} if b["forks"] else {}), **{k: v for k, v in (("told", told), ("found", found), ("same", same)) if v})
        # every level learns to expect its own error
        rel = (wrong.detach() / mind.spread[:, None]).clamp(.003, 20)
        near = mind.expected(o["held"], o["went"]).clamp_min(1e-3)
        near = ((rel / near + near.log()) * weight).sum() / weight.sum().clamp_min(1)
        rel, expect = torch.cat([x.detach() / mind.spread[i] for i, x in enumerate(far)]).clamp(.003, 20), torch.cat(expect).clamp_min(1e-3)
        loss["clock"] = .1 * (near + (rel / expect + expect.log()).sum() / max(sum(count), 1))
        # the ways out of the plastic sheets turn to where most is left unforeseen
        off = o["first"].detach() * sure.view(T, 1, -1, 1)                                     # (T, L, B, N)
        ways = mind.tell.unsqueeze(0)
        loss["ways"] = .1 * ((off - (off @ ways.transpose(2, 3)) @ ways).square().sum((0, 2, 3)) / off.square().sum((0, 2, 3)).clamp_min(1e-6)).sum()
        # against collapse, seen only in what changes within a visit, and in what the eye shows by itself
        y, y_far = o["own"][:, 1:], o["own_far"]
        share = torch.ones(bodies, device=dev).index_add(0, b["far_of"], torch.ones(b["n_far"], device=dev))

        def within(y, y_far):
            centre = (y * sure.unsqueeze(-1)).sum(1).index_add(1, b["far_of"], y_far) / (sure.sum(0) + share - 1).clamp_min(1).unsqueeze(-1)
            return centre, (y - centre.unsqueeze(1)).flatten(1, 2), y_far - centre[:, b["far_of"]]
        centre, off, off_far = within(y, y_far)
        once = b["sure"].clone()
        for u, who in b["forks"]:                                                              # what copies of one body have in common counts once
            once[:u + 1, torch.tensor(who[1:], device=dev)] = False
        good = torch.nonzero(once.flatten()).squeeze(-1)
        pick = good[torch.from_numpy(self.dice.integers(0, max(len(good), 1), (LEVELS, max(SAMPLES * self.many // 3, SAMPLES * self.many - b["n_far"])))).to(dev)]
        some = lambda off, off_far: torch.cat([off.gather(1, pick.unsqueeze(-1).expand(-1, -1, N)), off_far], 1)                                                                                # noqa: E731
        group = some(off, off_far)
        strong, axes = (x.float().to(dev) for x in torch.linalg.eigh(mind.common.double().cpu()))    # the axes along which the latents have been moving lately, and how far
        by_chance, by_axis = self.sig(group, axes, self.together)
        loss["whole"] = LEVELS * (12. * by_chance + 6. * by_axis) + 1e-3 * centre.square().mean()
        # and no visit may hide behind the others: a latent that hardly moves in one of them is pushed apart there, however little it moves
        moves = ((y.square().mean(-1) * sure).sum(1) + torch.zeros(LEVELS, bodies, device=dev).index_add(1, b["far_of"], y_far.square().mean(-1))) / (sure.sum(0) + share - 1).clamp_min(1)
        moves = (moves - centre.square().mean(-1)).clamp_min(0).add(1e-6).sqrt()              # (L, B): how far it strays from its mean in every visit
        loss["apart"] = 2. * (1 - moves).clamp_min(0).square().mean(1).sum()
        # nor may the hidden partners outgrow what they accompany. No world holds them, and foresight, which learns to foresee them with the same weights by which they come about, follows wherever they go: so they would
        # grow and grow, until a level hears nothing but itself
        size = ((o["im"].square().mean((-1, -2)) * sure.unsqueeze(1)).sum(0) / sure.sum(0).clamp_min(1)).add(1e-6).sqrt()    # (L, B)
        loss["partners"] = 2. * (size - 2).clamp_min(0).square().mean(1).sum()
        with torch.no_grad():
            mind.spread.lerp_(some(*within(o["y"][:, 1:], o["y_far"])[1:]).square().mean((1, 2)), .05)    # how far foresight goes wrong is measured against all that there is to be foreseen
            mind.common.lerp_(group.transpose(1, 2) @ group / group.shape[1], .05)
        # which moves lay between two states
        free, acts, per = b["free"], b["acts"], self.per_joint(b)
        later, y = torch.arange(T, device=dev), o["y"][0, 1:]
        seen = [y] + [y[(later + k).clamp_max(T - 1)] - y for k in (1, 2, 4)]
        effect = mind.between(torch.cat(seen, -1).flatten(0, 1))
        lean = mind.lean(effect, o["code"], o["sign"], {**free, "paid": None})              # what a move has brought about does not tell what it was worth
        told, _ = self.told(lean, free, T * bodies, free["drawn"])
        same = (acts | b["led"]) & torch.cat([~jump[1:], torch.zeros_like(jump[:1])]) & b["sure"]    # also those of a hand that somebody else led
        # a move that chance has only let go on says nothing new, and could be told from what was done a moment ago: what counts is where a choice was made
        chose, chosen = self.chosen(free, T * bodies)
        loss["between"] = -1. * (told.view(T, bodies) * same * per).sum() / (same * chose).sum().clamp_min(1)
        loss["kin"], sign["alike"] = self.kinship(b, effect.view(T, bodies, -1), same)
        # what comes of it
        gain, cost, end = mind.outcome(o["h_fore"]).split((mind.scale.n, mind.scale.n, 1), -1)
        loss["outcome"] = .2 * ((mind.scale.loss(gain, b["gain"]) + mind.scale.loss(cost, b["cost"]) + F.binary_cross_entropy_with_logits(end.squeeze(-1), b["ended"].float(), reduction="none")) * ~jump).sum() / (~jump).sum()
        # what it is worth, and what to do
        aim, there = b["aim"], (b["aim"] != 0).any(-1, keepdim=True).float()                   # in its first moments a body has no goal yet
        way = (aim - o["y"][1, 1:].detach()) * there                                           # from before a goal was a change: it was a place
        aim = torch.where(b["old_goal"].view(1, -1, 1), way / way.square().sum(-1, keepdim=True).clamp_min(1e-6), aim)
        o["aim"] = torch.cat([aim, there], -1) * (b["own"] | ~b["old_goal"]).view(1, -1, 1)    # and a body that plays the game follows a scent
        more, signs, before = self.steer(b, o, mind.core(mind.context(o, o["news"], o["aim"])), raw.detach(), per)
        with torch.no_grad():                                                                  # how much more of a move can be told from what came of it than was known before it was made: buttons, joints
            jointed = torch.zeros(T * bodies, dtype=torch.bool, device=dev).index_fill(0, free["at"][free["joint"]], True)
            lift, often = (told - before.flatten()) * same.flatten(), torch.where(jointed, chosen, chose.flatten()) * same.flatten()
            sign["knows"] = [float((lift * k).sum() / (often * k).sum().clamp_min(1)) for k in (~jointed, jointed)]
        loss["again"] = self.hindsight(b, o, per)
        loss["dream"], sign["dreamt"] = self.dream(b, o)
        # what kept helping in worlds that have nothing in common becomes what every body is born with
        loss["born"] = .5 * (taught[1].to(dev) * (mind.born - mind.lent(taught[0].to(dev)).detach()).square()).sum() / LEVELS if taught is not None else torch.zeros((), device=dev)
        loss.update(more)
        if (law := self.sheets(looks)) is not None:
            loss["law"] = law
        if (law := self.kinds(looks)) is not None:
            loss["kinds"] = law
        sum(loss[k] for k in RECKONED).backward(inputs=self.skill, retain_graph=True)          # what was only reckoned teaches skill and thought, and nothing of it gets into the world model
        self.asks[1:] = 0
        sum(v for k, v in loss.items() if k not in RECKONED).backward()
        with torch.no_grad():
            sign.update({k: float(v.detach()) for k, v in loss.items()})
            sign.update(signs)
            sign["wrong"], sign["far"], sign["spread"] = by_level.tolist(), far_level.tolist(), mind.spread.tolist()
            sign["span"], sign["ticks"] = mind.lasts(o["felt"].transpose(0, 1)).mean((1, 2)).tolist(), b["tick"].float().mean((0, 2)).tolist()
            many = lambda e: torch.exp(-(e / e.sum(-1, keepdim=True) * (e / e.sum(-1, keepdim=True)).log()).sum(-1)).tolist()                                                                  # noqa: E731
            sign["rank"], sign["slots"] = many(strong.clamp_min(1e-9)), many(group.square().mean(1).view(LEVELS, SLOTS, -1).sum(-1))    # how many directions share what the latents do, and how many slots
            sign["moves"] = moves.mean(1).tolist()
            sign["still"] = float((moves[0] < .2).float().mean())
            sign["share"] = float(off.square().mean() / (off.square().mean() + (centre - centre.mean(1, keepdim=True)).square().mean()))
            sign["within"] = (1 - (raw * N * sure.unsqueeze(1)).sum((0, 2)) / ((o["first"] + o["adds"]).square().sum(-1) * sure.unsqueeze(1)).sum((0, 2)).clamp_min(1e-6)).tolist()    # what was learned in the visit saves this share of the error
            sign["places"] = (1 - (wrong * sure.unsqueeze(1)).sum((0, 2)) / (raw * sure.unsqueeze(1)).sum((0, 2)).clamp_min(1e-6)).tolist()    # and what was left at the places of the stretch this share of the rest
            sign["links"] = [float(o["links"][-1, ..., k].square().mean().sqrt()) for k in (0, -1)]      # what is quick in them, and what lasts
            sign["hint"] = float(o["hint"].square().mean().sqrt())
            usual, most, held = self.asks
            sign["evened"], sign["largest"] = (held / T).tolist(), torch.maximum(o["re"].abs(), o["im"].abs()).amax((0, 2, 3, 4)).tolist()    # how often a body was held; and how large the state of any of them grew
            usual.copy_(torch.where(usual > 0, usual * (1 + .05 * (most / usual.clamp_min(1e-30) - 1).clamp(-1, 1)), most))
            driven = o["driven"].transpose(0, 1).flatten(1)
            as_a_rule = driven.median(1).values
            sign["driven"] = (driven.amax(1) / as_a_rule).tolist()                             # how many times louder than usual the loudest of them was driven
            mind.usual.copy_(torch.where(mind.usual > 0, mind.usual.lerp(as_a_rule, .05), as_a_rule))
            sign["loud"], sign["says"] = mind.hears().view(2, LEVELS).tolist()                 # how loud every level hears its own state, and what its connections say
            sign["drive"] = mind.drives().flatten().tolist()                                   # and how strongly it drives itself
            sign["read"] = [float(x.square().mean().sqrt()) for x in o["read"].split((NOTE, READ - NOTE), -1)]
        return sign

    def kinship(self, b: dict, effect, same) -> tuple:
        """Like moves bring about like changes, whatever the body. From one half of a stretch it is found, by least squares solved at once, which changes belong to which moves; then the moves of the other
        half are told from what they changed. No code of any finger has a part in it: this teaches the eye to see what moves do."""
        half, made, bodies = T // 2, b["made"], b["bodies"]
        turn = torch.from_numpy(self.dice.random(bodies) < .5).to(self.device).view(1, -1, 1)
        halves = lambda x: (torch.where(turn, x[:half], x[half:]).transpose(0, 1), torch.where(turn, x[half:], x[:half]).transpose(0, 1))                                                       # noqa: E731
        (a, a_), (v, v_), (k, k_) = halves(effect), halves(made), halves(same.float().unsqueeze(-1))
        n = k.sum(1, keepdim=True).clamp_min(1)
        a0, v0 = (a * k).sum(1, keepdim=True) / n, (v * k).sum(1, keepdim=True) / n
        a, v = (a - a0) * k, (v - v0) * k
        like, a_ = a @ a.transpose(1, 2), a_ - a0
        most = torch.maximum(like.diagonal(dim1=1, dim2=2).sum(1), (a_ * k_).square().sum((1, 2)))    # where one half stood nearly still, next to nothing in it would tell of all that came in the other
        loose = F.softplus(self.mind.kin[1]) * most / n[:, 0, 0] + 1e-3
        guess = (a_ @ a.transpose(1, 2)) @ torch.linalg.solve_ex(like + loose.view(-1, 1, 1) * torch.eye(half, device=a.device), v)[0]
        # joints: what is left of their turns, against what there was. Buttons: how much more likely the one that was pressed has become, against how often it was pressed anyway
        ok, j = k_.squeeze(-1), b["jointed"].float()
        left = ((v_ - v0 - guess).square().sum(-1) * ok).sum(1) / ((v_ - v0).square().sum(-1) * ok).sum(1).clamp_min(1e-3)
        usual = torch.log((v0 * n).clamp_min(0) + .5)
        known = (usual > math.log(.75)).float()                                                # buttons that were pressed in both halves
        told = lambda x: (x - 1e9 * (1 - known)).log_softmax(-1)                                                                                                                               # noqa: E731
        more = ((told(usual + self.mind.kin[0].exp() * guess) - told(usual)) * v_ * known).sum(-1)
        more = (more * ok).sum(1) / ((v_ * known).sum(-1) * ok).sum(1).clamp_min(1)
        many = (n.view(-1) >= 8).float()
        joints, buttons = (left * j * many).sum() / (j * many).sum().clamp_min(1), (more * (1 - j) * many).sum() / ((1 - j) * many).sum().clamp_min(1)
        return joints * j.mean() - buttons * (1 - j).mean(), [float(buttons.detach()), float(1 - joints.detach()) if j.any() else 0.]

    @staticmethod
    def chosen(free: dict, n: int) -> tuple:
        """At which moments a choice was made: the share of the fingers for which chance was drawn anew, (T, B), and how many they were, flat."""
        drawn, many = (torch.zeros(n, device=free["drawn"].device).index_add(0, free["at"], v) for v in (free["drawn"], torch.ones_like(free["drawn"])))
        return (drawn / many.clamp_min(1)).view(T, -1), drawn

    @staticmethod
    def told(lp: tuple, free: dict, n: int, only=None):
        """How likely the moves were that were really made, and how open the choice was (0 to 1). only: which fingers count."""
        buttons, joints = lp
        b, j = free["button"], free["joint"]
        hit = b[free["pick"][b] == 1]
        pressed, turned = buttons[free["at"][hit], free["slot"][hit]], joints.gather(1, free["pick"][j].unsqueeze(1)).squeeze(1)
        if only is not None:
            pressed, turned = pressed * only[hit], turned * only[j]
        out = torch.zeros(n, device=buttons.device).index_put((free["at"][hit],), pressed).index_add(0, free["at"][j], turned)
        can = torch.zeros(n, device=out.device).index_add(0, free["at"][b], torch.ones(len(b), device=out.device))
        p = buttons.exp()
        wide = -(p * buttons.clamp_min(-30)).sum(1) / can.clamp_min(2).log()
        h, n_j = -(joints.exp() * joints).sum(1) / math.log(joints.shape[1]), torch.zeros(n, device=out.device).index_add(0, free["at"][j], torch.ones(len(j), device=out.device))
        wide = torch.where(n_j > 0, torch.zeros(n, device=out.device).index_add(0, free["at"][j], h) / n_j.clamp_min(1), wide)
        return out, wide

    @staticmethod
    def per_joint(b: dict):
        """A body with many joints must not speak louder than one with buttons."""
        n = torch.zeros(T * b["bodies"], device=b["dt"].device).index_add(0, b["free"]["at"][b["free"]["joint"]], torch.ones(len(b["free"]["joint"]), device=b["dt"].device))
        return 1 / n.clamp_min(1).sqrt().view(T, b["bodies"])

    # ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- steering
    def ponder(self, b: dict, o: dict, h) -> tuple:
        """Thought once more, as far as it went then. Gives back where it arrived, and where it stood before every inner step."""
        mind, flat, deep, stood = self.mind, h.flatten(0, 1), b["deep"].flatten(), []
        rows = torch.nonzero(deep > 0).squeeze(-1)
        if not len(rows):
            return h, stood
        above, *rest = (v.flatten(0, 1).detach() for v in (mind.above(o["re"], o["im"], o["want"]).transpose(1, 2), o["read"], o["heed"], o["links"]))
        x, stand, out, left = flat[rows], [o[k][:, :2].transpose(1, 2).flatten(0, 1).detach()[rows].transpose(0, 1) for k in ("re", "im")], flat, deep[rows]
        while len(rows):
            stood.append((rows, x))
            ground = (above[rows].transpose(0, 1), *(v[rows] for v in rest))
            x, stand = mind.think(x, stand, ground, self.still, self.look(o, rows % b["bodies"], rows // b["bodies"] + 1))
            left = left - 1
            on, end = torch.nonzero(left > 0).squeeze(-1), torch.nonzero(left == 0).squeeze(-1)
            out = out.index_put((rows[end],), x[end])
            rows, x, stand, left = rows[on], x[on], [v[:, on] for v in stand], left[on]
        return out.view_as(h), stood

    def learnable(self, o: dict):
        """What can still be learned is told from what was met and never from what is wished: otherwise the mind could raise its own reward by wishing."""
        mind = self.mind
        return F.softplus(mind.learnable(mind.core(mind.context({**o, "want": torch.zeros_like(o["want"])}, o["news"]))).squeeze(-1) - 3)

    @staticmethod
    def fate(b: dict, value, drop) -> tuple:
        """What every moment brought to the one before, and what it counted there, (T - 1, B, STREAMS) each; and all that really came from every moment on until the end of the stretch, and what may be hoped for there."""
        made = torch.where(b["old_goal"], b["hit"][1:].float(), b["brought"][1:].clamp(-1, 1))
        reward, came = torch.stack([b["gain"][1:], b["cost"][1:], drop[:-1], made], -1), value.clone()
        fade = fade_of(b["dt"][1:], b["ended"][1:]).unsqueeze(-1).repeat(1, 1, STREAMS)
        fade[..., 3] *= (b["aim"][1:] == b["aim"][:-1]).all(-1)                                # one goal is over, the next one is another matter
        for t in range(T - 2, -1, -1):
            came[t] = reward[t] + fade[t] * came[t + 1]
        return reward, fade, came

    def steer(self, b: dict, o: dict, h, wrong, per):
        mind, dev, bodies, free, acts, first = self.mind, self.device, b["bodies"], b["free"], b["acts"], h
        h, stood = self.ponder(b, o, h)
        worth, wish = mind.values_of(h), mind.finger_core(h)
        lp = mind.lean(wish.flatten(0, 1), o["code"], o["sign"], free)
        told, wide = (v.view(T, bodies) for v in self.told(lp, free, T * bodies))
        choice, chose = self.told(lp, free, T * bodies, free["drawn"])[0].view(T, bodies), self.chosen(free, T * bodies)[0]
        # calling skills: those within reach, and the one that thought itself has in mind
        want, lasts = mind.asks(h)
        called = b["called"].clamp_max(OFFER + 1)
        lived = torch.cat([b["want"][1:, 1], want[-1:].detach()])
        lived = torch.where((lived == 0).all(-1, keepdim=True), want.detach(), lived)          # where the world ended at once, nothing was left of what was called
        mine = torch.where((called == OFFER + 1).unsqueeze(-1), lived, want.detach())
        codes = torch.cat([b["offer"].expand(T, -1, -1, -1), mine.unsqueeze(2)], 2).flatten(0, 1)
        spans = torch.cat([b["offer_lasts"].expand(T, -1, -1), lasts.detach().unsqueeze(2)], 2).flatten(0, 1)
        call = mind.calls(h.flatten(0, 1), codes, spans)
        asked = b["asked"].float()
        called = call.gather(1, called.flatten().unsqueeze(1)).view(T, bodies) * asked
        drop = self.learnable(o)
        with torch.no_grad():
            value = mind.scale.value(worth)                                                    # (T, B, streams)
            reward, fade, came = self.fate(b, value, drop)
            ratio = torch.exp((told + called - b["logp"]).clamp(-20, 0)) * acts + (~acts).float()
            weigh = torch.tensor(WEIGHTS, device=dev)[b["own"].long()] / mind.size             # (B, streams)
            goal, back, whole = value.clone(), torch.zeros(bodies, STREAMS, device=dev), torch.zeros(T, bodies, device=dev)
            jumps = reward + fade * value[1:] - value[:-1]
            for t in range(T - 2, -1, -1):
                r = ratio[t].unsqueeze(-1)
                back = r * jumps[t] + fade[t] * CHAIN * r * back
                goal[t] = value[t] + back
                whole[t] = (jumps[t] * weigh).sum(-1) + fade[t, :, 0] * whole[t + 1] * ~b["tick"][t + 1, 1]    # what this step of the second level brought, from here to its end
            adv = reward + fade * goal[1:] - value[:-1]
            whose = torch.stack([~b["own"], torch.ones_like(b["own"]), torch.ones_like(b["own"]), b["own"]], -1)    # which bodies each stream is for
            mind.size.lerp_((adv.square() * whose).sum((0, 1)).div((T - 1) * whose.sum(0).clamp_min(1)).sqrt().clamp_min(.1), .05)
            pull, apart, came = (adv * weigh).sum(-1), came, (came * weigh).sum(-1)            # apart: stream by stream
            for u, who in b["forks"]:                                                          # what the same body has come to with other hands is the best measure there is
                pull[u:, who] = came[u:-1, who] - came[u:-1, who].mean(1, keepdim=True)
            pull = (pull * ratio[:-1]).clamp(-4, 4)
        ok = acts[:-1].float()
        each = mind.scale.loss(worth[:-1], goal[:-1])                                          # what may be hoped for of a goal is learned by those that have one of their own
        only = b["own"].view(1, -1, 1) * (bodies / b["own"].sum().clamp_min(1))
        loss = {"worth": .3 * torch.cat([each[..., :3], each[..., 3:] * only], -1).mean((0, 1)).sum()}
        loss["hope"] = .1 * (o["hope"][:-1] - goal[:-1, :, 0]).square().mean()
        loss["fates"], fated = self.fates(b, (mind.scale.value(worth) * weigh).sum(-1), came)
        loss["ghosts"], ranks = self.ghosts(b, o, apart, value, fade, weigh)
        loss["tries"], tries = self.tries(b, o, wish, weigh, per)
        (loss["way"], loss["there"]), fared, agrees = self.asked(b, o, goal, value)
        loss["skill"] = -.2 * ((choice[:-1] * per[:-1] * pull * ok).sum() / (chose[:-1] * ok).sum().clamp_min(1) + (called[:-1] * pull * ok).sum() / (asked[:-1] * ok).sum().clamp_min(1))
        loss["open"] = -.004 * (wide * acts).sum() / acts.sum().clamp_min(1)
        # where the hand followed a ghost that had run ahead to a better place, instinct learns to go there by itself
        loss["ahead"] = -.1 * ((choice * per * b["keen"].clamp(0, 2) * acts).sum() / (chose * acts).sum().clamp_min(1) + (called * b["apt"].clamp(0, 2) * acts).sum() / (asked * acts).sum().clamp_min(1))
        # where somebody else led the hand, it learns to go there by itself
        buttons, joints = (torch.zeros(T * bodies, device=dev).index_add(0, free["at"][i], v) for i, v in ((free["button"], free["pick"][free["button"]].float()), (free["joint"], torch.ones(len(free["joint"]), device=dev))))
        led = b["led"] & ((buttons > 0) | (joints > 0)).view(T, bodies)
        loss["led"] = -.1 * (told * per * led).sum() / led.sum().clamp_min(1)
        # the first inner step learns to arrive where long thought arrived, and every step to know how far thought would still go
        loss["thought"], more = self.instinct(first, h, wish, value, stood, weigh)
        # stretches of moves that did more than was hoped for are what thought should have in mind; and what a settled course begins with
        end = self.next_tick(b["tick"][:, 1])
        starts = b["tick"][:, 1] & (end >= 0) & (acts | b["led"])                              # where it is known what was done
        did = o["did"][:, 1].detach()[end.clamp_min(0), torch.arange(bodies, device=dev)]
        good = whole.clamp(0, 3) * starts
        course = torch.cat([b["called"][:-1] == OFFER + 2, torch.zeros_like(acts[:1])]).float()
        loss["mind"] = .1 * (((want - did).square().mean(-1) * good).sum() / good.sum().clamp_min(1) + ((mind.asks(first)[0] - lived).square().mean(-1) * course).sum() / course.sum().clamp_min(1))
        loss["invent"], made_up = self.invent(b, o, want, lasts, weigh)
        # what can still be learned: how much less wrong the mind is by now about what it once lived
        old, lived = b["err"][1:, :, 0], wrong[1:, 0] / mind.spread[0]
        aged = (b["sure"][1:] & b["old"]).float()
        gone = (old - lived).clamp(0, 2)
        loss["learnable"] = .1 * (F.smooth_l1_loss(drop[:-1], gone, reduction="none") * aged).sum() / aged.sum().clamp_min(1)
        # the moves that were not made
        loss["what_if"], loss["practice"], also = self.what_if(b, o, lp, weigh, per)
        # and what was learned at quite another time of the visit
        loss["later"], apart = self.later(b, o, goal, whose)
        also.update({**apart, **made_up, **tries})
        with torch.no_grad():
            can, joints = (torch.zeros(T * bodies, device=dev).index_add(0, free["at"], torch.ones(len(free["at"]), device=dev)).view(T, bodies).clamp_min(1), joints.view(T, bodies))
            lift = torch.where(joints > 0, told / can + math.log(len(mind.values)), told + can.log())
            sign = {**({"fated": fated, "ranks": ranks} if b["forks"] else {}), "agrees": agrees, "fared": fared, "follows": [float((lift * led * k).sum() / (led * k).sum().clamp_min(1)) for k in (joints == 0, joints > 0)], "open_": float((wide * acts).sum() / acts.sum().clamp_min(1)), "value": value.mean((0, 1)).tolist(), "size": mind.size.tolist(), "gone": float((gone * aged).sum() / aged.sum().clamp_min(1)),
                    "reads": self.reads(o, first, goal, whose), "deep": float(b["deep"].float().mean()), "calls": float((b["called"] > 0).float().mean()), "hit": float(b["hit"][:, b["own"]].float().mean()) if b["own"].any() else 0., **more, **also}
        return loss, sign, choice.detach()

    def spared(self, b: dict, o: dict, level: int, given, late, *beside) -> tuple:
        """How wrong foresight is in the stretches `late`, at any distance, with connections that were learned elsewhere, with those one is born with, and with others that are held beside: which of them could be asked,
        and how wrong it was with each, (2 + .., those)."""
        mind, dev, dice, n, (lo, hi) = self.mind, self.device, self.dice, len(late), FAR[level]
        t0 = dice.integers(0, T - 1, n)
        t1 = torch.from_numpy(np.minimum(t0 + np.maximum(1, np.exp(dice.uniform(math.log(lo), math.log(hi + 1), n))).astype(int), T - 1)).to(dev)
        t0 = torch.from_numpy(t0).to(dev)
        ok = torch.nonzero((o["life"][t0, late] == o["life"][t1, late]) & b["sure"][t0, late] & b["sure"][t1, late]).squeeze(-1)
        if not len(ok):
            return ok, None
        t0, t1, who = t0[ok], t1[ok], late[ok]
        now = {k: o[k].detach()[t0, :, who] if k in PER_LEVEL else o[k].detach()[t0, who] for k in ("re", "im", "want", "read")}
        above, (mu, dt) = mind.above(*(now[k].transpose(0, 1) for k in ("re", "im", "want")))[level], o["moves"](t0, t1, who)
        ahead = [mind.foresee(level, now["re"][:, level], now["im"][:, level], mu, above, now["read"], links, dt)[0] for links in (given[ok], mind.born.detach().expand(len(ok), -1, -1), *(x[t0, who] for x in beside))]
        y = o["y"][level, 1:].detach()[t1, who].view_as(ahead[0])
        return ok, torch.stack([(y - x).square().mean((-1, -2)) for x in ahead])

    def later(self, b: dict, o: dict, goal, whose) -> tuple:
        """What a body has learned by the end of one stretch is to be of use at a later time of the visit, with nothing of what was learned in between, and to another visitor of the same world, whose wires run
        otherwise: so the law comes to know what is worth keeping, and the library is filled with what others can use."""
        mind, dev, dice = self.mind, self.device, self.dice
        if not b["two"]:
            return torch.zeros((), device=dev), {}
        early, late, same = (torch.tensor(x, device=dev).repeat(LATER) for x in zip(*b["two"]))
        n, rest, given = len(late), {k: o[k].detach() for k in ("re", "im", "want", "read", "way", "hint", "hope")}, o["links"][-1][early]
        given = torch.where(same.view(-1, 1, 1), given, mind.lent(given))
        loss, saved = torch.zeros((), device=dev), torch.zeros(2, 2, device=dev)               # what it leaves unforeseen, and what is unforeseen as one is born: in another visit, and in the same
        for level in range(LEVELS):
            ok, off = self.spared(b, o, level, given, late)
            if len(ok):
                loss = loss + off[0].mean()
                saved.index_add_(1, same[ok].long(), off.detach())
        # what may be hoped for, and what the hand is told
        t = torch.from_numpy(dice.integers(0, T - 1, n)).to(dev)
        sheet, own = mind.sheets(given)[:, -1], mind.sheets(o["links"].detach()[t, late])[:, -1]
        told, was = (mind.lean_on(rest["way"][t, late], x) for x in (sheet, own))
        hope = rest["hope"][t, late] + ((told - was) @ mind.tell_hope).squeeze(-1)             # all but what these connections make of it stays as it was
        now = {k: o[k].detach()[t, :, late].transpose(0, 1) if k in PER_LEVEL else o[k].detach()[t, late] for k in ("re", "im", "q", "want", "since", "clock", "read")}
        worth = mind.values_of(mind.core(mind.context({**now, "hint": told}, o["news"][t, late], o["aim"][t, late])))
        steer = .3 * (mind.scale.loss(worth, goal[t, late]) * whose[late]).mean(0).sum() + .1 * (hope - goal[t, late, 0]).square().mean()
        return .5 * (loss + steer), {"twice": float(len(b["two"])), **{k: float(1 - saved[0, j] / saved[1, j]) for j, k in enumerate(("passed_on", "lasting")) if saved[1, j] > 0}}

    def reads(self, o: dict, first, goal, whose) -> list:
        """How much better the mind knows what to hope for because it reads what lies where it stands: which share of the error its notes save, and, where the world has given anything, which what was given."""
        mind, out = self.mind, []
        wrong = lambda h: ((mind.scale.value(mind.values_of(h))[:-1] - goal[:-1]) / mind.size).square() * whose                                                                                # noqa: E731
        on = wrong(first)
        for part in (slice(None, NOTE), slice(NOTE, None)):
            read = o["read"].clone()
            there = (read[:-1, :, part].abs().amax((0, 2)) > .01).float().view(1, -1, 1)
            read[..., part] = 0
            out.append(float(1 - (on * there).sum() / (wrong(mind.core(mind.context({**o, "read": read}, o["news"], o["aim"]))) * there).sum().clamp_min(1e-6)) if there.any() else 0.)
        return out

    @staticmethod
    def next_tick(tick):
        """For every moment the one at which the step it lies in ends; -1 where that is beyond the stretch."""
        out, run = torch.empty_like(tick, dtype=torch.long), torch.full_like(tick[0], -1, dtype=torch.long)
        for t in range(T - 1, -1, -1):
            out[t] = run
            run = torch.where(tick[t], t, run)
        return out

    def instinct(self, first, h, wish, value, stood: list, weigh) -> tuple:
        if not stood:
            return torch.zeros((), device=h.device), {"moved_on": 0., "leapt": 0., "thought_of": 0.}
        mind, n = self.mind, len(h.flatten(0, 1))
        with torch.no_grad():
            end, wish, value, weigh = h.flatten(0, 1), wish.flatten(0, 1), value.flatten(0, 1), weigh.expand(T, -1, -1).flatten(0, 1)
            scale = end.var(0).mean() + .01
        went, guess, far = stood[0][0], [], []
        near = (first.flatten(0, 1)[went] - end[went]).square().mean(1)
        for rows, x in stood:
            guess.append(mind.further(x.detach()))
            with torch.no_grad():
                far.append((mind.finger_core(x) - wish[rows]).square().mean(1) + ((mind.scale.value(mind.values_of(x)) - value[rows]) * weigh[rows]).square().sum(1))
        far = torch.cat(far).clamp_max(4)
        return .2 * near.mean() / scale + .1 * F.smooth_l1_loss(torch.cat(guess), far), {"moved_on": float(far.mean()), "leapt": float(near.detach().mean() / scale), "thought_of": len(went) / n}

    def invent(self, b: dict, o: dict, want, lasts, weigh) -> tuple:
        """What thought has in mind is a stretch of moves that nobody may ever have made. A ghost carries it through in the world model as it is, and what is in mind turns to where such a ghost fares better, as far
        as it stays near to what hands have really done. So the mind comes upon skills that nothing has shown it. Gives back by how many spreads its ghost fares better than those of the skills within reach, and
        how far it is from the nearest stretch of moves that was really made."""
        still, dev, bodies = self.still, self.device, b["bodies"]
        spots = np.flatnonzero((b["acts"] & b["sure"]).flatten().cpu().numpy())
        if len(spots) < 8:
            return torch.zeros((), device=dev), {"invents": 0., "strange": 0.}
        spot = torch.from_numpy(np.sort(self.dice.choice(spots, min(IFS * self.many // 2, len(spots)), replace=False))).to(dev)
        who, look = spot % bodies, self.look(o, spot % bodies, spot // bodies + 1)
        s = {k: (o[k].transpose(1, 2).flatten(0, 1)[spot].transpose(0, 1) if k in PER_LEVEL else o[k].flatten(0, 1)[spot]).detach() for k in ("re", "im", "q", "want", "since", "clock", "read", "heed", "hint", "links")}
        ground = o["news"].flatten(0, 1)[spot], o["aim"].flatten(0, 1)[spot], weigh[who], lambda re, im: look(re, im).detach()
        mine, long, offer = want.flatten(0, 1)[spot], lasts.flatten()[spot], b["offer"][who].transpose(0, 1)
        re, im, way = go(still, s, mine.unsqueeze(0), long.unsqueeze(0))
        good = how_good(still, s, re, im, way, *ground)[0][0]
        with torch.no_grad():
            re, im, way = go(still, s, offer, b["offer_lasts"][who].T.clamp_min(1))
            other, some = how_good(still, s, re, im, way, *ground)[0], (offer.abs().amax(-1) > 0).float()
            many = some.sum(0).clamp_min(1)
            mean = (other * some).sum(0) / many
            wide = (((other - mean).square() * some).sum(0) / many).sqrt()
            real = o["did"][:, 1].detach()[b["acts"] | b["led"]]
            real = real[torch.from_numpy(self.dice.integers(len(real), size=IFS * self.many)).to(dev)]
        better, strange = (good - mean) / (wide + .05), (mine.unsqueeze(1) - real).square().mean(-1).amin(1)
        return .1 * (strange - better.clamp_max(3)).mean(), {"invents": float(better.detach().clamp(-9, 9).mean()), "strange": float(strange.detach().mean())}

    def hindsight(self, b: dict, o: dict, per):
        """The same moves once more, as if what came of them had been wanted: either the stretch of moves that they turned out to be, or the change that was there later. Whoever led the hand:
        what was watched teaches as much as what was done."""
        mind, dev, bodies, free = self.mind, self.device, b["bodies"], b["free"]
        all_, t = torch.arange(bodies, device=dev), torch.arange(T, device=dev).unsqueeze(1)
        skill = torch.from_numpy(self.dice.random(bodies) < .5).to(dev)
        end = self.next_tick(b["tick"][:, 1])
        want = o["want"].clone()
        want[:, 1] = torch.where(skill.view(1, -1, 1), o["did"][:, 1].detach()[end.clamp_min(0), all_], want[:, 1])
        cut = torch.from_numpy(self.dice.integers(2, T, bodies)).to(dev)
        then = torch.where(t < cut, cut, T - 1).expand(T, bodies)
        y = o["y"][1, 1:].detach()
        aim = torch.cat([y[then, all_] - y, torch.ones(T, bodies, 1, device=dev)], -1)
        aim = torch.where(skill.view(1, -1, 1), o["aim"], aim)
        ok = (torch.where(skill, end >= 0, (then > t) & (o["life"][then, all_] == o["life"])) & (b["acts"] | b["led"])).float()
        h = mind.core(mind.context({**o, "want": want}, o["news"], aim))
        told, _ = self.told(mind.lean(mind.finger_core(h.flatten(0, 1)), o["code"], o["sign"], {**free, "paid": None}), free, T * bodies, free["drawn"])    # only choices: to imitate what chance let go on would make a habit of it
        return -.1 * (told.view(T, bodies) * per * ok).sum() / (ok * self.chosen(free, T * bodies)[0]).sum().clamp_min(1)

    def dream(self, b: dict, o: dict) -> tuple:
        """Practice in worlds that do not exist. Some slots, some plastic connections and some fingers come from one body, the others from a body in an unrelated world; ghosts, each of which holds on to something
        else there, run ahead, and only skill learns from where they come to."""
        mind, still, dev, bodies, dice, free = self.mind, self.still, self.device, b["bodies"], self.dice, b["free"]
        n, world = DREAMS * self.many, b["world"]
        a, z = dice.integers(bodies, size=n), dice.integers(bodies, size=n)
        ok = (world[a] != world[z]) & (dice.random(n) < .75)                                   # the others dream of the world they are in
        z = np.where(ok, z, a)
        ta, tz = dice.integers(T, size=n), dice.integers(T, size=n)
        tz = np.where(ok, tz, ta)
        at_a, at_z = (torch.from_numpy(t * bodies + k).to(dev) for t, k in ((ta, a), (tz, z)))
        with torch.no_grad():
            half = torch.from_numpy(np.argsort(dice.random((n, SLOTS)), 1) < SLOTS // 2).to(dev) | torch.from_numpy(~ok).to(dev).unsqueeze(1)
            s = {}
            for k in ("re", "im", "q", "want", "since", "clock"):
                v = o[k].transpose(1, 2).flatten(0, 1)
                x, y = v[at_a].transpose(0, 1), v[at_z].transpose(0, 1)
                s[k] = torch.where(half.view(1, n, SLOTS, *[1] * (x.ndim - 3)), x, y) if k in ("re", "im", "q") else x
            for k in ("read", "heed"):
                s[k] = o[k].flatten(0, 1)[at_a]
            thin = torch.from_numpy(np.argsort(dice.random((n, KEYS)), 1) < KEYS // 2).to(dev)  # which threads of the plastic sheets
            links = o["links"].flatten(0, 1)
            s["links"] = torch.where(mind.crossed(half, thin), links[at_a], links[at_z])
            s["hint"] = still.lean_on(still.here(s["re"], s["im"]), still.sheets(s["links"])[:, -1])
            news, aim = o["news"].flatten(0, 1)[at_a], o["aim"].flatten(0, 1)[at_a]
            weigh = (torch.tensor(WEIGHTS, device=dev)[b["own"].long()] / mind.size)[torch.from_numpy(a).to(dev)]
            # the hand: fingers of both, at most half of the places under it for each
            joint = torch.zeros(len(free["at"]), dtype=torch.bool, device=dev)
            joint[free["joint"]] = True
            order, hands = torch.argsort(free["at"], stable=True), []
            start, stop = (torch.searchsorted(free["at"][order], torch.stack([at_a, at_z]), right=r) for r in (False, True))
            for side in (0, 1):
                many = (stop[side] - start[side]).clamp_max(FINGERS // 2) * (1 if side == 0 else (at_a != at_z))
                who = torch.arange(n, device=dev).repeat_interleave(many)
                nth = torch.arange(len(who), device=dev) - (many.cumsum(0) - many)[who]
                hands.append((who, order[start[side][who] + nth], nth + side * FINGERS // 2))
            who, rows, slot = (torch.cat(x) for x in zip(*hands))
            hand = {"at": who, "slot": slot, "joint": torch.nonzero(joint[rows]).squeeze(-1), "button": torch.nonzero(~joint[rows]).squeeze(-1)}
            code, mark = o["code"][rows].detach(), o["sign"][rows]
            many = torch.zeros(n, device=dev).index_add(0, who[hand["joint"]], torch.ones(len(hand["joint"]), device=dev)).clamp_min(1).rsqrt()
        lp = mind.lean(mind.finger_core(mind.core(mind.context(s, news, aim))), code, mark, hand)
        hands, told = self.hold(lp, hand, (mind.feel(code, mark).detach(), o["moves"].work(free["at"][rows] // bodies, free["row"][rows])), many[who[hand["joint"]]])
        with torch.no_grad():
            re, im, way = go(still, s, *held(still, hands, b["dt"].flatten()[at_a].clamp(1, 16), b["lasts"][torch.from_numpy(a).to(dev)]))
            good, _ = how_good(still, s, re, im, way, news, aim, weigh, self.look(o, torch.from_numpy(a).to(dev), torch.from_numpy(ta + 1).to(dev)))
            pull = (2 * (good - good.mean(0)) / (good.std(0) + .05)).softmax(0) - 1 / GHOSTS
        return -.1 * (told(lp) * many * pull).sum(0).mean(), float(good.std(0).mean())

    def under(self, spot, b: dict, o: dict, lp: tuple, per) -> tuple:
        """What lies under the hands of bodies at these flat places: their fingers; which rows those are in the flat list; what they are inclined to do; what the moves of each finger are like; and how much one joint counts."""
        dev, bodies, free, n = self.device, b["bodies"], b["free"], len(spot)
        with torch.no_grad():
            place = torch.full((T * bodies,), -1, dtype=torch.long, device=dev)
            place[spot] = torch.arange(n, device=dev)
            rows = torch.nonzero(place[free["at"]] >= 0).squeeze(-1)
            is_joint = torch.zeros(len(free["at"]), dtype=torch.bool, device=dev)
            is_joint[free["joint"]] = True
            joint, order = is_joint[rows], torch.full((len(free["at"]),), -1, dtype=torch.long, device=dev)
            order[free["joint"]] = torch.arange(len(free["joint"]), device=dev)
            hand, own = {"at": place[free["at"][rows]], "slot": free["slot"][rows], "joint": torch.nonzero(joint).squeeze(-1), "button": torch.nonzero(~joint).squeeze(-1)}, per.flatten()[spot]
        # moves as the body would choose them now, and none that it would no longer make: what is held against those would have no end
        lp = lp[0][spot], lp[1][order[rows[joint]]]
        return hand, rows, lp, (self.mind.feel(o["code"][rows], o["sign"][rows]), o["moves"].work(free["at"][rows] // bodies, free["row"][rows])), own

    def hold(self, lp: tuple, hand: dict, feel, scale, ways=None) -> tuple:
        """Several hands of every body, each of which holds on to something that it might do now. lp: what the bodies are inclined to do; hand: what lies under theirs; feel: what the moves of each finger are like, and what
        it has been found to bring about; scale: how much one joint of many counts; ways: what every hand does with every finger, where that is no matter of chance, (fingers, GHOSTS), see memory.py. Gives back what the hands do in every moment, (GHOSTS, n, HEARD + LAGS * SHOWS), and a function that tells how likely each of them is,
        (GHOSTS, n)."""
        dev, at, joint, button, n = self.device, hand["at"], hand["joint"], hand["button"], len(lp[0])
        with torch.no_grad():
            if ways is None:
                pressed, turned = ((x - torch.log(-torch.log(torch.rand(GHOSTS, *x.shape, device=dev).clamp(1e-9, 1 - 1e-7)))).argmax(-1) for x in lp)
                ghost, hit = torch.nonzero(hand["slot"][button] == pressed[:, at[button]], as_tuple=True)
                part = torch.ones(len(hit), device=dev)
            else:
                (ghost, hit), turned = torch.nonzero(ways[button].T, as_tuple=True), ways[joint].T
                part = pressed_in(ways[button][hit, ghost]).float().mean(-1)                   # for how much of the time it is pressed
            hit = button[hit]
            one = torch.zeros(GHOSTS, len(at), device=dev)
            one[ghost, hit] = part
            two, v = one.clone(), self.mind.values[turned]
            one[:, joint], two[:, joint] = v * scale, v * v * scale
        does = hands_do(one, two, at, n, *feel)

        def told(lp):
            out = torch.zeros(GHOSTS, n, device=dev).index_put((ghost, at[hit]), lp[0][at[hit], hand["slot"][hit]] * part, accumulate=True)
            return out.index_add(1, at[joint], lp[1].expand(GHOSTS, -1, -1).gather(-1, turned.unsqueeze(-1)).squeeze(-1))
        return does, told

    def lived(self, b: dict, o: dict, lp: tuple, weigh, per) -> dict:
        """Several hands were held for some moments each, from one and the same place, by copies of the world that nobody watched. Gives back where that was (spot); how much every one of them has brought, in all (came) and
        until its life ended (until); how much instinct leans to each (likely); and what the mind tells beforehand that it would gain and cost (guess), (GHOSTS, places) each; and what else it takes to ask more."""
        mind, dev, bodies = self.mind, self.device, b["bodies"]
        spot, came, until, ticks, hums = b["lived"]
        if len(spot) > IFS * self.many:
            i = torch.linspace(0, len(spot) - 1, IFS * self.many, device=dev).long()
            spot, came, until, ticks, hums = spot[i], came[i], until[i], ticks[i], hums[i]
        hand, rows, lp, feel, own = self.under(spot, b, o, lp, per)
        ways, button = b["free"]["ways"][rows], torch.ones(len(rows), dtype=torch.bool, device=dev).index_fill(0, hand["joint"], False)
        hands, told = self.hold(lp, hand, feel, own[hand["at"][hand["joint"]]], ways)
        does, far = held.__wrapped__(mind, hands, ticks, b["lasts"][spot % bodies], LOOK)      # what they have brought was lived, and may teach what their fingers are like
        turns = torch.zeros(len(spot), device=dev).index_add(0, hand["at"], (button & ((ways > 0) & (ways != (1 << LOOK) - 1)).any(1)).float()) > 0
        if turns.any():                                                                        # hands that have changed on the way, moment by moment
            i, k = torch.nonzero(turns).squeeze(-1), torch.nonzero(turns[hand["at"]] & button).squeeze(-1)
            of = torch.full((len(spot),), -1, dtype=torch.long, device=dev).index_put((i,), torch.arange(len(i), device=dev))[hand["at"][k]]
            does = does.index_copy(1, i, carried(mind, pressed_in(ways[k]).transpose(0, 1), of, len(i), feel[0][k], feel[1][k], ticks[i], b["lasts"][spot % bodies][i])[0])
        here = {key: o[key].transpose(1, 2).flatten(0, 1)[spot].transpose(0, 1) if key in PER_LEVEL else o[key].flatten(0, 1)[spot] for key in ("re", "im", "q", "want", "since", "clock", "read", "heed", "links", "hint")}
        re, _, (fares, _) = go(mind, here, does, far)
        gain, cost, _ = fares.split((mind.scale.n, mind.scale.n, 1), -1)
        guess = (torch.stack([mind.scale.value(gain), mind.scale.value(cost)], -1) * weigh[spot % bodies, :2]).sum(-1)
        paid = b["free"]["paid"][rows] if "paid" in b["free"] else None
        turned = torch.where(button.unsqueeze(1), pressed_in(ways).float().mean(-1), mind.values[ways.clamp_max(len(mind.values) - 1)]).T
        guess, plain = guess if paid is None else mind.reckons(guess, paid, turned, hand["at"], hums.T), guess
        return {"spot": spot, "came": came.T, "until": until.T, "likely": told(lp) * own, "guess": guess, "plain": plain, "paid": paid, "turned": turned, "hums": hums.T,
                "does": does, "far": far, "here": here, "ahead": re, "hand": hand, "rows": rows, "told": told, "own": own}

    def sheets(self, looks: list):
        """By what law connections should change within a visit that hold what its hands bring (habits.py: Sheet). Visits are gone through from their beginning just as the living do it, and at every time that hands were tried
        out it is asked, before it is heard what came, how well it was told which of them would bring more. What is learned from it holds for all worlds: how to learn from trying. A hand counts the same whichever way a
        joint is turned, so in every lesson some of them are taken the other way round."""
        lost, many, law = 0., 0, self.mind.sheet_law.exp()
        noise, tau, slow, every, loud = law[0], law[1], law[2], law[3], law[4:]
        for kind in (True, False):
            some = [x for x in looks if (x["joints"] > 0) == kind and x["fingers"] <= FINGERS]
            if not some:
                continue
            ages = [np.unique(x["age"], return_inverse=True) for x in some]
            long, wide = max(len(a) for a, _ in ages), max(x["joints"] or x["fingers"] + 1 for x in some)    # a hand of buttons: how much of each, and at the end how often it goes over to another
            hands, came, there = np.zeros((len(some), long, STOOD, GHOSTS, wide), np.float32), np.zeros((len(some), long, STOOD, GHOSTS), np.float32), np.zeros((len(some), long, STOOD), np.float32)
            age = np.zeros((len(some), long), np.float32)
            for i, (x, (a, of)) in enumerate(zip(some, ages)):
                age[i] = np.pad(a, (0, long - len(a)), mode="edge")
                which = np.arange(len(of)) - np.searchsorted(of, of)                           # copies of a body that have tried out hands at the same time
                on = which < STOOD
                t, c, h, y = of[on], which[on], x["hands"][on], x["worth"][on].astype(np.float32)
                if kind:
                    hands[i, t, c, :, :x["joints"]] = (h.astype(np.float32) - 4) / 4 * self.dice.choice([-1., 1.], x["joints"])
                else:
                    said = pressed(h.astype(int), x["fingers"]) if h.ndim == 3 else np.eye(x["fingers"] + 1)[h.astype(int)]
                    hands[i, t, c, :, :x["fingers"]], hands[i, t, c, :, -1] = said[..., :-1], said[..., -1]
                y = y - y.mean(1, keepdims=True)
                size = y.std(1, keepdims=True)
                came[i, t, c], there[i, t, c] = np.where(size > 1e-6, y / np.maximum(size, 1e-6), 0), size[:, 0] > 1e-6
            x, y, ok, age = (torch.from_numpy(v).to(self.device) for v in (hands, came, there, age))
            if kind:
                joints = torch.tensor([float(v["joints"]) for v in some], device=self.device).view(-1, 1, 1, 1, 1)
                hard = x.abs().sum(-1, keepdim=True) / joints
                words = torch.cat([x @ torch.from_numpy(NAMES[:wide] * WORD ** .5).to(self.device) / joints.sqrt(), hard], -1)
                keys = torch.cat([x * loud[0] / joints.sqrt(), x.square() * loud[1] / joints.sqrt(), hard * loud[2],
                                  torch.cos(words @ self.mind.sheet_waves.T + self.mind.sheet_phase) * loud[3] * (2 / WAVES) ** .5], -1)
            else:
                keys = torch.cat([x[..., :-1], x[..., -1:] * self.mind.sheet_tempo.exp()], -1) * loud[4]
            keys = (keys - keys.mean(3, keepdim=True)) * ok[..., None, None]
            w, passed, told = keys.new_zeros(len(some), keys.shape[-1]), keys.new_zeros(len(some), keys.shape[-1]), []
            for t in range(long):
                keep = torch.exp(-(age[:, t] - age[:, max(t - 1, 0)]) / tau).unsqueeze(1)
                w, passed, f = w * keep, passed * keep, keys[:, t].flatten(1, 2)
                said = (f @ w.unsqueeze(-1)).squeeze(-1)
                told.append(said.view(len(some), STOOD, GHOSTS))
                passed = passed + f.square().sum(1)
                w = w + ((y[:, t].flatten(1) - said).unsqueeze(1) @ f).squeeze(1) / (noise + slow * passed + every * passed.sum(1, keepdim=True))
            before = (ok.sum(2) > 0).float().cumsum(1) - (ok.sum(2) > 0).float()
            counts = ok * (before > 0).unsqueeze(-1)
            r = F.cosine_similarity(torch.stack(told, 1), y, -1, eps=1e-3)
            has = counts.sum((1, 2)) > 0
            lost, many = lost - ((r * counts).sum((1, 2)) / counts.sum((1, 2)).clamp_min(1)).sum(), many + int(has.sum())
        return .1 * lost / many if many else None

    def kinds(self, looks: list):
        """What is worth trying out (kinds.py). Of every look it is known what each of its hands has brought. So they are taken one after the other, going on as before first and the others by chance, and every time it is asked which of
        the rest adds most to the best of those taken: it counts as much as it adds, in spreads of what hands bring at that look."""
        lost, many = 0., 0
        for x in looks:
            if x["hands"].ndim < 3:                                                            # all of them held on to one button
                continue
            hands, came, kinds = (torch.from_numpy(x[k]).to(self.device) for k in ("hands", "worth", "kinds"))
            order = torch.where(kinds == GOES, -1., torch.rand(kinds.shape, device=self.device)).argsort(1)
            hands, came, kinds = hands.gather(1, order.unsqueeze(-1).expand_as(hands)).float(), came.float().gather(1, order), kinds.long().gather(1, order)
            far = hands.unsqueeze(1) - hands.unsqueeze(2)
            far = (far.abs() / 4 if x["joints"] else (far != 0).float()).mean(-1).cummin(1).values[:, :-1]    # (looks, how many are taken but one, hands)
            wide = came.std(1, unbiased=False)
            adds = ((came.unsqueeze(1) - came.cummax(1).values[:, :-1].unsqueeze(-1)).clamp_min(0) / (wide + .1 * wide.square().mean().sqrt() + 1e-9).view(-1, 1, 1)).clamp_max(3)
            left = torch.ones(adds.shape[1:], dtype=torch.bool, device=self.device).triu(1)
            told = self.mind.worth_trying(kinds.unsqueeze(1).expand_as(far), far, not x["joints"]).masked_fill(~left, -1e9).log_softmax(-1)
            lost, many = lost - (adds * told.masked_fill(~left, 0.)).sum() / adds.shape[1], many + len(came)
        return .1 * lost / many if many else None

    def tries(self, b: dict, o: dict, wish, weigh, per) -> tuple:
        """Whenever hands are tried out it comes to light what each of them brings, and what was known of their fingers by then was learned in this very visit, from the hands tried out before. So what is learned here is the
        same in every world: what to make of what was tried. Nothing but that is learned here: which hand has paid in a world is no lesson for another one."""
        if "lived" not in b or "paid" not in b["free"]:
            return torch.zeros((), device=self.device), {}
        mind, n = self.mind, None
        with torch.no_grad():
            flat = wish.detach().flatten(0, 1)
            was = self.lived(b, o, mind.lean(flat, o["code"], o["sign"], b["free"]), weigh, per)
            n, hand, rows = len(was["spot"]), was["hand"], was["rows"]
            bare = mind.fingers(flat[was["spot"]], o["code"][rows], o["sign"][rows], hand["at"]) / 4
            came, until = (x - x.mean(0) for x in (was["came"], was["until"]))
            wide, known = came.square().mean(0).sqrt(), was["paid"].new_zeros(n, 2).index_put((hand["at"],), was["paid"][:, 8:])
            much, usual = wide / (wide + .05) * (known[:, 0] > 0), .05 + known[:, 1]           # how far apart hands come is measured by what was seen of that before, for nobody knows it beforehand
            seen = known[:, 1] / usual * (known[:, 0] > 0)
        ab = (bare + mind.pays(was["paid"])) * 4
        joint, button = hand["joint"], hand["button"]
        pressed = torch.full((n, FINGERS), -1e9, device=ab.device).index_put((hand["at"][button], hand["slot"][button]), ab[button].sum(1)).log_softmax(-1)
        turned = (ab[joint, :1] * mind.values + ab[joint, 1:] * mind.values.square()).log_softmax(-1)
        likely = was["told"]((pressed, turned)) * was["own"]
        lean = -(likely.softmax(0) * came / (wide + 1e-6) * much).sum() / much.sum().clamp_min(1)
        guess = mind.reckons(was["plain"], was["paid"], was["turned"], hand["at"], was["hums"])
        r = F.cosine_similarity((guess - guess.mean(0)) / usual, until / usual, 0, eps=.1)
        miss = F.smooth_l1_loss((guess - guess.mean(0)) / usual, until / usual, reduction="none").mean(0)
        return .2 * (lean + (miss * seen).sum() / seen.sum().clamp_min(1) - .3 * (r * much).sum() / much.sum().clamp_min(1)), {"tried_leans": float(-lean), "tried_tells": float((r.detach() * much).sum() / much.sum().clamp_min(1))}

    def led_to(self, b: dict, o: dict, was: dict) -> dict | None:
        """Nobody has lived where the hands have led that were tried out. But it came to that, and what sets the ends apart was done by the hand that was held. Gives back at which of the places that is known, and whose life
        has gone on to the end, (places, GHOSTS); what set the ends apart (came), what foresight makes of it from the place they had in common (ahead), and what is told in a straight line of the slots kept for the hand
        (told), (L, places, GHOSTS, numbers); and how surely a body that wished for what one hand has brought about and the others have not, as goals are drawn, would take that hand, and a hand tell whose wish it is (wished),
        how much likelier it takes that hand than one with any of these wishes would (heeds), and how much of a wish that is (much), (places, GHOSTS)."""
        mind, dev, e, here = self.mind, self.device, b["ends"], was["here"]
        order = torch.argsort(e["at"])
        i = order[torch.searchsorted(e["at"][order], was["spot"]).clamp_max(len(order) - 1)]
        known = torch.nonzero((e["at"][i] == was["spot"]) & (e["whole"][i].sum(1) > 1)).squeeze(-1)
        n = len(known)
        if not n:
            return None
        ok = e["whole"][i[known]].float()                                                      # (places, GHOSTS)
        alone = lambda x: (x - (x * ok.unsqueeze(-1)).sum(-2, keepdim=True) / ok.sum(1).view(-1, 1, 1)) * ok.unsqueeze(-1)    # what all of them have in common is nobody's work
        every = lambda x: x.unsqueeze(0).expand(GHOSTS, *x.shape)                              # noqa: E731
        body = {k: v[:, known] if k in PER_LEVEL else v[known] for k, v in here.items()}
        does, far, above = was["does"][:, known], was["far"][:, known], mind.above(body["re"], body["im"], body["want"])
        top = mind.foresee(2, every(body["re"][2]), every(body["im"][2]), does, every(above[2]), every(body["read"]), body["links"], far)[0]
        ahead = alone(torch.cat([was["ahead"].transpose(0, 1)[:, :, known], top.unsqueeze(0)]).flatten(-2).transpose(1, 2))
        told, came = alone(torch.einsum("gnw,lwm->lngm", does[..., -WAY:], mind.lead[:, :, :MINE])), alone(e["y"][:, i[known]])
        # goals just beyond what each of them has brought about, as ghosts draw them; and what a body would do that had such a goal
        change = came[1].detach()
        large = change.square().sum(-1)
        aim = torch.cat([change / (BEYOND * large + 1e-4).unsqueeze(-1), torch.ones_like(large).unsqueeze(-1)], -1).transpose(0, 1)    # (GHOSTS, places, N + 1)
        h = mind.core(mind.context({k: every(v) for k, v in body.items()}, every(o["news"].flatten(0, 1)[was["spot"][known]]), aim))
        place = torch.full((len(was["spot"]),), -1, dtype=torch.long, device=dev)
        place[known] = torch.arange(n, device=dev)
        hand = was["hand"]
        mine = torch.nonzero(place[hand["at"]] >= 0).squeeze(-1)
        joint, rows, at, slot = torch.zeros(len(hand["at"]), dtype=torch.bool, device=dev).index_fill(0, hand["joint"], True)[mine], was["rows"][mine], place[hand["at"][mine]], hand["slot"][mine]
        whose = (torch.arange(GHOSTS, device=dev).unsqueeze(1) * n + at).flatten()             # every finger once for each of the goals
        free = {"at": whose, "slot": slot.repeat(GHOSTS), "button": torch.nonzero(~joint.repeat(GHOSTS)).squeeze(-1), "joint": torch.nonzero(joint.repeat(GHOSTS)).squeeze(-1)}
        pressed, turned = mind.lean(mind.finger_core(h).flatten(0, 1), o["code"][rows].repeat(GHOSTS, 1), o["sign"][rows].repeat(GHOSTS, 1), free)
        ways, likely = b["free"]["ways"][rows], torch.zeros(GHOSTS, n, GHOSTS, device=dev)     # (goals, places, hands)
        finger, ghost = torch.nonzero(ways * ~joint.unsqueeze(1), as_tuple=True)
        part = pressed_in(ways[finger, ghost]).float().mean(-1)
        likely = likely.index_put((torch.arange(GHOSTS, device=dev).unsqueeze(1), at[finger], ghost), pressed.view(GHOSTS, n, -1)[:, at[finger], slot[finger]] * part, accumulate=True)
        likely = likely.index_add(1, at[joint], turned.view(GHOSTS, -1, turned.shape[-1]).gather(-1, ways[joint].expand(GHOSTS, -1, -1)))
        likely = (likely * was["own"][known].view(1, -1, 1)).masked_fill(ok == 0, -1e4).masked_fill((ok == 0).T.unsqueeze(-1), -1e4)
        takes, tells = likely.log_softmax(-1), likely.log_softmax(0)                           # whoever only leaned to hands that do much, whatever is wished, would do well in the first and not in the second
        with torch.no_grad():
            heeds = takes.exp().diagonal(dim1=0, dim2=2) - (takes.exp() * ok.T.unsqueeze(-1)).sum(0) / ok.sum(1, keepdim=True)
        return {"known": known, "ok": ok, "came": came, "ahead": ahead, "told": told, "wished": (takes + tells).diagonal(dim1=0, dim2=2) / 2, "heeds": heeds, "much": large / (large + .05 * N * mind.spread[1]) * ok}    # what hardly differs is no goal

    def what_if(self, b: dict, o: dict, lp: tuple, weigh, per):
        """What if the hand had held something else for a while? What really came in those moments, plus the difference between what the mind foresees for a hand that holds this or that and for the moves that were
        really made. And practice: whatever one of these hands would bring about and the others would not is wished for once, so that instinct comes to know which hand it takes to change what."""
        mind, dev, bodies, free = self.mind, self.device, b["bodies"], b["free"]
        amiss = (b["jump"] | ~b["sure"]).int().cumsum(0)
        spots = np.flatnonzero((b["acts"][:-REACH] & b["sure"][:-REACH] & (amiss[REACH:] == amiss[:-REACH])).flatten().cpu().numpy())
        if len(spots) < 8:
            return torch.zeros((), device=dev), torch.zeros((), device=dev), {"if_gap": 0., "if_trust": 0., "if_moved": 0., "knack": 0.}
        spots = np.sort(self.dice.choice(spots, min(IFS * self.many, len(spots)), replace=False))
        spot = torch.from_numpy(spots).to(dev)
        end, n = spot + REACH * bodies, len(spots)
        hand, rows, lp, (feel, work), own = self.under(spot, b, o, lp, per)
        hands, told = self.hold(lp, hand, (feel.detach(), work), own[hand["at"][hand["joint"]]])
        with torch.no_grad():
            def flat(name, i):                                                                 # (T, [levels,] bodies, ..) at flat places
                return o[name].transpose(1, 2).flatten(0, 1)[i].transpose(0, 1) if name in PER_LEVEL else o[name].flatten(0, 1)[i]
            here, there = ({key: flat(key, i) for key in ("re", "im", "q", "want", "since", "clock", "read", "heed", "hint", "links")} for i in (spot, end))
            did, long = o["moves"](spot // bodies, end // bodies, spot % bodies)
            does, far = held(mind, hands, long / REACH, b["lasts"][spot % bodies])
            re, im, way = go(mind, here, torch.cat([did.unsqueeze(0), does]), torch.cat([long.unsqueeze(0), far]))
            good, _ = how_good(mind, there, there["re"][:2] + re[1:] - re[:1], there["im"][:2] + im[1:] - im[:1], tuple(x[1:] for x in way), flat("news", end), flat("aim", spot), weigh[spot % bodies],
                               self.look(o, spot % bodies, end // bodies + 1))
            off = (o["y"][:2, 1:].flatten(1, 2)[:, end] - re[0].flatten(-2)).square().mean(-1) / mind.spread[:2, None]
            trust, wide = (1 - off.mean(0)).clamp(0, 1), good.std(0)
            pull = ((2 * (good - good.mean(0)) / (wide + .05)).softmax(0) - 1 / GHOSTS) * trust
            wish, large = changes(re[1:])
            which, all_ = torch.multinomial(large.T.nan_to_num(0.) + 1e-9, 1).squeeze(1), torch.arange(n, device=dev)    # the larger changes more often
            wish = torch.cat([wish[which, all_], torch.ones(n, 1, device=dev)], 1)
            got = (re[1:, 1].flatten(-2) * wish[:, :N]).sum(-1)
            aimed = (2 * (got - got.mean(0)) / (got.std(0) + .05)).softmax(0) * trust * (large[which, all_] > 1e-3 * mind.spread[1])

        loss = -.2 * (told(lp) * own * pull).sum(0).mean()
        likely = told(mind.lean(mind.finger_core(mind.core(mind.context(here, flat("news", spot), wish))), o["code"][rows], o["sign"][rows], hand)) * own
        practice = -.2 * (likely * aimed).sum(0).mean()
        return loss, practice, {"if_gap": float(wide.mean()), "if_trust": float(trust.mean()), "if_moved": float((re[1:, 1] - re[1:, 1].mean(0)).square().mean() / mind.spread[1]),
                                "knack": float(((likely[which, all_] - likely.mean(0)).detach() * trust).sum() / trust.sum().clamp_min(1e-6))}
