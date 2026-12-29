"""Seeing through the hand.

Nobody can tell a body that is new in a world which of the thousand numbers before its eye matter. But it has a hand, and the hand is never still. As a finger is known only by what it has done so far in this visit,
so is a number of the sight by what the hand has done to it so far. Every finger has a word, a direction without meaning, and the code of a number is the sum of the words of those fingers that have moved it, each as far
as it did. What goes on in a number by itself is taken off before: its last step, and how strongly it is drawn back to where it usually is. All numbers together, each weighed by its code, are a few numbers that say how
much of what each word brings about is there now. So whatever answers to the same fingers is seen as one, wherever it lies, however it is painted and in whatever unit it is told; and what no finger has ever moved is not
seen here at all.

One rule does this in every world, and it learns from the past of the visit alone: from sums over all that a body and its copies have lived, kept in four parts, each from times of its own. A code is believed, number by
number, as far as either half of the past foretells what the hand did in the other. How far it is believed as a whole is told by times that had no say in which numbers it is made of: among a thousand numbers some always
seem to answer. So the eye goes over to it by and by; and where the hand does nothing, or nothing that is found again, it goes on seeing as it did.

Shapes: numbers lie as (places, ROWS), one for every row of a piece of the sight; a word has WORD numbers; a move may show in LAGS moments.
"""
from __future__ import annotations

from itertools import combinations

import numpy as np
import torch

from .mind import LAGS, LATE, MINE, TAU

WORD, ROWS = MINE, 8                    # a word has as many numbers as the slots kept for the hand; and so many numbers are read off a piece: how bright each of its rows is
PARTS = 4                               # so many parts of the past are kept apart
HOLD, LEAST = 16., 4                    # how much has to be seen of a word before it counts, in each of these parts; and in so many moments at least
EVERY, VIEWS = 8, 128                   # of every so many sights one is kept, and so many of the last ones: they tell how far all numbers together stray
AFTER = (0, 1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48)                                              # so many moments after a move it is reckoned what is left of its work
UNIT = 4.4 / 15 / 255                   # what one step of a byte is worth; the same in every world


def _names() -> np.ndarray:
    """A word for every finger, by nothing but its number, which has no meaning of its own: every visit shuffles the fingers. Any 32 that lie side by side have nothing at all in common, all others next to nothing."""
    dice, row = np.random.default_rng(1), np.arange(WORD)
    even = 1. - 2 * (np.bitwise_count(row[:, None] & row).astype(int) % 2)
    return np.concatenate([even[dice.permutation(WORD)] * dice.choice([-1., 1.], WORD) for _ in range(256)]).astype(np.float32) / WORD ** .5


NAMES = _names()


def numbers(pieces: np.ndarray) -> np.ndarray:
    """Eight numbers for every piece, (n, ROWS). Where a piece shows a reading, that of its row grows with it in a straight line; in a picture it is how bright the row is."""
    return pieces.reshape(-1, ROWS, ROWS, 3)[..., :2].sum((2, 3), dtype=np.int32).astype(np.float32) * UNIT


def just_done(r: dict) -> np.ndarray:
    """What was done just before every moment of a stretch, and before that, (T, LAGS, ..): how far every joint was turned, 4 for not at all, or which button was pressed, -1 for none."""
    none = 4 if r["joints"] else -1
    before = np.zeros((0, *r["turn"].shape[1:]), np.int64) if r["before"] is None else np.atleast_2d(r["before"]) if r["joints"] else r["before"]    # the newest comes first; there was a time when less was kept
    seq = np.concatenate([np.full((LAGS - len(before), *before.shape[1:]), none), before[::-1], r["turn"][:-1]]).astype(np.int64)
    last = np.stack([seq[LATE - i:len(seq) - i] for i in range(LAGS)], 1)
    life, now = np.concatenate([np.zeros(LAGS, int), r["jump"].cumsum()]), np.arange(len(r["jump"])) + LATE
    for i in range(1, LAGS):                                                                   # what was done in a former life shows nothing in this one
        last[life[now] > life[now - i], i] = none
    return last


def told(last: np.ndarray, joints: int) -> np.ndarray:
    """The same in words, (T, LAGS * WORD)."""
    x = ((last - 4) / 4).astype(np.float32) @ NAMES[:joints] if joints else NAMES[last % len(NAMES)] * (last >= 0)[..., None]
    return x.reshape(len(last), -1)


class Grasp:
    """What one body has seen its hand do in this visit, all its copies together."""
    looks = 0                           # how often several hands were tried out for it

    def __init__(self, sights: int):
        self.at, self.first, wide = np.full(sights, -1), np.zeros((0, ROWS), np.float32), LAGS * WORD    # which of the places have ever changed, and what each of them showed at first: from there it is counted
        self.n, self.b, self.bb = np.zeros(PARTS), np.zeros((PARTS, wide)), np.zeros((PARTS, wide, wide), np.float32)    # moments, words, and words by words about their means, in every part of the past
        self.ticks = 0.                                                                        # how long all these moments lasted together
        self.s, self.q = np.zeros((PARTS, 3, 0, ROWS)), np.zeros((PARTS, 6, 0, ROWS))          # of every number: its change, its last change and itself; and all products of two of these
        self.c, self.views = np.zeros((PARTS, 3, wide, 0, ROWS), np.float16), np.zeros((0, 0, ROWS), np.float32)    # and what these have in common with the words, about the means

    def _grow(self, more: np.ndarray, first: np.ndarray):
        self.at[more] = len(self.first) + np.arange(len(more))
        self.first = np.concatenate([self.first, first])
        for k in ("s", "q", "c", "views"):
            x = getattr(self, k)
            setattr(self, k, np.concatenate([x, np.zeros((*x.shape[:-2], len(more), ROWS), x.dtype)], -2))

    def add(self, r: dict, key: np.ndarray, new: np.ndarray, since: int = 1):
        """One more stretch: key, the pieces that lay before the eye when it began; new, those that came. since: from which moment on it counts, for what copies have lived as one counts once."""
        moments, held, where, when = len(r["dt"]), r["key_i"].astype(int), r["pi"].astype(int), r["pt"].astype(int) + 1
        order = np.lexsort((when, where))
        where, when, z, z0 = where[order], when[order], numbers(new)[order], numbers(key)
        start, is_first = np.full((len(self.at), ROWS), np.nan, np.float32), np.append(True, where[1:] != where[:-1])[:len(where)]
        start[held] = z0
        was = np.concatenate([z[:1], z[:-1]])
        was[is_first] = np.where(np.isnan(start[where[is_first]]), z[is_first], start[where[is_first]])    # what comes into sight for the first time has not changed
        more = where[is_first & (self.at[where] < 0)]
        if len(more):
            self._grow(more, was[is_first & (self.at[where] < 0)])
        step = np.zeros((moments + 1, len(self.first), ROWS), np.float32)
        step[when, self.at[where]] = z - was
        mine = self.at[held] >= 0
        step[0, self.at[held[mine]]] = z0[mine] - self.first[self.at[held[mine]]]
        late = np.flatnonzero(is_first & np.isnan(start[where, 0]))                            # what another copy has seen before comes into sight here: it has not changed, but stands where it stands
        stands, t = step.copy(), np.arange(moments)
        stands[when[late], self.at[where[late]]] = z[late] - self.first[self.at[where[late]]]
        stands = stands.cumsum(0)
        calm = np.convolve(r["jump"], np.ones(LAGS + 1))[:moments] == 0                        # no life ended or began in the moments from which something could still show
        ok = r["sure"] & np.append(False, r["sure"][:-1]) & calm & (t >= max(since, 1))
        words = told(just_done(r), r["joints"])
        for h in range(PARTS):
            i = np.flatnonzero(ok & (t // (moments // PARTS) == h))
            self._sum(h, np.stack([step[i + 1], step[i], stands[i]]), words[i], float(r["dt"][i].clip(1, 16).sum()))
        self.views = np.concatenate([self.views, stands[np.flatnonzero(ok & (t % EVERY == EVERY // 2))]])[-VIEWS:]

    def _sum(self, h: int, x: np.ndarray, b: np.ndarray, ticks: float):
        """Moments of one part of the past: x, how far every number changed in them, how far just before, and where it stood, (3, moments, numbers, ROWS); b, what had been done before them, in words, (moments, words)."""
        n, m = self.n[h], len(b)
        if not m:
            return
        self.ticks += ticks
        self.q[h] += np.stack([(x[a] * x[z]).sum(0, dtype=np.float64) for a, z in ((0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2))])
        b0, x0 = b.sum(0, dtype=np.float64), x.sum(1, dtype=np.float64)
        off, aside, both = b0 / m - self.b[h] / max(n, 1), x0 / m - self.s[h] / max(n, 1), n * m / (n + m)
        b, x = torch.from_numpy((b - b0 / m).astype(np.float32)), torch.from_numpy((x - x0[:, None] / m).astype(np.float32)).flatten(2)
        self.bb[h] += (b.T @ b).numpy() + (both * np.outer(off, off)).astype(np.float32)       # about the means: where a hand does nearly the same all the time, what varies would be lost in the rounding of what does not
        self.c[h] += (b.T @ x).numpy().reshape(self.c.shape[1:]) + np.einsum("w,anr->awnr", both * off, aside).astype(np.float32)
        self.n[h], self.b[h], self.s[h] = n + m, self.b[h] + b0, self.s[h] + x0

    def tried(self, shows: np.ndarray, last: np.ndarray, ok: np.ndarray, joints: int, ticks: float):
        """What several hands have shown that were tried out from the same moment on, each of them held for some moments by a copy of the world that nobody watched. One finger differs there from another, and nothing else does:
        no other moments tell as much about a hand. shows: how bright every row of every piece was, in steps of a byte, (hands, 2 + moments, places, ROWS), the first two times before any of them moved; last: what was done
        just before every moment, as in just_done, (hands, moments, LAGS, ..); ok: which moments count, (hands, moments). All of them belong to one time, and so to one part of the past."""
        if not ok.any():                                                                       # none of them came to its end
            return
        part, self.looks = self.looks % PARTS, self.looks + 1
        z = shows.astype(np.float32) * UNIT
        step = z[:, 1:] - z[:, :-1]
        more = np.flatnonzero((np.abs(step).max((0, 1, 3)) > 1e-6) & (self.at[:z.shape[2]] < 0))
        if len(more):
            self._grow(more, z[0, 1, more])
        place = np.flatnonzero(self.at[:z.shape[2]] >= 0)
        i, h, t = self.at[place], *np.nonzero(ok)
        x = np.zeros((3, len(h), len(self.first), ROWS), np.float32)
        for out, y in zip(x, (step[h, t + 1], step[h, t], z[h, t + 1])):
            out[:, i] = y[:, place]
        x[2][:, i] -= self.first[i]
        self._sum(part, x, told(last[h, t], joints), ticks * len(h))

    def once(self, r: dict, key: np.ndarray, new: np.ndarray, since: dict):
        """The stretches of all copies of a body, one after the other: what copies have lived as one before they parted counts for the first of them. since: a table for all of them, empty at first."""
        fork = r.get("fork")
        self.add(r, key, new, since.get(fork, 1))
        if fork:
            since[fork] = fork[2] + 1

    def learn(self) -> dict | None:
        """The code of every number, and what a word does to what is seen by it; or nothing, as long as there is nothing to tell."""
        if self.n.min() < LEAST or not len(self.first):
            return None
        n, b, s, q = (torch.from_numpy(x) for x in (self.n, self.b, self.s.reshape(PARTS, 3, -1), self.q.reshape(PARTS, 6, -1)))
        bb, c, eye = torch.from_numpy(self.bb), torch.from_numpy(self.c.astype(np.float32)).flatten(3), torch.eye(LAGS * WORD)
        # what goes on by itself in every number
        many, mean = n.sum(), s.sum(0) / n.sum()
        yy, pp, vv, yp, yv, pv = q.sum(0) - many * torch.stack([mean[a] * mean[z] for a, z in ((0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2))])
        aa, dd = pp + 1, vv + 10
        det = aa * dd - pv.square()
        goes, pull = ((dd * yp - pv * yv) / det).clamp(-.95, .95), ((aa * yv - pv * yp) / det).clamp(-1, 0)
        wide = ((yy + goes.square() * pp + pull.square() * vv - 2 * goes * yp - 2 * pull * yv + 2 * goes * pull * pv).clamp_min(0) / many + .01).sqrt()
        # what is left of its changes without that, and what the hand has to do with it: as every part of the past has it, and how much of another one each of them foretells
        rest = torch.stack([torch.ones_like(goes), -goes, -pull])
        c, s = torch.einsum("hawn,an->hwn", c, rest.float()), (s * rest).sum(1)

        def tells(*h):
            h = list(h)
            k, p, z = n[h].view(-1, 1), b[h] / n[h].view(-1, 1), s[h] / n[h].view(-1, 1)
            p, z = (p - (k * p).sum(0) / k.sum()).float(), (z - (k * z).sum(0) / k.sum()).float()    # how far the means of these parts are apart
            a, y = bb[h].sum(0) + (k.float() * p).T @ p, c[h].sum(0) + (k.float() * p).T @ z
            return a, y, torch.linalg.inv(a + len(h) * HOLD * eye) @ y

        def agree(one, two):
            says = lambda x, a, y: (x * (2 * y - a @ x)).sum(0)                                                                                                                               # noqa: E731
            (a0, y0, x0), (a1, y1, x1) = one, two
            return ((says(x1, a0, y0) + says(x0, a1, y1)) / (says(x0, a0, y0) + says(x1, a1, y1)).clamp_min(1e-9)).clamp(0, 1)
        both = (tells(*range(PARTS))[2] * agree(tells(0, 1), tells(2, 3))).double()
        # how far all of it is to be believed: which numbers answer is told by two of the parts, and whether they do by the two others, who had no say in that
        parts, up, one, two = [tells(h) for h in range(PARTS)], 0., 0., 0.
        for i, j in combinations(range(PARTS), 2):
            which, (k, l) = agree(parts[i], parts[j]) / wide, (h for h in range(PARTS) if h not in (i, j))
            u, v = parts[k][2] * which, parts[l][2] * which
            up, one, two = up + float((u * v).sum()), one + float(u.square().sum()), two + float(v.square().sum())
        same = up / max((one * two) ** .5, 1e-12)
        if not same > 0:
            return None
        both = both.unflatten(0, (LAGS, WORD))
        see = both.sum(0) / wide.square()                                                      # (WORD, numbers)
        stray = float((torch.from_numpy(self.views).double().flatten(1) @ see.T).var(0, correction=0).sum()) if len(self.views) > 1 else 0.
        if not stray > 1e-12:
            return None
        see = see * (WORD / stray) ** .5
        # what of it shows in the moment itself and in those after, and what is left of that later on, for every direction in which one sees: told by traces that fade
        law, left, stands, step = [], [], torch.zeros_like(both[0]), torch.zeros_like(both[0])
        for k in range(AFTER[-1] + 1):
            step = goes * step + pull * stands + (both[k] if k < LAGS else 0)
            stands = stands + step
            if k < LAGS:
                law.append(step @ see.T)
            if k in AFTER:
                left.append(stands @ see.T)
        law, left, k = torch.stack(law), torch.stack(left), torch.tensor(AFTER, dtype=torch.float64)
        since = k.view(-1, 1) - torch.arange(LAGS)
        fades = torch.exp(-since.clamp_min(0).unsqueeze(-1) * (self.ticks / many) / torch.tensor(TAU, dtype=torch.float64)) * (since >= 0).unsqueeze(-1) / (1 + k).sqrt().view(-1, 1, 1)
        would, left = torch.einsum("klt,lwv->vtkw", fades, law).flatten(2), (left / (1 + k).sqrt().view(-1, 1, 1)).permute(2, 0, 1).flatten(1)    # (WORD, len(TAU), ..), (WORD, ..)
        like = would @ would.transpose(1, 2)
        like = like + (.01 * like.diagonal(dim1=1, dim2=2).mean(1) + 1e-12).view(-1, 1, 1) * torch.eye(len(TAU))
        lasts = torch.linalg.solve(like, (would @ left.unsqueeze(-1))).squeeze(-1).T.float().numpy()
        law, see = law.float().numpy(), see.T.float().numpy()
        seen = np.flatnonzero(np.abs(see).reshape(len(self.first), -1).max(1) > 1e-6)
        size, most, place = np.abs(see).max(0) + 1e-12, float(np.abs(law).max()) + 1e-12, np.empty(len(self.first), int)
        place[self.at[self.at >= 0]] = np.flatnonzero(self.at >= 0)
        return {"at": place[seen].astype(np.int16), "see": np.rint(see.reshape(-1, ROWS, WORD)[seen] / size * 127).astype(np.int8), "size": (size / 127).astype(np.float32),
                "mid": (self.first + self.s[:, 2].sum(0) / self.n.sum())[seen].astype(np.float32),
                "law": np.rint(law / most * 127).astype(np.int8), "most": most / 127, "lasts": lasts, "sure": PARTS * same / (1 + (PARTS - 1) * same)}


def shown(code: dict | None, place: np.ndarray, pieces: np.ndarray) -> np.ndarray:
    """What pieces at these places add to what is seen through the hand, (n, WORD)."""
    out = np.zeros((len(place), WORD), np.float32)
    if code is not None and len(place):
        row = np.full(int(max(place.max(), code["at"].max())) + 1, -1)
        row[code["at"]] = np.arange(len(code["at"]))
        i = np.flatnonzero(row[place] >= 0)
        j = row[place[i]]
        out[i] = np.einsum("nr,nrw->nw", numbers(pieces[i]) - code["mid"][j], code["see"][j].astype(np.float32)) * code["size"]
    return out


def does(code: dict | None, fingers: int, joints: int) -> np.ndarray:
    """What every finger does to what is seen through the hand, as far as the code is believed, (fingers, LAGS, WORD). How far a joint is turned is told in parts of the root of how many there are."""
    if code is None:
        return np.zeros((fingers, LAGS, WORD), np.float32)
    return np.einsum("fw,lwv->flv", NAMES[np.arange(fingers) % len(NAMES)], code["law"].astype(np.float32)) * (code["most"] * code["sure"] * max(joints, 1) ** .5)


def still_true(now, before):
    """What the fingers have been found to bring about in the slots kept for the hand was found out about the sight as the eye shows it by itself. So much of it is left where the code is believed so far, and was
    believed so far before; the rest is told by the code."""
    return np.minimum((1 - np.asarray(now)) / np.maximum(1 - np.asarray(before), 1e-3), 1.)


def grasp_all(stretches: list, unpack) -> Grasp:
    """Stretches of one body and its copies in one visit that were lived without seeing through the hand: every one of them gets the code that was to be had from those before it, and what all of them tell together is
    given back. How the body stood at the beginning is told without a code, or by the one that was used then. What hands have shown that were tried out is not remembered: where they had a say, the code stays what it was."""
    grasp = Grasp(max(r["sights"] for r in stretches))
    for k in sorted({r["k"] for r in stretches}):
        here, code, since = [r for r in stretches if r["k"] == k], grasp.learn(), {}
        for r in here:
            r["former"], r["grasp"] = r["former"] if "former" in r else r.get("grasp"), r["grasp"] if r.get("looks") else code
            grasp.once(r, unpack(r["key_b"]), unpack(r["pb"]), since)
    return grasp


class Eyes:
    """What lies before the eyes of all bodies as it is seen through the hand: the codes of all places side by side, and what is seen now."""

    def __init__(self, seats: int, sights: int):
        self.see, self.mid = np.zeros((seats, sights, ROWS, WORD), np.float32), np.zeros((seats, sights, ROWS), np.float32)
        self.shows, self.sure, self.lasts = np.zeros((seats, WORD), np.float32), np.zeros(seats, np.float32), np.zeros((seats, len(TAU), WORD), np.float32)

    def turn(self, seat: int, code: dict | None, place: np.ndarray, pieces: np.ndarray):
        """A body sees by another code from now on: what lies before its eye, pieces at these places, is seen anew."""
        for x in (self.see, self.mid, self.shows, self.sure, self.lasts):
            x[seat] = 0
        if code is not None:
            self.see[seat, code["at"]], self.mid[seat, code["at"]] = code["see"] * code["size"], code["mid"]
            self.shows[seat], self.sure[seat], self.lasts[seat] = shown(code, place, pieces).sum(0), code["sure"], code["lasts"]

    def meet(self, seat: np.ndarray, place: np.ndarray, new: np.ndarray, old: np.ndarray, held: np.ndarray):
        """New pieces, each in the place of an older one, held, or where nothing was."""
        i = np.flatnonzero(self.sure[seat] > 0)
        seat, place = seat[i], place[i]
        what = numbers(new[i]) - np.where(held[i, None], numbers(old[i]), self.mid[seat, place])
        np.add.at(self.shows, seat, np.einsum("nr,nrw->nw", what, self.see[seat, place]))


__all__ = ["NAMES", "ROWS", "WORD", "Eyes", "Grasp", "does", "grasp_all", "just_done", "numbers", "shown", "told"]
