"""Rooms in which bodies make music, each on an instrument of its own, and hear themselves and one another.

What is struck, a string, a bar or a skin, rings on in all its partials, each with a strength, a phase and a decay of its own, until it has died away or a hand is laid upon it. Every instrument sends its wave
through the room to both ears of everybody, weaker and later the farther away it is. There the waves meet, beat against each other or cancel, and what is left is heard by the same ear that hears people
reading aloud. What the instruments are made of, how they are tuned and who sits where is another matter in every room.

The hands are free, or a score leads them that people wrote long ago. Then sooner or later a hand is let go, and it has to find by itself what to play, while others may still be led. Nothing is to be gained.
"""
from __future__ import annotations

import functools
import os

import numpy as np

from .records import RATE, ear, place

KEYS = REST = 88                        # what a finger does: it strikes one of 88 keys; nothing; or the hand is laid on all that rings
HUSH = 89
TICK, WINDOW, HOP, FRAMES = 1000, 512, 244, 3                                                  # sixteen ticks a second; in each of them an ear listens three times
GROUPS, WIDE = 12, 8                    # a partial is heard only in the few frequencies next to its own: partials that lie together are reckoned together
SKIN = np.array([1., 1.5933, 2.1355, 2.2954, 2.6531, 2.9173, 3.1555, 3.5001, 3.5985, 3.6475, 4.0589, 4.1317])    # partials of a skin on a frame: the zeros of Bessel's functions


def rooms() -> dict:
    """Family -> names of the rooms: with how many players, and whether there is a score."""
    return {"music": [f"music/{n}{led}" for n in (1, 2, 3, 4) for led in ("", "/led") if not led or score() is not None]}


@functools.lru_cache(1)
def _pages(path: str):
    return np.load(path, mmap_mode="r")


def score():
    """All notes that people wrote: (piece, hundredths of a second, key), in this order."""
    path = f"{place()}/music/book.npy"
    return _pages(path) if place() and os.path.exists(path) else None


class Instrument:
    """Eighty-eight things that ring when they are struck."""

    def __init__(self, d: np.random.Generator):
        n = np.arange(1, 13)
        made = d.integers(3)
        ratio = (n * np.sqrt(1 + 10 ** d.uniform(-5, -2.7) * n ** 2), ((2 * n + 1) / 3.0112) ** 2, SKIN)[made]                  # stiff strings; bars that are free at both ends; skins
        f = 440 * 2 ** ((np.arange(KEYS) - 48) / 12 * d.uniform(.97, 1.03) + d.uniform(-.5, .5) / 12)[:, None] * (ratio / ratio[0])
        loud = (np.abs(np.sin(np.pi * n * d.uniform(.05, .45))) if made == 0 else d.random(12)) * n ** -d.uniform(.3, 1.5)     # where it is struck, and how hard the hammer is
        heard = (f > 40) & (f < 7800)
        loud = np.where(heard, loud + 1e-3, 0)
        loud *= .15 / np.sqrt(np.square(loud).sum(1, keepdims=True))
        fade = np.exp(d.uniform(np.log(.7), np.log(6))) * (f / 440) ** d.uniform(.3, .9) * (1 if made == 0 else 2)               # high partials die sooner
        order = np.argsort(f[heard])
        f, fade, self.key, self.loud = f[heard][order], fade[heard][order], np.nonzero(heard)[0][order], loud[heard][order].astype(np.complex64)
        z = 2j * np.pi * f - fade
        self.turn = np.exp(z * TICK / RATE).astype(np.complex64)                               # what becomes of every partial in a tick
        self.at = np.exp(z * (np.arange(FRAMES) * HOP / RATE)[:, None]).astype(np.complex64)
        wave, bin_, edges = np.fft.fft(np.exp(z[:, None] * np.arange(WINDOW) / RATE) * np.hanning(WINDOW)) / 2, f * WINDOW / RATE, np.linspace(0, len(f), GROUPS + 1).astype(int)
        self.wave = []                                                                         # how it looks through one window of the ear: some partials, some frequencies, and one in terms of the other
        for a, b in zip(edges[:-1], edges[1:]):
            low, high = max(int(bin_[a]) - WIDE, 0), min(int(bin_[b - 1]) + WIDE + 2, WINDOW // 2 + 1)
            self.wave.append((slice(a, b), slice(low, high), wave[a:b, low:high].astype(np.complex64)))

    def heard(self, ring: np.ndarray) -> np.ndarray:
        """(rooms, partials) -> (rooms, times an ear listens, frequencies)"""
        now, out = ring[:, None] * self.at, np.zeros((len(ring), FRAMES, WINDOW // 2 + 1), np.complex64)
        for these, where, wave in self.wave:
            out[:, :, where] += now[:, :, these] @ wave
        return out


class Room:
    turns, joints, buttons = False, 0, KEYS + 2

    def __init__(self, name: str, seeds: list, dice: np.random.Generator):
        _, many, *led = name.split("/")
        self.players, self.led, self.worlds = int(many), bool(led), len(seeds)
        p, w = self.players, self.worlds
        self.dice, self.instruments = [np.random.default_rng(s) for s in seeds], [Instrument(dice) for _ in range(p)]
        self.ring = [np.zeros((w, len(x.key)), np.complex64) for x in self.instruments]
        # who sits where: around the middle, more or less turned to it, everybody's instrument in front of them
        turn = 2 * np.pi * (np.arange(p) + dice.uniform(-.3, .3, p)) / p
        out = np.stack([np.cos(turn), np.sin(turn)], 1)
        seat, front = out * dice.uniform(.8, 2.5, (p, 1)), turn + np.pi + dice.uniform(-.8, .8, p)
        to = (seat - .5 * out)[None] - seat[:, None]                                           # (who hears, what is heard, 2)
        far, angle = np.square(to).sum(-1), np.arctan2(to[..., 1], to[..., 0]) - front[:, None]
        hertz = np.arange(WINDOW // 2 + 1) * (RATE / WINDOW)
        shade = .3 + .7 * np.log1p(hertz / 700) / np.log1p(RATE / 1400)                        # high tones cast a sharper shadow
        way = np.zeros((p, 2, p, len(hertz)), np.complex64)
        for e, side in enumerate((1, -1)):
            open_ = (.5 + .5 * np.cos(angle - side * 1.1))[..., None]
            late = (np.sqrt(far) - .09 * np.cos(angle - side * np.pi / 2))[..., None] / 343
            way[:, e] = np.sqrt((1 - shade + shade * open_ ** 2) / (far[..., None] + .2)) * np.exp(-2j * np.pi * hertz * late)
        self.way, self.bands = way.reshape(2 * p, p, -1).transpose(2, 1, 0).copy(), ear().T    # (frequencies, what is heard, whose ear)
        self.t, self.ends, self.done = np.zeros(w, int), np.zeros(w, int), np.zeros(w, bool)
        self.loose, self.plan, self.did = np.zeros((w, p), int), [np.zeros((0, p), int)] * w, np.full(w * p, -1)

    @property
    def lent(self) -> np.ndarray:
        """Whose hand the score will lead in the coming tick."""
        return (self.led & (self.done[:, None] | (self.t[:, None] < self.loose))).reshape(-1)

    def begin(self, w: int):
        """Silence; and where there is a score, another part of another piece."""
        self.t[w], self.done[w] = 0, False
        for ring in self.ring:
            ring[w] = 0
        if self.led:
            d, p = self.dice[w], self.players
            alone = int(np.exp(d.uniform(np.log(100), np.log(1000))))                          # for so long everybody is led, more or less, and then as long again some are not
            self.ends[w], quit_ = 2 * alone, d.random(p) < .5
            quit_[d.integers(p)] = True                                                        # one of them at least
            self.loose[w] = np.where(quit_, (alone * d.uniform(.5, 1, p)).astype(int), 2 * alone)
            self.plan[w] = self.deal(d, 2 * alone)

    def deal(self, d: np.random.Generator, ticks: int) -> np.ndarray:
        """The notes of a piece from somewhere on, faster or slower, higher or lower, dealt out to the hands: each goes to a hand that is free, and there to the nearest one. (ticks, players)"""
        notes, p = score(), self.players
        a, speed, shift = int(d.integers(len(notes))), 16 / 100 * np.exp(d.uniform(np.log(.8), np.log(1.25))), int(d.integers(-5, 6))
        part = np.array(notes[a:a + 40 * ticks])
        part = part[part[:, 0] == part[0, 0]]
        when, keys = ((part[:, 1] - part[0, 1]) * speed).astype(int), part[:, 2] + shift
        plan, free, last = np.full((ticks, p), REST), [0] * p, [int(np.median(keys))] * p
        for t, key in zip(when.tolist(), keys.tolist()):
            if t >= ticks:
                break
            i = min(range(p), key=lambda i: (max(free[i], t), abs(last[i] - key)))
            now = max(free[i], t)
            if now <= t + 3 and now < ticks and 0 <= key < KEYS:                               # what no hand can reach in time is left out
                plan[now, i], free[i], last[i] = key, now + 1, key
        return plan

    def sound(self, hand: np.ndarray) -> dict:
        """hand: (worlds, players). One tick goes by; what everybody hears of it."""
        waves = []
        for i, (it, ring) in enumerate(zip(self.instruments, self.ring)):
            ring[hand[:, i] == HUSH] *= .03
            ring += it.loud * (it.key == hand[:, i, None])
            waves.append(it.heard(ring))
            ring *= it.turn
            ring[np.abs(ring) < 1e-5] = 0
        p, w = self.players, self.worlds
        met = np.stack(waves, 2).reshape(w * FRAMES, p, -1).transpose(2, 0, 1) @ self.way      # (frequencies, rooms and times, ears)
        loud = (np.square(met.real) + np.square(met.imag)).reshape(-1, w, FRAMES, 2 * p).mean(2)
        loud = np.tensordot(loud, self.bands, (0, 0))                                          # (rooms, ears, bands)
        return {"ears": np.log(loud + 3e-4).reshape(w * p, -1).astype(np.float32)}

    def start(self):
        for w in range(self.worlds):
            self.begin(w)
        z = np.zeros(self.worlds * self.players, np.float32)
        return self.sound(np.full((self.worlds, self.players), REST)), z, z.copy(), z.astype(bool), z.astype(bool), None

    def step(self, moves: np.ndarray):
        fresh, lent = self.done.copy(), self.lent.reshape(self.worlds, -1)
        hand = np.asarray(moves).reshape(self.worlds, -1).copy()
        for w in np.flatnonzero(lent.any(1) & ~fresh):
            hand[w] = np.where(lent[w], self.plan[w][self.t[w]], hand[w])
        hand[fresh] = -1
        self.did = np.where(lent, hand, -1).reshape(-1)
        for w in np.flatnonzero(fresh):
            self.begin(w)
        self.t += ~fresh
        self.done = self.led & (self.t >= self.ends) & ~fresh
        z = np.zeros(self.worlds * self.players, np.float32)
        return self.sound(np.where(hand < 0, REST, hand)), z, z.copy(), z.astype(bool), self.done.repeat(self.players), None

    def close(self):
        self.instruments = self.ring = []
