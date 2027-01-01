"""Seeing through the hand.

Nobody can tell a body that is new in a world which of the thousand numbers before its eye matter. But it has a hand, and the hand is never still. As a finger is known only by what it has done so far in this visit,
so is a number of the sight by what the hand has done to it so far. Every finger has a word, a direction without meaning, and the code of a number is the sum of the words of those fingers that have moved it, each as far
as it did. What goes on in a number by itself is taken off before: its last step, and how strongly it is drawn back to where it usually is. All numbers together, each weighed by its code, are a few numbers that say how
much of what each word brings about is there now. So whatever answers to the same fingers is seen as one, wherever it lies, however it is painted and in whatever unit it is told; and what no finger has ever moved is not
seen here at all.

One rule does this in every world, and it learns from the past of the visit alone. Where hands can be tried out for real it learns from these alone, and from nothing but what sets them apart: they have begun at the same
moment, and whatever the world does by itself it does with all of them. What is lived tells next to nothing beside that, for in most worlds most of what is seen would have come with any other hand as well; it teaches
only where nothing can be tried out. All of it goes into sums, kept in four parts, each from times of its own. A code is believed, number by number, as far as either half of the past foretells what the hand did in the
other. How far it is believed as a whole is told by times that had no say in it, for among a thousand numbers some always seem to answer: every time that hands are tried out, the code by which the body sees has foretold
what they will do, and it is believed as far as that came true. Until this is known, or where nothing can be tried out, every part of the past is asked what it makes of a code that was learned from the three others. So
the eye goes over to it by and by; and where the hand does nothing, or nothing that is found again, it goes on seeing as it did.

Beside the rows of all pieces a sight gives some numbers as a whole (see worlds.Whole). They lie behind the last piece, as if they were some pieces more.

Shapes: numbers lie as (places, ROWS), one for every row of a piece of the sight; a word has WORD numbers; a move may show in LAGS moments.
"""
from __future__ import annotations

import zlib
from itertools import combinations

import numpy as np
import torch

from .mind import LAGS, LATE, MINE, TAU
from .worlds import WHOLE, WHOLES

WORD, ROWS = MINE, 8                    # a word has as many numbers as the slots kept for the hand; and so many numbers are read off a piece: how bright each of its rows is
PARTS = 4                               # so many parts of the past are kept apart
HOLDS, LEAST = (1., 4., 16., 64.), 4    # so much has to be seen of a word before it counts, in each of these parts, whichever of these serves best; and so many moments at least
EVERY, VIEWS = 8, 128                   # of every so many sights one is kept, and so many of the last ones: they tell how far all numbers together stray
AFTER = (0, 1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48)                                              # so many moments after a move it is reckoned what is left of its work
UNIT = 4.4 / 15 / 255                   # what one step of a byte is worth; the same in every world
LOUD, REST = 3., WHOLES * WHOLE // ROWS                                                        # how much louder than that a sight is told as a whole; and so many places that takes
FADES = .8                              # what came true of a code the last time counts for the most, what did before for so much less every time
FULL = 6e4                              # half a number, in which most of the sums are kept, holds hardly more


TWO = (0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2)


def products(x: np.ndarray) -> np.ndarray:
    """Of every number the products of its change, its last change and itself, added up over some moments, (3, moments, numbers, ROWS) -> (6, numbers, ROWS)."""
    return np.stack([(x[a] * x[z]).sum(0, dtype=np.float64) for a, z in TWO])


def _names() -> np.ndarray:
    """A word for every finger, by nothing but its number, which has no meaning of its own: every visit shuffles the fingers. Any 32 that lie side by side have nothing at all in common, all others next to nothing."""
    dice, row = np.random.default_rng(1), np.arange(WORD)
    even = 1. - 2 * (np.bitwise_count(row[:, None] & row).astype(int) % 2)
    return np.concatenate([even[dice.permutation(WORD)] * dice.choice([-1., 1.], WORD) for _ in range(256)]).astype(np.float32) / WORD ** .5


NAMES = _names()


def numbers(pieces: np.ndarray) -> np.ndarray:
    """Eight numbers for every piece, (n, ROWS). Where a piece shows a reading, that of its row grows with it in a straight line; in a picture it is how bright the row is."""
    return pieces.reshape(-1, ROWS, ROWS, 3)[..., :2].sum((2, 3), dtype=np.int32).astype(np.float32) * UNIT


def pack_whole(x: np.ndarray) -> tuple:
    """What a sight gave as a whole from the moment before a stretch to its end, (moments, numbers), as it is kept: only the numbers that are anything at all, and how each of them changed."""
    seen = np.flatnonzero(x.any(0))
    return len(x), seen.astype(np.int16), zlib.compress(np.diff(x[:, seen].astype(np.int32), axis=0, prepend=np.int32(0)).T.tobytes(), 1)


def whole_of(r: dict) -> np.ndarray | None:
    """And all of it again, as it lies behind the pieces: (moments, REST, ROWS), in steps of a byte. Nothing, where it was not kept."""
    if "whole" not in r:
        return None
    moments, seen, b = r["whole"]
    x = np.zeros((moments, REST * ROWS), np.float32)
    x[:, seen] = np.frombuffer(zlib.decompress(b), np.int32).reshape(len(seen), moments).cumsum(1, dtype=np.int32).T
    return x.reshape(moments, REST, ROWS) * LOUD


def course(r: dict, key: np.ndarray, new: np.ndarray, places: int) -> np.ndarray:
    """Every number of a sight from the moment before a stretch to its end, (moments + 1, places, ROWS), in steps of a byte, and nothing where a body has not looked yet."""
    out, whole = np.full((len(r["dt"]) + 1, places, ROWS), np.nan, np.float32), whole_of(r)
    out[0, r["key_i"].astype(int)] = numbers(key)
    out[r["pt"].astype(int) + 1, r["pi"].astype(int)] = numbers(new)
    for t in range(1, len(out)):
        still = np.isnan(out[t, :, 0])
        out[t, still] = out[t - 1, still]
    out /= UNIT
    if whole is not None:
        out[:, places - REST:] = whole
    return out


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
    looks = 0                           # how often several hands were tried out for it; since the first time nothing else has taught it
    turn = None                         # which way the directions lie in which it sees its hand; there was a time when they lay the same way in every visit
    code, true = None, (0., 0.)         # the last code that was learned; and what codes have foretold of hands that were tried out afterwards: how far that went along with what came, and how much it was

    def __init__(self, sights: int, born: int):
        self.at, self.first, wide = np.full(sights + REST, -1), np.zeros((0, ROWS), np.float32), LAGS * WORD    # which of the places have ever changed, and what each of them showed at first: from there it is counted
        self.n, self.b, self.bb = np.zeros(PARTS), np.zeros((PARTS, wide)), np.zeros((PARTS, wide, wide), np.float32)    # moments, words, and words by words about their means, in every part of the past
        self.ticks = 0.                                                                        # how long all these moments lasted together
        self.s, self.q = np.zeros((PARTS, 3, 0, ROWS)), np.zeros((PARTS, 6, 0, ROWS))          # of every number: its change, its last change and itself; and all products of two of these
        self.c, self.views = np.zeros((PARTS, 3, wide, 0, ROWS), np.float16), np.zeros((0, 0, ROWS), np.float32)    # and what these have in common with the words, about the means
        self.many, self.lived = 0, np.zeros((9, 0, ROWS))                                       # the same of all that was lived, whoever teaches what hands do: its moments, and of every number these three and their products
        # a hand has few fingers, and the first of them have the same words in every visit: so all visits would be seen in the same few directions. Which way they lie is drawn anew for every visit, by its number
        even, r = np.linalg.qr(np.random.default_rng([born, WORD]).standard_normal((WORD, WORD)))
        self.turn = even * np.sign(np.diagonal(r))

    def __setstate__(self, kept: dict):
        self.__dict__.update(kept)
        if "lived" not in kept:                                                                # from before a sight gave anything as a whole; what was learned from hands that were tried out was not told apart from
            self.at, self.looks = np.concatenate([self.at, np.full(REST, -1)]), 0              # what was lived, and so that begins anew
            self.many, self.lived = self.n.sum(), np.concatenate([self.s.sum(0), self.q.sum(0)])

    def _grow(self, more: np.ndarray, first: np.ndarray):
        self.at[more] = len(self.first) + np.arange(len(more))
        self.first = np.concatenate([self.first, first])
        for k in ("s", "q", "c", "views", "lived"):
            x = getattr(self, k)
            setattr(self, k, np.concatenate([x, np.zeros((*x.shape[:-2], len(more), ROWS), x.dtype)], -2))

    def add(self, r: dict, key: np.ndarray, new: np.ndarray, since: int = 1):
        """One more stretch: key, the pieces that lay before the eye when it began; new, those that came. since: from which moment on it counts, for what copies have lived as one counts once."""
        moments, held, where, when = len(r["dt"]), r["key_i"].astype(int), r["pi"].astype(int), r["pt"].astype(int) + 1
        order = np.lexsort((when, where))
        where, when, z, z0 = where[order], when[order], numbers(new)[order], numbers(key)
        start, is_first, whole = np.full((len(self.at), ROWS), np.nan, np.float32), np.append(True, where[1:] != where[:-1])[:len(where)], whole_of(r)
        start[held] = z0
        was = np.concatenate([z[:1], z[:-1]])
        was[is_first] = np.where(np.isnan(start[where[is_first]]), z[is_first], start[where[is_first]])    # what comes into sight for the first time has not changed
        more = where[is_first & (self.at[where] < 0)]
        if len(more):
            self._grow(more, was[is_first & (self.at[where] < 0)])
        if whole is not None:
            whole, rest = whole * UNIT, len(self.at) - REST + np.arange(REST)
            more = (self.at[rest] < 0) & (np.abs(whole - whole[:1]).max((0, 2)) > 1e-6)
            if more.any():
                self._grow(rest[more], whole[0, more])
        step = np.zeros((moments + 1, len(self.first), ROWS), np.float32)
        step[when, self.at[where]] = z - was
        if whole is not None and len(k := np.flatnonzero(self.at[rest] >= 0)):
            i = self.at[rest[k]]
            step[1:, i], step[0, i] = whole[1:, k] - whole[:-1, k], whole[0, k] - self.first[i]
        mine = self.at[held] >= 0
        step[0, self.at[held[mine]]] = z0[mine] - self.first[self.at[held[mine]]]
        late = np.flatnonzero(is_first & np.isnan(start[where, 0]))                            # what another copy has seen before comes into sight here: it has not changed, but stands where it stands
        stands, t = step.copy(), np.arange(moments)
        stands[when[late], self.at[where[late]]] = z[late] - self.first[self.at[where[late]]]
        stands = stands.cumsum(0)
        calm = np.convolve(r["jump"], np.ones(LAGS + 1))[:moments] == 0                        # no life ended or began in the moments from which something could still show
        ok = r["sure"] & np.append(False, r["sure"][:-1]) & calm & (t >= max(since, 1))
        words, i = told(just_done(r), r["joints"]), np.flatnonzero(ok)
        x = np.stack([step[i + 1], step[i], stands[i]])
        self.many, self.lived = self.many + len(i), self.lived + np.concatenate([x.sum(1, dtype=np.float64), products(x)])
        for h in range(PARTS if not self.looks else 0):
            on = i // (moments // PARTS) == h
            self._sum(h, x[:, on], words[i[on]], float(r["dt"][i[on]].clip(1, 16).sum()))
        self.views = np.concatenate([self.views, stands[np.flatnonzero(ok & (t % EVERY == EVERY // 2))]])[-VIEWS:]

    def _sum(self, h: int, x: np.ndarray, b: np.ndarray, ticks: float):
        """Moments of one part of the past: x, how far every number changed in them, how far just before, and where it stood, (3, moments, numbers, ROWS); b, what had been done before them, in words, (moments, words)."""
        n, m = self.n[h], len(b)
        if not m:
            return
        self.ticks += ticks
        self.q[h] += products(x)
        b0, x0 = b.sum(0, dtype=np.float64), x.sum(1, dtype=np.float64)
        off, aside, both = b0 / m - self.b[h] / max(n, 1), x0 / m - self.s[h] / max(n, 1), n * m / (n + m)
        b, x = torch.from_numpy((b - b0 / m).astype(np.float32)), torch.from_numpy((x - x0[:, None] / m).astype(np.float32)).flatten(2)
        self.bb[h] += (b.T @ b).numpy() + (both * np.outer(off, off)).astype(np.float32)       # about the means: where a hand does nearly the same all the time, what varies would be lost in the rounding of what does not
        c = self.c[h] + (b.T @ x).numpy().reshape(self.c.shape[1:]) + np.einsum("w,anr->awnr", both * off, aside).astype(np.float32)
        self.n[h], self.b[h], self.s[h] = n + m, self.b[h] + b0, self.s[h] + x0
        if (top := float(max(c.max(initial=0), -c.min(initial=0)))) > FULL:                    # so much was seen in a long visit that it does not fit any more: all of this part of the past counts for less from now on
            less = FULL / 2 / top
            self.ticks -= self.ticks * (1 - less) * self.n[h] / self.n.sum()
            for sums in (self.n, self.b, self.bb, self.s, self.q):
                sums[h] *= less
            c *= less
        self.c[h] = c

    def tried(self, shows: np.ndarray, last: np.ndarray, ok: np.ndarray, joints: int, ticks: float):
        """What several hands have shown that were tried out from the same moment on, each of them held for some moments by a copy of the world that nobody watched. One finger differs there from another, and nothing else does.
        So everything is told by how far it is from the mean of all hands of the same body in the same moment: what the world does by itself is gone from that. shows: every number, in steps of a byte, (hands, bodies,
        2 + moments, places, ROWS), the first two times before any of them moved; last: what was done just before every moment, as in just_done, (hands, bodies, moments, LAGS, ..); ok: which moments count, (hands, bodies,
        moments). All of them belong to one time, and so to one part of the past."""
        ok = ok & (ok.sum(0) > 1)                                                              # a hand alone tells nothing
        if not ok.any():
            return
        if not self.looks:                                                                     # from now on nothing else teaches it
            self.ticks = 0.
            for x in (self.n, self.b, self.bb, self.s, self.q, self.c):
                x[:] = 0
        part, self.looks = self.looks % PARTS, self.looks + 1
        z, words = shows.astype(np.float32) * UNIT, told(last.reshape(-1, *last.shape[3:]), joints).reshape(*ok.shape, LAGS, WORD)
        if self.code is not None:
            self.true = tuple(FADES * a + b for a, b in zip(self.true, came_true(self.code, z[:, :, 1:], words, ok, ticks)))
        self._apart(part, z, words, ok, ticks)
        # in a pause nothing moves of what the hand can move, and a code that is as loud there as it should be would be far too loud afterwards: so it is also asked how far hands have brought it. Each on another body
        ends = [(h, h % ok.shape[1], np.flatnonzero(ok[h, h % ok.shape[1]])[-1] + 2) for h in range(len(ok)) if ok[h, h % ok.shape[1]].any()]
        if ends:
            place, more = np.flatnonzero(self.at[:z.shape[3]] >= 0), np.zeros((len(ends), len(self.first), ROWS), np.float32)
            more[:, self.at[place]] = z[tuple(np.array(ends).T)][:, place] - self.first[self.at[place]]
            self.views = np.concatenate([self.views, more])[-VIEWS:]

    def _apart(self, part: int, z: np.ndarray, words: np.ndarray, ok: np.ndarray, ticks: float):
        """What sets hands apart goes into one part of the past."""
        step = z[:, :, 1:] - z[:, :, :-1]
        more = np.flatnonzero((np.abs(step).max((0, 1, 2, 4)) > 1e-6) & (self.at[:z.shape[3]] < 0))
        if len(more):
            self._grow(more, z[0, 0, 1, more])
        place = np.flatnonzero(self.at[:z.shape[3]] >= 0)
        i, (h, b, t), many = self.at[place], np.nonzero(ok), np.maximum(ok.sum(0), 1)
        apart = lambda y: y[h, b, t] - (np.einsum("hbt,hbt...->bt...", ok.astype(np.float32), y) / many.reshape(*many.shape, *[1] * (y.ndim - 3)))[b, t]                                     # noqa: E731
        x = np.zeros((3, len(h), len(self.first), ROWS), np.float32)
        for out, y in zip(x, (step[:, :, 1:], step[:, :, :-1], z[:, :, 1:-1])):
            out[:, i] = apart(y[:, :, :, place])
        self._sum(part, x, apart(words.reshape(*ok.shape, -1)), ticks * len(h))

    def parted(self, rs: list, keys: list, news: list):
        """The stretches of the copies of one body that have gone their own ways from the same moment on; keys, news: as add has them. They have begun alike, as hands have that are tried out, and nothing but their hands has set
        them apart since: so what they live teaches the law in the same way. It belongs to the time at which hands are tried out next."""
        moments, joints = len(rs[0]["dt"]), rs[0]["joints"]
        since = max(rs[0]["fork"][2], 1)
        if len(rs) < 2 or not self.looks or moments - since < LEAST:
            return
        z = np.stack([course(r, key, new, len(self.at)) for r, key, new in zip(rs, keys, news)])[:, None, since - 1:]
        z = np.where(np.isfinite(z[..., 0]).all((0, 1, 2))[:, None], z, 0.).astype(np.float32) * UNIT    # where one of them has not looked it says nothing of the others
        ok = np.stack([(np.convolve(r["jump"], np.ones(LAGS + 1))[:moments] == 0) & r["sure"] for r in rs])[:, None, since:] & np.stack([(r["jump"] | r["ended"])[since:].cumsum() == 0 for r in rs])[:, None]
        ok = ok & (ok.sum(0) > 1)
        if ok.any():                                                                           # what the code has foretold of them is not asked: it is believed as far as hands are concerned that are held for a while
            words = np.stack([told(just_done(r)[since:], joints) for r in rs]).reshape(*ok.shape, LAGS, WORD)
            self._apart(self.looks % PARTS, z, words, ok, float(np.mean([r["dt"][since:] for r in rs])))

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
        n, b, s, q = (torch.from_numpy(x) for x in (self.n, self.b, self.s.reshape(PARTS, 3, -1), self.q.sum(0).reshape(6, -1)))
        bb, c, eye = torch.from_numpy(self.bb), torch.from_numpy(self.c.astype(np.float32)).flatten(3), torch.eye(LAGS * WORD)
        # how every number goes on by itself: that is known from all that was lived
        about = lambda s, q, n: q - torch.stack([s[a] * s[z] for a, z in TWO]) / n             # noqa: E731 - products about the means
        _, pp, vv, yp, yv, pv = about(*torch.from_numpy(self.lived).reshape(9, -1).split((3, 6)), max(self.many, 1))
        aa, dd = pp + 1, vv + 10
        det = aa * dd - pv.square()
        goes, pull = ((dd * yp - pv * yv) / det).clamp(-.95, .95), ((aa * yv - pv * yp) / det).clamp(-1, 0)
        many = n.sum()
        yy, pp, vv, yp, yv, pv = about(s.sum(0), q, many)
        wide = ((yy + goes.square() * pp + pull.square() * vv - 2 * goes * yp - 2 * pull * yv + 2 * goes * pull * pv).clamp_min(0) / many + .01).sqrt()
        # what is left of its changes without that, and what the hand has to do with it: as every part of the past has it, and how much of another one each of them foretells
        rest = torch.stack([torch.ones_like(goes), -goes, -pull])
        c, s = torch.einsum("hawn,an->hwn", c, rest.float()), (s * rest).sum(1)

        def of(*h):
            h = list(h)
            k, p, z = n[h].view(-1, 1), b[h] / n[h].view(-1, 1), s[h] / n[h].view(-1, 1)
            p, z = (p - (k * p).sum(0) / k.sum()).float(), (z - (k * z).sum(0) / k.sum()).float()    # how far the means of these parts are apart
            return bb[h].sum(0) + (k.float() * p).T @ p, c[h].sum(0) + (k.float() * p).T @ z

        # how much has to be seen of a word before it counts is found out as well: as much as lets either half of the past foretell the other one best
        halves, got = [of(0, 1), of(2, 3)], torch.zeros(len(HOLDS))
        for (a, y), (a_, y_) in (halves, halves[::-1]):
            y, y_ = y / wide.float(), y_ / wide.float()
            for i, much in enumerate(HOLDS):
                x = torch.cholesky_solve(y, torch.linalg.cholesky(a + 2 * much * eye))
                got[i] += (x * (2 * y_ - a_ @ x)).sum()
        hold = HOLDS[int(got.argmax())]

        def tells(*h):
            a, y = of(*h)
            return a, y, torch.linalg.inv(a + len(h) * hold * eye) @ y

        def agree(one, two):
            says = lambda x, a, y: (x * (2 * y - a @ x)).sum(0)                                                                                                                               # noqa: E731
            (a0, y0, x0), (a1, y1, x1) = one, two
            return ((says(x1, a0, y0) + says(x0, a1, y1)) / (says(x0, a0, y0) + says(x1, a1, y1)).clamp_min(1e-9)).clamp(0, 1)
        both = (tells(*range(PARTS))[2] * agree(tells(0, 1), tells(2, 3))).double()
        # how far all of it is to be believed: as far as came true what codes have foretold. As long as none has, every part of the past is asked how far that would have come true in it what the three others tell
        up, much = self.true
        if not much > 0:
            parts = [tells(h) for h in range(PARTS)]
            for h, (a, y, _) in enumerate(parts):
                others = [i for i in range(PARTS) if i != h]
                x = tells(*others)[2] * sum(agree(parts[i], parts[j]) for i, j in combinations(others, 2)) / 3
                see = (x.unflatten(0, (LAGS, WORD)).sum(0) / wide.square()).float()
                y, x = y @ see.T, x @ see.T
                up, much = up + float((x * y).sum()), much + float((x * (a @ x)).sum())
        sure = min(max(up / max(much, 1e-12), 0.), 1.)
        both = both.unflatten(0, (LAGS, WORD))
        see = both.sum(0) / wide.square()                                                      # (WORD, numbers)
        if self.turn is not None:
            see = torch.from_numpy(self.turn) @ see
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
        self.code = {"at": place[seen].astype(np.int16), "see": np.rint(see.reshape(-1, ROWS, WORD)[seen] / size * 127).astype(np.int8), "size": (size / 127).astype(np.float32),
                "mid": (self.first + self.lived[2] / max(self.many, 1))[seen].astype(np.float32),
                "law": np.rint(law / most * 127).astype(np.int8), "most": most / 127, "lasts": lasts, "sure": sure}
        return self.code if sure > 0 else None                                                 # one that nobody believes is asked again when hands are tried out the next time


def came_true(code: dict, z: np.ndarray, words: np.ndarray, ok: np.ndarray, ticks: float) -> tuple:
    """What a code foretells of hands that begin at the same moment, and what sets them apart afterwards in what is seen by it: how far the one goes along with the other, and how much it is. Every body has one voice, however
    far apart its hands have come: each is measured by that. z: every number at the beginning and after every moment, (hands, bodies, 1 + moments, places, ROWS); words: what was done before every moment, (hands, bodies,
    moments, LAGS, WORD); ok: which moments count, (hands, bodies, moments)."""
    s = np.einsum("hbtnr,nrw->hbtw", z[:, :, :, code["at"]] - code["mid"], code["see"].astype(np.float32)) * code["size"]
    does, run, fade = np.einsum("hbtlw,lwv->hbtv", words, code["law"].astype(np.float32)) * code["most"], np.zeros((*ok.shape[:2], len(TAU), WORD)), np.exp(-ticks / np.array(TAU))[:, None]
    up = much = there = 0.
    for t in range(ok.shape[2]):
        run = run * fade + does[:, :, t, None]
        if (t + 1).bit_count() == 1:                                                           # after 1, 2, 4, 8, .. moments
            on = ok[:, :, :t + 1].all(2)
            on = (on & (on.sum(0) > 1))[..., None]
            came, said = (np.where(on, x - np.where(on, x, 0).sum(0) / np.maximum(on.sum(0), 1), 0) for x in (s[:, :, t + 1] - s[:, :, 0], (run * code["lasts"]).sum(2)))
            up, much, there = up + (came * said).sum((0, 2)), much + np.square(said).sum((0, 2)), there + (np.square(came) + .01 * on).sum((0, 2)) + 1e-9
    return float((up / there).sum()), float((much / there).sum())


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


def spread(code: dict | None, sights: int, whole: np.ndarray | None) -> np.ndarray:
    """What a sight as a whole adds to that, at many times: whole, (.., REST, ROWS), as whole_of gives it. (.., WORD)"""
    if code is None or whole is None or not (i := code["at"] >= sights).any():
        return np.zeros((*(() if whole is None else whole.shape[:-2]), WORD), np.float32)
    return np.einsum("...nr,nrw->...w", whole[..., code["at"][i].astype(int) - sights, :] * UNIT - code["mid"][i], code["see"][i].astype(np.float32)).astype(np.float32) * code["size"]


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
    grasp = Grasp(max(r["sights"] for r in stretches), min(r["visit"] for r in stretches))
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
        self.rest = np.zeros((seats, REST, ROWS, WORD), np.float32)                            # the same for what a sight gives as a whole

    def turn(self, seat: int, code: dict | None, place: np.ndarray, pieces: np.ndarray, sights: int, whole: np.ndarray):
        """A body sees by another code from now on: what lies before its eye, pieces at these places and the whole of the sight, is seen anew."""
        for x in (self.see, self.mid, self.shows, self.sure, self.lasts, self.rest):
            x[seat] = 0
        if code is not None:
            i, see = code["at"] < sights, code["see"] * code["size"]
            self.see[seat, code["at"][i]], self.mid[seat, code["at"][i]], self.rest[seat, code["at"][~i].astype(int) - sights] = see[i], code["mid"][i], see[~i]
            self.shows[seat], self.sure[seat], self.lasts[seat] = shown(code, place, pieces).sum(0) + spread(code, sights, whole.reshape(REST, ROWS) * LOUD), code["sure"], code["lasts"]

    def meet(self, seat: np.ndarray, place: np.ndarray, new: np.ndarray, old: np.ndarray, held: np.ndarray):
        """New pieces, each in the place of an older one, held, or where nothing was."""
        i = np.flatnonzero(self.sure[seat] > 0)
        seat, place = seat[i], place[i]
        what = numbers(new[i]) - np.where(held[i, None], numbers(old[i]), self.mid[seat, place])
        np.add.at(self.shows, seat, np.einsum("nr,nrw->nw", what, self.see[seat, place]))

    def sweep(self, seat: np.ndarray, now: np.ndarray, before: np.ndarray):
        """What the sight of these bodies gives as a whole has changed: (n, WHOLES * WHOLE), in steps of a byte."""
        i = np.flatnonzero(self.sure[seat] > 0)
        self.shows[seat[i]] += np.einsum("nx,nxw->nw", (now[i] - before[i]) * (LOUD * UNIT), self.rest[seat[i]].reshape(len(i), REST * ROWS, WORD))


__all__ = ["NAMES", "ROWS", "WORD", "Eyes", "Grasp", "does", "grasp_all", "just_done", "numbers", "pack_whole", "shown", "spread", "told", "whole_of"]
