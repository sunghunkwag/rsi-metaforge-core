"""Two memories, and the way something is found in them.

Episodic memory keeps bounded fragments of what really happened. The store of patterns keeps, for many fragments at once, how a situation answered to what was done in it (the key), which way
of thinking served there (the routine), a small source fragment to read both from again, and how unsure that was.

A key is made only out of comparisons inside one stretch of experience: does this change resemble the change three moments ago, was the move the same, has this place been seen before, do changes
resemble each other when the moves of two moments before were the same. Such
numbers stay the same when the sense is swapped for another, when a picture is turned around in the space of codes, or when the moves are renumbered. So a relation can be found again in a
field that looks nothing like the one in which it was learned, and nobody has to say which thing corresponds to which.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from .core import TimedCell, mlp

LAGS, SHIFTS = 6, 5
FOLLOWS = 3 * LAGS + 3                                          # numbers about one moment that are consequences ...
TOLD = FOLLOWS + LAGS + 3 + 3 * SHIFTS                          # ... and all of them


def relations(code, act, utility, cost, first, elapsed):
    """[batch, time, ...] -> the numbers above, [batch, time, TOLD]; which of the consequences are known, [batch, time, FOLLOWS]; and which of the last moves were the same, [batch, time, SHIFTS * LAGS].

    `code`: whitened code of what was sensed; `act`: the latent action that led to it. For every lag: is this change like that one, does the course bend the same way as it did then, how far is it from
    where it was then, was the move the same. And for every shift: do changes (their directions, their bends, their sizes) resemble each other when the moves of so many moments before were the same?"""
    b, t, d = code.shape
    ages = [torch.zeros(b, device=code.device)]
    for i in range(1, t):
        ages.append((ages[-1] + 1) * (1 - first[:, i]))
    age = torch.stack(ages, 1)
    back = lambda x, lag: F.pad(x[:, :-lag], (0, 0, lag, 0)) if 0 < lag < t else x if lag == 0 else torch.zeros_like(x)      # noqa: E731
    change = (code - back(code, 1)) * (age >= 1)[..., None]
    pace = change / elapsed[..., None]
    bend = (pace - back(pace, 1)) * (age >= 2)[..., None]
    u, v, w = (F.normalize(x, dim=-1, eps=1e-3) for x in (change, bend, act))
    lags = range(1, LAGS + 1)
    knows = lambda n: torch.stack([(age >= lag + n).float() for lag in lags], -1)       # noqa: E731
    alike = torch.stack([(u * back(u, lag)).sum(-1) for lag in lags], -1) * knows(1)
    bent = torch.stack([(v * back(v, lag)).sum(-1) for lag in lags], -1) * knows(2)
    far = torch.stack([torch.tanh((code - back(code, lag)).pow(2).mean(-1).sqrt()) for lag in lags], -1) * knows(0)
    same = torch.stack([(w * back(w, lag)).sum(-1) for lag in lags], -1)
    moves = [back(same, shift) * knows(1 + shift) for shift in range(SHIFTS)]
    size, ones = torch.tanh(change.pow(2).mean(-1).sqrt()), (age >= 1).float()
    large = 1 - 2 * torch.cat([(size[..., None] - back(size[..., None], lag)).abs() for lag in lags], -1)
    agree = [((x * (2 * m - 1)) * k).sum(-1) / k.sum(-1).clamp_min(1) for x, n in ((alike, 1), (bent, 2), (large, 1)) for shift, m in enumerate(moves) for k in (knows(max(n, 1 + shift)),)]
    told = torch.cat([alike, bent, far, torch.stack([size, utility, cost], -1), moves[0], torch.stack([first, torch.log(elapsed), age.clamp(max=LAGS + 1) / (LAGS + 1), *agree], -1)], -1)
    return told, torch.cat([knows(1), knows(2), knows(0), ones[..., None].expand(-1, -1, 3)], -1), torch.cat(moves, -1)


def when_effects_show(told):
    """[batch, time, TOLD] -> after how many moments the effects of moves showed in this stretch, [batch, SHIFTS], and whether that could be seen at all, [batch].

    Whether it showed in the direction, the bend or the size of the changes is left out: only the moment counts, so that the same answer holds for a camera and for a pole."""
    agree = told[..., -3 * SHIFTS:].unflatten(-1, (3, SHIFTS))
    seen = (agree.abs() > 1e-6).float()
    mean = (agree * seen).sum(1) / seen.sum(1).clamp_min(1)                                                # [batch, kind, shift]
    x = (mean - mean.mean(-1, keepdim=True)).sum(1)
    return x / (x.std(-1, keepdim=True) + 0.05), (seen.sum(1).amin((1, 2)) >= 3).float()


class Response(nn.Module):
    """How this situation answers, as one vector (the key), and which sequence of operations has been in use, as another (the routine). Both are read from the observed past only."""

    def __init__(self, cfg):
        super().__init__()
        self.size = cfg.hidden // 2
        self.pattern = TimedCell(self.size, TOLD + 1, cfg.hidden, rate=(0.5, 0.1, 0.02))
        self.to_key = nn.Linear(self.size, cfg.key)
        self.trace = cfg.ops + cfg.slots + 1
        self.habit = TimedCell(self.size, self.size + self.trace, cfg.hidden, rate=(0.5, 0.1))
        self.to_routine = nn.Linear(self.size, cfg.routine)
        self.later = mlp(cfg.key + TOLD + SHIFTS * LAGS + 1, cfg.hidden, FOLLOWS)               # what the key is good for: the later part of an episode
        self.when, self.when_so = nn.Linear(cfg.key, SHIFTS), nn.Linear(cfg.routine, SHIFTS)                # ... and what both are good for: when the effects of moves will show
        self.replay = nn.Linear(cfg.routine, cfg.thoughts * cfg.ops)                   # what the routine is good for: the operations that come

    def forward(self, pattern, habit, told, surprise, trace, elapsed):
        elapsed = elapsed.view(-1, 1)
        pattern = self.pattern(pattern, torch.cat([told, surprise[:, None]], -1), elapsed)
        return pattern, self.habit(habit, torch.cat([pattern, trace], -1), elapsed)

    def key(self, pattern):
        return F.normalize(self.to_key(pattern), dim=-1)

    def routine(self, habit):
        return torch.tanh(self.to_routine(habit))

    def foretell(self, key):
        """What a pattern foretells about any body: after how many moments the effects of moves will show."""
        x = self.when(key)
        return F.normalize(x - x.mean(-1, keepdim=True), dim=-1)

    def likeness(self, mine, theirs):
        """How alike patterns are, [rows, others]: mostly in what they foretell, a little in everything else that is in the key."""
        return (torch.mm(self.foretell(mine), self.foretell(theirs).t()) + 0.2 * torch.mm(mine, theirs.t())) / 1.2

    def expect(self, key, told, moves):
        """[batch, key], [batch, time, ...] -> the consequences at every next moment, given which moves have been made until then."""
        n = told.shape[1] - 1
        return self.later(torch.cat([key[:, None].expand(-1, n, -1), told[:, :-1], moves[:, 1:], told[:, 1:, FOLLOWS + LAGS + 1:FOLLOWS + LAGS + 2]], -1))


NUMBERS = ("utility", "cost", "first", "last", "ended", "elapsed", "chance", "doubt")


@dataclass
class Fragment:
    """Something that really happened, from one stream. Imagined events have no way in here: only `Worker.step` makes fragments, out of what a field has handed out."""
    socket: str
    sight: torch.Tensor                                         # [time, ...]
    move: torch.Tensor                                          # [time]
    numbers: torch.Tensor                                       # [time, len(NUMBERS)]
    plan: torch.Tensor                                          # [time, moves]: what steering made of it at the time
    mood: torch.Tensor                                          # the state of mind when it began
    before: int                                                 # the move that led into it
    uid: int = 0
    key: torch.Tensor | None = None                             # the response pattern of its earlier half
    worth: float = 1.0                                          # how much there is still to learn from it

    def half(self) -> "Fragment":
        n = len(self.move) // 2
        return Fragment(self.socket, self.sight[:n].clone(), self.move[:n].clone(), self.numbers[:n].clone(), self.plan[:n].clone(), self.mood, self.before, self.uid, self.key)


@dataclass
class Episodes:
    """Bounded fragments of real experience. New ones wait in a bounded queue until the next update has seen them."""
    room: int
    kept: list = field(default_factory=list)
    queue: deque = field(default_factory=lambda: deque(maxlen=64))
    made: int = 0

    def put(self, fragment: Fragment, rng: np.random.Generator, uid: int):
        fragment.uid = uid
        self.made += 1
        self.queue.append(fragment)
        self.kept.append(fragment)
        if len(self.kept) > self.room:                           # forget what is there twice: of a sample, one of the two that answer most alike
            pick = rng.choice(len(self.kept) - 1, min(48, len(self.kept) - 1), replace=False)
            keys = torch.stack([self.kept[i].key for i in pick])
            same = torch.tensor([[self.kept[i].socket == self.kept[j].socket for j in pick] for i in pick])
            near = torch.mm(keys, keys.t()) - 4 * torch.eye(len(pick)) - 3 * (~same).float()
            a, b = divmod(int(near.argmax()), len(pick))
            self.kept.pop(int(min(pick[a], pick[b])))

    def take(self, n: int, recent: int, rng: np.random.Generator) -> list:
        """The newest ones that wait, and older ones: half of those by how much there is to learn, half by plain chance, every wiring alike."""
        out = [self.queue.pop() for _ in range(min(recent, len(self.queue)))]
        sockets = sorted({f.socket for f in self.kept})
        while len(out) < n:
            group = [f for f in self.kept if f.socket == sockets[rng.integers(len(sockets))]] if rng.random() < 0.5 else self.kept
            if rng.random() < 0.5:
                p = np.array([f.worth for f in group]) + 1e-3
                out.append(group[rng.choice(len(group), p=p / p.sum())])
            else:
                out.append(group[rng.integers(len(group))])
        return out

    def by_uid(self, uids) -> list:
        wanted = set(uids)
        return [f for f in self.kept if f.uid in wanted]


class Patterns:
    """Reusable patterns, each out of many fragments: a key, a routine, a source fragment, how unsure it is, and how it has served."""
    COLUMNS = ("unsure", "gain", "uses", "made", "stamp")

    def __init__(self, cfg):
        self.keys, self.routines = torch.zeros(cfg.patterns, cfg.key), torch.zeros(cfg.patterns, cfg.routine)
        self.sheet = torch.zeros(cfg.patterns, len(self.COLUMNS))
        self.live = torch.zeros(cfg.patterns, dtype=torch.bool)
        self.source, self.served, self.where = [None] * cfg.patterns, [set() for _ in range(cfg.patterns)], [deque(maxlen=6) for _ in range(cfg.patterns)]
        self.drift = 0.0

    def column(self, name):
        return self.sheet[:, self.COLUMNS.index(name)]

    def __len__(self):
        return int(self.live.sum())

    def find(self, response: Response, keys, n: int, not_these=None):
        """The patterns that foretell what the observed past foretells, [streams, n]; -1 where there is none. The first is the most alike one, each further one the most alike of those that foretell
        something else, so that the evidence has something to decide between. Likeness decides who gets a hearing, never how much it is believed."""
        stored = self.keys.to(keys.device)
        near = response.likeness(keys, stored).cpu().masked_fill(~self.live[None], -9.0)
        if not_these is not None:
            rows, cols = torch.nonzero(not_these >= 0, as_tuple=True)
            near[rows, not_these[rows, cols]] = -9.0
        told, out = response.foretell(stored).cpu(), []
        for _ in range(n):
            score, which = near.max(-1)
            out.append(torch.where(score > -1.5, which, -1))
            near = near.masked_fill(torch.mm(told[which], told.t()) > 0.8, -9.0)
        return torch.stack(out, -1)

    def add(self, key, routine, unsure: float, source: Fragment, now: int, busy: set = frozenset()) -> int:
        """`busy`: patterns that are being tried right now; they are not given up."""
        key, routine = key.cpu(), routine.cpu()
        if len(self):
            near = torch.mv(self.keys, key).masked_fill(~self.live, -9.0)
            i = int(near.argmax())
            if near[i] > 0.97 and float((self.routines[i] - routine).pow(2).mean()) < 0.02:           # one more fragment of a pattern that is there already
                made = float(self.column("made")[i]) + 1
                rate = max(0.1, 1 / made)
                self.keys[i] = F.normalize(self.keys[i] + rate * (key - self.keys[i]), dim=0)
                self.routines[i] += rate * (routine - self.routines[i])
                self.column("unsure")[i] += rate * (unsure - self.column("unsure")[i])
                self.column("made")[i], self.column("stamp")[i] = made, now
                if unsure <= float(self.column("unsure")[i]):
                    self.source[i] = source
                return i
        if bool(self.live.all()):                                # give up the one that has served least, in the fewest kinds of places, for the longest time
            worth = self.column("gain") * torch.log1p(self.column("uses")) + 0.05 * torch.tensor([float(len(s)) for s in self.served]) - 1e-5 * (now - self.column("stamp"))
            worth[list(busy)] = 9.0
            i = int(worth.argmin())
        else:
            i = int((~self.live).nonzero()[0])
        self.keys[i], self.routines[i], self.live[i], self.source[i] = key, routine, True, source
        self.sheet[i] = torch.tensor([unsure, 0.0, 0.0, 1.0, float(now)])
        self.served[i], self.where[i] = set(), deque(maxlen=6)
        return i

    def credit(self, i: int, gain: float, socket: str, uid: int, now: int):
        """It was tried on a fragment and did better (or worse) than the mind's own reading by `gain`."""
        self.column("uses")[i] += 1
        self.column("gain")[i] += 0.2 * (gain - self.column("gain")[i])
        self.column("stamp")[i] = now
        if gain > 0:
            self.served[i].add(socket)
            self.where[i].append(uid)

    def proven(self) -> list:
        """Patterns that keep helping in more than one kind of place, or many times in one."""
        good = self.live & (self.column("gain") > 0.02) & (self.column("uses") >= 3)
        return sorted(good.nonzero()[:, 0].tolist(), key=lambda i: (len(self.served[i]), float(self.column("gain")[i])), reverse=True)

    def refresh(self, read, n: int, rng: np.random.Generator):
        """Representations drift while the mind learns: read keys and routines again from the source fragments, the longest unread first by chance."""
        have = self.live.nonzero()[:, 0].numpy()
        if not len(have):
            return
        which = rng.choice(have, min(n, len(have)), replace=False)
        keys, routines = read([self.source[i] for i in which])
        self.drift = float(1 - (self.keys[which] * keys.cpu()).sum(-1).mean())
        self.keys[which], self.routines[which] = keys.cpu(), routines.cpu()
