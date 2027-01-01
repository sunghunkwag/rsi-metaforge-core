"""The field has places, and at every place lies what was not foreseen there.

A place is no spot in a world but a kind of state. The state from which a level set out on its present step opens or shuts a row of gates in each of eight tables, and so stands at one place in every table.
There it finds what was not foreseen there the last times, foresees that as well, and leaves behind what was still missing. So a body is surprised by the same thing only once or twice, whatever it is, from its
first minutes in a world on.

Every body stands in two fields at once: in one of its own with few places, where it soon comes by again, and in one with many that belongs to all. What one body leaves there, all others find in the next
moment, wherever they live, and it outlasts the visit. How far either is believed is solved for from what was lately not foreseen: evidence decides, never looks.

Shapes: n bodies, L levels, H tables, N numbers in a latent; two fields, one's own first.
"""
from __future__ import annotations

import numpy as np
import torch

from .mind import LEVELS, N

TABLES, OWN, ALL = 8, 6, 12             # tables of a field; gates to a place of one's own field, and to one of the field of all
MINE, OURS = LEVELS * TABLES << OWN, LEVELS * TABLES << ALL    # places of either
KEEP, SLOWEST = .97, .1                 # how evidence fades from moment to moment; what lies at a place never turns more slowly than this to what is found there
SIDE = 4                                # bodies that share a field in learning


def gates_of(device=None) -> torch.Tensor:
    """What sets the gates: always the same, and chosen by nobody."""
    return torch.from_numpy(np.random.default_rng(6).standard_normal((2 * N, TABLES * (OWN + ALL))).astype(np.float32)).to(device)


def stand(gates, re, im, late) -> tuple:
    """States (L, n, slots, pairs) -> where the bodies stand in every table of their own field and of that of all, counted from its first place: (n, L, H) each. late: whether a step is past its middle, (L, n);
    this sets one gate of every table of the upper levels, whose steps are long."""
    shut = (torch.cat([re.flatten(-2), im.flatten(-2)], -1) @ gates > 0).unflatten(-1, (TABLES, OWN + ALL)).transpose(0, 1)
    shut[:, 1:, :, [OWN - 1, OWN + ALL - 1]] = late[1:].T[:, :, None, None]
    table, power = torch.arange(LEVELS * TABLES, device=re.device).view(LEVELS, TABLES), 1 << torch.arange(ALL, device=re.device)
    return (table << OWN) + (shut[..., :OWN] * power[:OWN]).sum(-1), (table << ALL) + (shut[..., OWN:] * power).sum(-1)


def trust(met):
    """Where nobody has stood before, nothing is said; what was met only once is believed by half."""
    return met / (met + 1) / TABLES


def pace(met, many):
    """How far a place turns to what several bodies bring there at once."""
    return torch.maximum(many / (met + many), 1 - (1 - SLOWEST) ** many)


def together(at, what=None) -> tuple:
    """Several bodies may stand at one place: the places, who stands at which, how many there are, and what they bring on average."""
    place, who = torch.unique(at, return_inverse=True)
    many = torch.zeros(len(place), device=at.device).index_add_(0, who, torch.ones(len(who), device=at.device))
    return place, who, many, None if what is None else torch.zeros(len(place), what.shape[1], device=at.device).index_add_(0, who, what) / many.unsqueeze(1)


class Evidence:
    """How far each of the two fields is believed, for every body and level."""

    def __init__(self, bodies: int, device=None):
        self.like, self.told, self.usual = torch.zeros(bodies, LEVELS, 2, 2, device=device), torch.zeros(bodies, LEVELS, 2, device=device), torch.zeros(bodies, LEVELS, device=device)

    def lean(self, i) -> torch.Tensor:
        """(n, L, 2)"""
        loose = self.usual[i].unsqueeze(-1) + 1e-6
        return torch.linalg.solve_ex(self.like[i] + torch.diag_embed(loose.expand(-1, -1, 2)), self.told[i] + loose / 2)[0]    # of a state that has run away it tells nothing; it does not end the life

    def weigh(self, i, say, first):
        """What the fields said, (n, L, 2, N), against what was not foreseen without them, (n, L, N)."""
        usual, old = first.square().mean(-1), self.usual[i]
        self.like[i], self.told[i] = KEEP * self.like[i] + say @ say.transpose(2, 3) / N, KEEP * self.told[i] + (say @ first.unsqueeze(-1)).squeeze(-1) / N
        self.usual[i] = torch.where(old > 0, KEEP * old + (1 - KEEP) * usual, usual)


class Places:
    """The fields of all that live. Every row of `left` is a place: first those that belong to all, then those of one body after the other."""

    def __init__(self, seats: int, device=None):
        self.gates, self.evidence = gates_of(device), Evidence(seats, device)
        self.left, self.met = (torch.zeros(OURS + seats * MINE, *wide, dtype=torch.float16, device=device) for wide in ((N,), ()))    # what lies there, and how often somebody has stood there

    def read(self, seat, re, im, late) -> tuple:
        """What lies where these bodies stand: (L, n, N). And what write() needs to know of it."""
        mine, ours = stand(self.gates, re, im, late)
        at = torch.stack([OURS + seat.view(-1, 1, 1) * MINE + mine, ours], 1)                  # (n, 2, L, H)
        say = (trust(self.met[at].float()).unsqueeze(3) @ self.left[at.flatten()].view(*at.shape, N).float()).squeeze(3).transpose(1, 2)
        lean = self.evidence.lean(seat)
        return (lean.unsqueeze(2) @ say).squeeze(2).transpose(0, 1), (at, say, lean)

    def write(self, seat, heard: tuple, first, sure, present: bool = True) -> dict:
        """first: what slow weights and plastic connections alone did not foresee, (L, n, N); sure: whose sight is to be trusted; present: whether this mind has a part in the field of all.
        Gives back which share of it the fields have foreseen, and which share more than one's own alone."""
        i = torch.nonzero(sure & (first.square().mean((0, 2)) < 1e3)).squeeze(-1)              # a body whose state has run away leaves nothing behind: whoever came by would run away as well
        if not len(i):
            return {}
        (at, say, lean), first = (v[i] for v in heard), first.transpose(0, 1)[i]
        self.evidence.weigh(seat[i], say, first)
        what = first.unsqueeze(2).expand(-1, -1, TABLES, -1).reshape(-1, N)
        for where in (at[:, 0], at[:, 1])[:1 + present]:
            place, _, many, brought = together(where.flatten(), what)
            met = self.met[place].float()
            self.left[place], self.met[place] = torch.lerp(self.left[place].float(), brought, pace(met, many).unsqueeze(1)).half(), (met + many).clamp_max(6e4).half()    # more than that has no name in so few bits
        whole, alone, both = torch.stack([x.square().sum() for x in (first, first - lean[:, :, :1] * say[:, :, 0], first - (lean.unsqueeze(2) @ say).squeeze(2))]).tolist()
        return {"places": 1 - both / max(whole, 1e-6), "others": (alone - both) / max(whole, 1e-6)}

    def fresh(self, seat, re, im) -> torch.Tensor:
        """How new the places would be to these bodies at which they would stand in states of the lower levels, (levels, K, n, slots, pairs): 1 where they have never been, and less with every time. (K, n)"""
        shut = (torch.cat([re.flatten(-2), im.flatten(-2)], -1) @ self.gates > 0).unflatten(-1, (TABLES, OWN + ALL))[..., :OWN]
        shut[1:, ..., OWN - 1] = False                                                         # a step would just begin there
        place = (shut * (1 << torch.arange(OWN, device=re.device))).sum(-1)
        table = torch.arange(len(re) * TABLES, device=re.device).view(-1, 1, 1, TABLES) << OWN
        return (1 / (1 + self.met[OURS + seat.view(1, 1, -1, 1) * MINE + table + place].float())).mean((0, -1))

    def enter(self, seats):
        """These bodies begin with nothing at any place of their own."""
        for x in (self.left, self.met):
            x[OURS:].view(-1, MINE, *x.shape[1:])[seats] = 0
        for x in vars(self.evidence).values():
            x[seats] = 0

    def follow(self, seats, of):
        """What lies in the fields of some bodies lies from now on in those of others."""
        for x in (self.left, self.met):
            own = x[OURS:].view(-1, MINE, *x.shape[1:])
            own[seats] = own[of]
        for x in vars(self.evidence).values():
            x[seats] = x[of]

    def fade(self):
        """The slow weights have changed: what nobody has come across for long is believed less and less, and at last it is gone."""
        self.met.mul_(.98)
        self.met[self.met < .05] = 0

    def keep(self) -> dict:
        at = torch.nonzero(self.met).squeeze(-1)
        return {"at": at.cpu().numpy().astype(np.int32), "left": self.left[at].cpu().numpy(), "met": self.met[at].cpu().numpy(), **{k: v.cpu().numpy() for k, v in vars(self.evidence).items()}}

    @classmethod
    def take_up(cls, kept: dict | None, seats: int, device=None) -> "Places":
        self = cls(seats, device)
        if kept is not None:                                                                   # there may be more seats than there were
            at = torch.from_numpy(kept["at"].astype(np.int64)).to(device)
            self.left[at], self.met[at] = torch.from_numpy(kept["left"]).to(device), torch.from_numpy(kept["met"]).to(device).clamp_max(6e4)
            for k, v in vars(self.evidence).items():
                v[:len(kept[k])] = torch.from_numpy(kept[k]).to(device)
        return self


class Within:
    """The same for stretches that are lived through once more. They begin with nothing at any place, and those that lived side by side share a field. What lies at a place is known by who has left it there and
    when: so the gradient runs from what a moment could have used back to what an earlier one left behind, in this body or in another."""

    def __init__(self, rounds: np.ndarray, moments: int, device=None):
        """rounds: when each of the stretches began."""
        order, side, chair, s, c = np.argsort(rounds, kind="stable"), np.zeros(len(rounds), int), np.zeros(len(rounds), int), 0, -1
        for k, b in enumerate(order):
            c += 1
            if k and (rounds[b] != rounds[order[k - 1]] or c == SIDE):
                s, c = s + 1, 0
            side[b], chair[b] = s, c
        n, self.sides, self.side, self.chair = len(rounds), s + 1, torch.from_numpy(side).to(device), torch.from_numpy(chair).to(device)
        self.gates, self.evidence, self.t, self.left, self.used = gates_of(device), Evidence(n, device), 0, [], 1
        self.base = torch.stack([torch.arange(n, device=device) * MINE, n * MINE + self.side * OURS], 1).view(-1, 2, 1, 1)
        self.row = torch.zeros(n * MINE + self.sides * OURS, dtype=torch.int32, device=device)     # only places where somebody has been take a row below; in the first of them nobody has ever been
        rows = 1 + 2 * n * moments * LEVELS * TABLES
        self.share, self.met = torch.zeros(rows, moments * SIDE, dtype=torch.float16, device=device), torch.zeros(rows, device=device)

    def read(self, re, im, late):
        """What lies where the bodies stand: (L, n, N), or None as long as there is nothing."""
        lasts = self.t * SIDE
        with torch.no_grad():
            self.at = self.base + torch.stack(stand(self.gates, re, im, late), 1)              # (n, 2, L, H)
            self.lean, self.say = self.evidence.lean(slice(None)), torch.zeros(len(self.at), LEVELS, 2, N, device=re.device)
            if not self.t:
                return None
            row = self.row[self.at].long()
            every = torch.zeros(self.sides, SIDE, 2, LEVELS, lasts, device=re.device)
            every[self.side, self.chair] = (trust(self.met[row]).unsqueeze(3) @ self.share[row.flatten(), :lasts].float().view(*row.shape, lasts)).squeeze(3)
        say = every.permute(3, 0, 1, 2, 4).flatten(2, 3) @ torch.stack(self.left, 2).flatten(2, 3)     # (L, sides, chairs x 2, moments x chairs) @ (L, sides, moments x chairs, N)
        say = say.unflatten(2, (SIDE, 2))[:, self.side, self.chair].transpose(0, 1)            # (n, L, 2, N)
        self.say = say.detach()
        return (self.lean.unsqueeze(2) @ say).squeeze(2).transpose(0, 1)

    def write(self, first, sure):
        """first: (L, n, N); sure: (n,)"""
        chairs = first.new_zeros(LEVELS, self.sides * SIDE, N).index_add(1, self.side * SIDE + self.chair, first)
        self.left.append(chairs.view(LEVELS, self.sides, SIDE, N))
        with torch.no_grad():
            i = torch.nonzero(sure).squeeze(-1)
            if len(i):
                self.evidence.weigh(i, self.say[i], first.transpose(0, 1)[i])
                place, who, many, _ = together(self.at[i].flatten())
                new = place[self.row[place] == 0]
                self.row[new] = torch.arange(self.used, self.used + len(new), dtype=torch.int32, device=new.device)
                self.used += len(new)
                row = self.row[place].long()
                turn = pace(self.met[row], many)
                share = self.share[row].float() * (1 - turn).unsqueeze(1)
                share[who, self.t * SIDE + self.chair[i].repeat_interleave(2 * LEVELS * TABLES)] = (turn / many)[who]
                self.share[row], self.met[row] = share.half(), self.met[row] + many
        self.t += 1
