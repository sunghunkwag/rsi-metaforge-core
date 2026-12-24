"""Worlds beyond games: records of what really happened, unfolding before a body as they did then. Nothing in them answers to the mind except the body it has there.

In the weather it is an eye above the globe, which can move and look closer. Among people who read aloud it is a head with two ears, which can turn and walk about. In the record of a robot arm it is the
arm itself, and somebody else leads it: what it does is what was done then, and the mind is told. No record says what is good, so there is nothing to gain, except where the record itself tells of success.
"""
from __future__ import annotations

import glob
import os

import numpy as np

KINDS = ("weather", "speech", "robot")
CLOSE = 64                              # points of the picture an eye sees, along each side
BANDS, RATE = 64, 16000                 # what an ear tells apart, and samples of a sound wave in a second


def place() -> str:
    where = os.environ.get("LIQUID_MIND_DATA", "")
    return where and os.path.abspath(where)


def ear() -> np.ndarray:
    """Bands as an ear hears them: narrow below, wide above. (bands, frequencies)"""
    mel = lambda f: 2595 * np.log10(1 + f / 700)                                                                                                                                                             # noqa: E731
    edge = 700 * (10 ** (np.linspace(mel(60), mel(7800), BANDS + 2) / 2595) - 1)
    f = np.arange(257) * (RATE / 512)
    return np.stack([np.maximum(0, np.minimum((f - a) / (b - a), (c - f) / (c - b))) for a, b, c in zip(edge[:-2], edge[1:-1], edge[2:])]).astype(np.float32)


def records() -> dict:
    """Family -> names of the records that are there."""
    found = {k: sorted(os.path.basename(p)[:-4] for p in glob.glob(f"{place()}/{k}/*.npy")) for k in KINDS} if place() else {}
    return {k: [f"record/{k}/{n}" for n in v] for k, v in found.items() if v}


class Record:
    """What the bodies meet follows from their seeds and their moves alone, as in any engine."""
    players, turns, buttons, joints, led = 1, False, 0, 0, False

    def __init__(self, name: str, seeds: list, dice: np.random.Generator):
        self.n, self.dice, self.path = len(seeds), [np.random.default_rng(s) for s in seeds], f"{place()}/{name[7:]}"
        self.x = np.load(self.path + ".npy", mmap_mode="r")
        self.t, self.done, self.rows = np.zeros(self.n, int), np.zeros(self.n, bool), np.arange(self.n)
        self.prepare(dice)

    def start(self):
        for i in self.rows:
            self.begin(i)
        z = np.zeros(self.n, np.float32)
        return self.sight(), z, z.copy(), z.astype(bool), z.astype(bool), None

    def step(self, moves: np.ndarray):
        fresh = self.done.copy()
        gain = self.pass_on(np.clip(moves, -1, 1), ~fresh)
        for i in np.flatnonzero(fresh):
            self.begin(i)
        self.done = self.over() & ~fresh
        return self.sight(), gain * ~fresh, np.zeros(self.n, np.float32), np.zeros(self.n, bool), self.done.copy(), None

    def close(self):
        self.x = None


class Weather(Record):
    """Three of the ten things that are told of the weather, as an eye sees them in the window it looks at; and all ten at the place in the middle, with where that is."""
    joints = 3                                                                                 # east or west, north or south, nearer or farther

    def prepare(self, dice):
        self.shows = np.stack([d.choice(self.x.shape[1], 3, replace=False) for d in self.dice])
        self.lat, self.lon, self.wide = (np.zeros(self.n) for _ in range(3))
        self.grid = (np.arange(CLOSE) + .5) / CLOSE * 2 - 1

    def begin(self, i):
        d = self.dice[i]
        self.t[i], self.lat[i], self.lon[i], self.wide[i] = d.integers(len(self.x) * 2 // 3), d.uniform(15, 105), d.uniform(0, 240), np.exp(d.uniform(np.log(10), np.log(40)))

    def pass_on(self, moves, go):
        self.t += go
        self.lon = (self.lon + moves[:, 0] * self.wide / 8) % 240
        self.lat = np.clip(self.lat + moves[:, 1] * self.wide / 8, 0, 120)
        self.wide = np.clip(self.wide * np.exp(.15 * moves[:, 2]), 8, 50)
        return np.zeros(self.n, np.float32)

    def over(self):
        return self.t >= len(self.x) - 1

    def sight(self):
        rows, cols = (np.floor(c[:, None] + self.wide[:, None] * self.grid).astype(int) for c in (self.lat, self.lon))
        in_, rows, cols = (rows >= 0) & (rows <= 120), np.clip(rows, 0, 120), cols % 240
        see = np.stack([self.x[self.t[i]][self.shows[i][:, None, None], rows[i][None, :, None], cols[i][None, None]] * in_[i][None, :, None] for i in self.rows])
        here = np.stack([self.x[self.t[i], :, min(int(self.lat[i] + .5), 120), int(self.lon[i]) % 240] for i in self.rows]).astype(np.float32)
        turn = self.lon * (np.pi / 120)
        return {"map": see.transpose(0, 2, 3, 1).copy(), "here": np.concatenate([here / 32, np.stack([np.sin(turn), np.cos(turn), self.lat / 60 - 1, np.log(self.wide / 20)], 1)], 1).astype(np.float32)}


class Speech(Record):
    """A room in which one to three people read aloud, each at a place of their own; a head that hears them with two ears, louder where it is turned to and where they are near."""
    joints = 2                                                                                 # turning, walking

    def prepare(self, dice):
        self.voices = int(dice.integers(1, 4))
        self.begins = np.load(self.path + ".begins")[:, 0]
        self.power = np.exp(np.arange(256) * (16 / 255) - 8).astype(np.float32)
        self.shade = np.linspace(.3, 1, self.x.shape[1]).astype(np.float32)                    # high tones cast a sharper shadow
        self.at, self.room = np.zeros((self.n, self.voices), int), np.zeros((self.n, self.voices, 2))
        self.where, self.turn = np.zeros((self.n, 2)), np.zeros(self.n)

    def begin(self, i):
        d = self.dice[i]
        a, r = d.uniform(0, 2 * np.pi, self.voices), d.uniform(1, 3, self.voices)
        self.at[i], self.room[i], self.where[i], self.turn[i] = self.begins[d.integers(len(self.begins), size=self.voices)], np.stack([r * np.cos(a), r * np.sin(a)], 1), 0, d.uniform(0, 2 * np.pi)

    def pass_on(self, moves, go):
        self.at = (self.at + go[:, None]) % len(self.x)
        self.turn = (self.turn + .15 * moves[:, 0]) % (2 * np.pi)
        self.where = np.clip(self.where + (.06 * moves[:, 1])[:, None] * np.stack([np.cos(self.turn), np.sin(self.turn)], 1), -3, 3)
        return np.zeros(self.n, np.float32)

    def over(self):
        return np.zeros(self.n, bool)

    def sight(self):
        way = self.room - self.where[:, None]
        far = np.square(way).sum(-1) + .2
        angle = np.arctan2(way[..., 1], way[..., 0]) - self.turn[:, None]
        voice = self.power[self.x[self.at]]                                                    # (bodies, voices, bands)
        ears = []
        for side in (1, -1):
            open_ = .5 + .5 * np.cos(angle - side * 1.1)
            ears.append((voice * (1 - self.shade + self.shade * open_[..., None] ** 2) / far[..., None]).sum(1))
        return {"ears": np.log(np.concatenate(ears, 1) + 3e-4).astype(np.float32)}


class Robot(Record):
    """A real robot arm at work: what the camera at its wrist and one beside it saw, where its joints, its hand and its grip were."""
    joints, led = 8, True

    def prepare(self, dice):
        told = np.load(self.path + ".told")
        self.told, moves, self.gain, ends = told[:, :14], told[:, 14:22], told[:, 22], np.flatnonzero(told[:, 23])
        self.moves = np.clip(moves / np.maximum(np.quantile(np.abs(moves), .99, 0), .02), -1, 1)     # each joint against the most it was usually moved
        self.last, self.first = ends, np.concatenate([[0], ends[:-1] + 1])
        self.piece, self.did = np.zeros(self.n, int), np.zeros((self.n, 8), np.float32)

    def begin(self, i):
        self.piece[i] = self.dice[i].integers(len(self.last))
        self.t[i] = self.first[self.piece[i]]

    def pass_on(self, moves, go):
        self.did = self.moves[self.t] * go[:, None]
        self.t += go
        return self.gain[self.t].astype(np.float32)

    def over(self):
        return self.t >= self.last[self.piece]

    def sight(self):
        return {"eyes": np.stack([self.x[t] for t in self.t]), "arm": self.told[self.t]}


ENGINES = {"weather": Weather, "speech": Speech, "robot": Robot}


def record(name: str, seeds: list, dice: np.random.Generator) -> Record:
    return ENGINES[name.split("/")[1]](name, seeds, dice)
