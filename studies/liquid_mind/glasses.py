"""Glasses. A world may be turned, mirrored, drawn larger and coloured otherwise than somebody else has seen it, and then nothing that one has learned there tells a body anything: to it the same world looks like another.
At its first glance a body looks for the glasses through which its picture looks as this world looked to the first who ever saw it, and puts them on for the whole visit. Which look to go by is told by the name of the world;
the rest it finds in what is before its eye, all of it, which is more than it reads in its first moment. Of its wires only two things are asked, so that no glasses make it worse off: how large its picture is drawn, which can
be seen as well, for beside a picture there is nothing; and whether the colours that may still come would be lost. Where the glasses do not fit they are one more wiring. The mind is told nothing of all this.

Which way round and how large is told by how much one picture tells of the other at the same place, whatever colour stands for which. The colours are then told by those places that agree."""

from __future__ import annotations

import itertools
import zlib
from functools import cache

import numpy as np

SIDE, PIECES = 96, 12                                                                          # points and pieces along one side of the field
TONES = 12                                                                                     # so many colours are told apart; what was not to be seen is one more
SMALL = SIDE * 2 // 3                                                                          # no picture is drawn smaller than this, nor larger than the field
LEAST, MOST = .2, 6.                                                                           # colours are drawn together or blown up no more than this
RATIOS = sorted({a / b for a in range(8, 13) for b in range(8, 13)})                           # how much larger the world may look to one than to the other
KEYS = [(r, *way) for r in RATIOS for way in itertools.product((0, 1), repeat=3)]
LARGER = np.array([key[0] for key in KEYS])


def through(key: tuple, y: np.ndarray, x: np.ndarray) -> tuple:
    """Where in my own field lies what these glasses show at a point of the field; it may lie between two points."""
    ratio, swap, up, left = key
    y, x = ((v + .5 - SIDE / 2) / ratio + SIDE / 2 - .5 for v in (y, x))
    y, x = SIDE - 1 - y if up else y, SIDE - 1 - x if left else x
    return (x, y) if swap else (y, x)


@cache
def places() -> np.ndarray:
    """For all glasses: which of my points comes to lie at every point of the field; SIDE * SIDE stands for none."""
    grid, out = np.meshgrid(np.arange(SIDE), np.arange(SIDE), indexing="ij"), []
    for key in KEYS:
        y, x = (np.floor(v + .5).astype(int) for v in through(key, *grid))
        inside = (y >= 0) & (y < SIDE) & (x >= 0) & (x < SIDE)
        out.append(np.where(inside, y.clip(0, SIDE - 1) * SIDE + x.clip(0, SIDE - 1), SIDE * SIDE).ravel())
    return np.stack(out).astype(np.int16)


def tones(points: np.ndarray, seen: np.ndarray, rounds: int = 6) -> np.ndarray:
    """For every point which of a few colours it has, rare ones told apart as well as frequent ones."""
    out, x = np.full(len(points), TONES), points[seen].astype(np.float32)
    _, back, many = np.unique((x // 6).astype(int) @ np.array([1, 50, 2500]), return_inverse=True, return_counts=True)
    colour = np.zeros((len(many), 3), np.float32)
    np.add.at(colour, back, x)
    colour /= many[:, None]
    middle = [colour[many.argmax()]]
    for _ in range(min(TONES, len(colour)) - 1):
        off = np.min([((colour - m) ** 2).sum(1) for m in middle], 0)
        middle.append(colour[(off * np.sqrt(many)).argmax()])
    middle = np.stack(middle)
    near = lambda: ((colour[:, None] - middle) ** 2).sum(2).argmin(1)                                                                                                                      # noqa: E731
    for _ in range(rounds):
        mine = near()
        for j in range(len(middle)):
            if (mine == j).any():
                middle[j] = np.average(colour[mine == j], 0, many[mine == j])
    out[seen] = near()[back]
    return out


def tells(mine: np.ndarray, his: np.ndarray) -> np.ndarray:
    """For all glasses: how much his tone at a place tells of mine there, in nats, less what chance would seem to tell."""
    n, at = TONES + 1, np.append(mine, TONES)[places()]
    cell = ((np.arange(len(at))[:, None] * n + at) * n + his).ravel()
    both = np.bincount(cell, minlength=len(at) * n * n).reshape(len(at), n, n) / his.size
    one, other, there = both.sum(2, keepdims=True), both.sum(1, keepdims=True), both > 0
    told = np.where(there, both * np.log(np.where(there, both, 1) / np.where(there, one * other, 1)), 0).sum((1, 2))
    return told - (there.sum((1, 2)) - (one > 0).sum((1, 2)) - (other > 0).sum((1, 2)) + 1) / (2 * his.size)


def pieces(lit: np.ndarray) -> np.ndarray:
    """All points of those pieces in which there is anything to see."""
    return spread(lit.reshape(PIECES, SIDE // PIECES, PIECES, SIDE // PIECES).any((1, 3))).ravel()


def alike(x: np.ndarray, y: np.ndarray, floor: float = 9.) -> tuple:
    """The colours of x changed so that they spread as those of y do, and go with them as well as can be."""
    def root(s, p):
        e, v = np.linalg.eigh(s)
        return (v * np.maximum(e, 1e-9) ** p) @ v.T
    a, b, eye = x.mean(0), y.mean(0), floor * np.eye(3)
    xx, yy, xy = ((p - m).T @ (q - n) / len(x) + eye for p, m, q, n in ((x, a, x, a), (y, b, y, b), (x, a, y, b)))
    u, _, v = np.linalg.svd(root(xx, -.5) @ xy @ root(yy, -.5))
    mix = root(xx, -.5) @ u @ v @ root(yy, .5)
    return mix, b - a @ mix


def colours(x: np.ndarray, y: np.ndarray, tone: np.ndarray, rounds: int = 12, floor: float = 9.) -> list:
    """x: my colours, y: his at the same places, tone: which of his tones each is. By those places that agree, as long as most of his tones come out right; or so that both only spread alike; or as they are."""
    x, y = x.astype(np.float64), y.astype(np.float64)
    first = mix, off = alike(x, y)
    left = ((x @ mix + off - y) ** 2).sum(1)
    wide = max(np.median(left), 25)
    for _ in range(rounds):
        w = 1 / (1 + left / wide) ** 2
        a, b = w @ x / w.sum(), w @ y / w.sum()
        p = (x - a) * w[:, None]
        mix = np.linalg.solve(p.T @ (x - a) / w.sum() + floor * np.eye(3), p.T @ (y - b) / w.sum() + floor * first[0])
        off = b - a @ mix
        left = ((x @ mix + off - y) ** 2).sum(1)
        wide = max(.5 * wide, min(np.median(left), wide), 25)
    many = np.bincount(tone, minlength=TONES)
    count = np.sqrt(many) * (many > 20)
    good = left < min(300, ((y - y.mean(0)) ** 2).sum(1).mean() / 4)                           # nearer than one plain colour would come
    right = (np.bincount(tone, good, minlength=TONES) / np.maximum(many, 1) * count).sum() / max(count.sum(), 1e-9)
    out = []
    for (mix, off), sure in [((mix, off), right > .8)] * bool(right > .5) + [(first, False)]:
        u, s, v = np.linalg.svd(mix)
        kept = u @ np.diag(np.clip(s, LEAST, MOST)) @ v
        if sure or (x @ kept).var(0).sum() > x.var(0).sum() / 4:                               # what is not nearly all right may not make the world pale
            out.append((kept, off + x.mean(0) @ (mix - kept)))
    return out + [(np.eye(3), np.zeros(3))]


def hidden(points: np.ndarray, seen: np.ndarray, mix: np.ndarray, off: np.ndarray) -> float:
    """How much of what I can tell apart from what lies beside it could not be told apart any more."""
    def apart(p):
        p, s = p.reshape(SIDE, SIDE, 3).astype(np.float32), seen.reshape(SIDE, SIDE)
        return np.concatenate([np.abs(a - b).max(-1)[c & d] for a, b, c, d in ((p[1:], p[:-1], s[1:], s[:-1]), (p[:, 1:], p[:, :-1], s[:, 1:], s[:, :-1]))])
    before, after = apart(points), apart(np.clip(points @ mix + off, 0, 255))
    return (after < before / 6)[before > 24].mean() if (before > 24).any() else 0.


def find(mine: tuple, his: tuple, size: int, blind) -> tuple | None:
    """Two first glances, each a picture and at which of its points there was anything to see; how many points of the field mine fills from side to side; and how much of what my wires can ever show me would be lost through
    glasses -> the glasses through which mine looks like his: which way round and how large, and what becomes of the colours. None where there is too little to see."""
    (one, lit), (other, known) = ((p.reshape(-1, 3), s.ravel()) for p, s in (mine, his))
    if not lit.any() or not known.any():
        return None
    fits = (LARGER * size > SMALL - 1) & (LARGER * size < SIDE + 1)
    best = int(np.where(fits, tells(tones(one, lit), tones(other, known)), -np.inf).argmax())
    seen, there, at = pieces(lit), pieces(known), places()[best]
    both = np.append(seen, False)[at] & there
    if both.sum() < SIDE:
        return None
    return KEYS[best], *next(c for c in colours(one[at[both]], other[both], tones(other, there)[both]) if hidden(one, seen, *c) < .01 and blind(*c) < .1)


def fold(look: tuple) -> bytes | None:
    """A first glance as it is kept; nothing, where there was too little to see."""
    picture, lit = look
    return None if pieces(lit).sum() < SIDE * SIDE // PIECES else zlib.compress(np.packbits(lit).tobytes() + picture.astype(np.uint8).tobytes(), 6)


def unfold(kept: bytes) -> tuple:
    raw, n = np.frombuffer(zlib.decompress(kept), np.uint8), SIDE * SIDE // 8
    return raw[n:].reshape(SIDE, SIDE, 3), np.unpackbits(raw[:n]).astype(bool).reshape(SIDE, SIDE)


def spread(seen: np.ndarray) -> np.ndarray:
    """Pieces -> points."""
    return np.repeat(np.repeat(seen, SIDE // PIECES, 0), SIDE // PIECES, 1)
