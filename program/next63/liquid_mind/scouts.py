"""Scouts go ahead of the mind.

What comes after the farthest point can be tried out at the speed of the engine. A scout has a process of its own. It goes along a way, lives courses of moves from there in real futures that nobody watches, keeps a
map of the places it has seen, each with the moves that lead to it, and goes on from where few have been or where most was gained; or it begins a life of its own and goes always along what brings most. Its courses
are made of what has led there: pieces of the way, the same once more, and hands drawn by chance and held for a while; half of the scouts also try pieces of what has paid in worlds with the same hands. What it
finds is a way like any other: bodies are led along it, and then go on by themselves.

A scout knows nothing of the mind, and the mind learns nothing from what a scout has seen: it learns from the way when it goes along it. What counts as one place is found out in every world by itself.
"""
from __future__ import annotations

import contextlib
import gc
import multiprocessing as mp
import os
import pickle
import shutil
import signal
import tempfile
import time
import zlib

import numpy as np

from .forage import Nose, facts, find
from .forks import Brood
from .worlds import Pack

MANY, LONG = 24, 48                     # courses that are lived from one point, and their moments
STAY, ROUNDS = 4., 4                    # a scout stays so many times as long as it took to come there, and goes on at least so often from what it has just found, before it starts from somewhere else
FINE, NUMBERS = 24, 256                 # the finest a map can see: a picture as FINE x FINE spots, or so many numbers
BENT = 4.                               # how much rather a scout starts from where most was gained than from where least was
PLACES, SAMPLE, LOOKS = 1200, 1024, 64  # places on a map; sights by which it is found out what counts as one place, and how many ways of telling places apart are tried
MOST = 2 ** 22                          # bytes of a map that is kept


def leaves(tree, out: list) -> list:
    """All arrays of a sight."""
    if isinstance(tree, dict):
        for v in tree.values():
            leaves(v, out)
    elif isinstance(tree, (tuple, list)):
        for v in tree:
            leaves(v, out)
    else:
        out.append(np.asarray(tree))
    return out


def fine(sights: list) -> np.ndarray:
    """The finest a map can see of (copies, moments, 1, ...): (copies, moments, spots), bytes of a picture or numbers."""
    big = [x for x in sights if x.ndim >= 5 and np.sort(x.shape[3:])[-2] >= 16]
    if not big:
        return np.concatenate([np.nan_to_num(x.reshape(*x.shape[:2], -1).astype(np.float32)) for x in sights], 2)[..., :NUMBERS]
    x = big[0][:, :, 0]
    x = x * 255. if x.dtype.kind == "f" else x                                                 # shades between 0 and 1
    if x.ndim == 5:                                                                            # layers or colours: one of them will do
        axis = 2 + int(np.argmin(x.shape[2:]))
        x = np.take(x, 1 % x.shape[axis], axis)
    for axis in (2, 3):
        n = x.shape[axis]
        if n > FINE:
            cuts = np.linspace(0, n, FINE + 1).astype(int)
            x = np.add.reduceat(x.astype(np.float32), cuts[:-1], axis) / np.diff(cuts).reshape([-1 if a == axis else 1 for a in range(x.ndim)])
    return np.clip(x, 0, 255).astype(np.uint8).reshape(*x.shape[:2], -1)


class Code:
    """What counts as one place: a coarser picture with fewer shades, or a few of the numbers in few steps. Of many such codes the one is taken that tells about every eighth sight apart, and as evenly as may be."""

    def __init__(self, sample: np.ndarray, d: np.random.Generator):
        best, n, side = -1., len(sample), int(round(sample.shape[1] ** .5))
        picture = sample.dtype == np.uint8 and side * side == sample.shape[1]
        low, high = (0., 0.) if picture else np.quantile(sample, (.01, .99), 0)
        moves = np.flatnonzero(np.asarray(high > low))
        for _ in range(LOOKS):
            if picture:
                how = "picture", side, *(int(d.choice([s for s in (1, 2, 3, 4, 6, 8, 12) if side % s == 0])) for _ in range(2)), int(d.choice([4, 8, 16, 32, 64, 128]))
            elif len(moves):
                some = np.sort(d.choice(moves, min(int(d.integers(1, 5)), len(moves)), False))
                how = "numbers", some, low[some], (high - low)[some] / d.integers(3, 17, len(some))
            else:
                how = "numbers", np.zeros(1, int), np.zeros(1), np.ones(1)
            many = np.unique(self._coarse(sample, how), axis=0, return_counts=True)[1]
            even = -(many / n * np.log(many / n)).sum() / np.log(max(len(many), 2))
            share = 8 * len(many) / n
            good = even * min(share, 1 / share) ** .5
            if good > best:
                best, self.how, self.many = good, how, len(many)

    @staticmethod
    def _coarse(x: np.ndarray, how: tuple) -> np.ndarray:
        if how[0] == "picture":
            _, side, a, b, shades = how
            return (x.reshape(len(x), side // a, a, side // b, b).mean((2, 4)) / shades).astype(np.uint8).reshape(len(x), -1)
        _, some, low, step = how
        return np.clip((x[:, some] - low) / step, -127, 127).astype(np.int8)

    def __call__(self, x: np.ndarray) -> list:
        return [row.tobytes() for row in self._coarse(x, self.how)]


# A way on a map is a chain: what came before, how many moments of that, the moves since then, and how many ticks each of them lasts (None: one). A place has as many moments of a chain as it is long, and thousands
# of places share what came before.
def whole(way: tuple | None, long: int) -> tuple:
    """The first moves of a way from its beginning on, and how many ticks each of them lasts."""
    moves, ticks = [], []
    while way is not None and long > 0:
        before, since, x, n = way
        if long > since:
            moves.append(x[:long - since])
            ticks.append(np.ones(len(moves[-1]), int) if n is None else np.asarray(n[:long - since], int))
        way, long = before, min(long, since)
    return (np.concatenate(moves[::-1]), np.concatenate(ticks[::-1])) if moves else ([], np.zeros(0, int))


def moved(log: np.ndarray) -> np.ndarray:
    """The moves of a way, as an engine takes them."""
    return log.astype(np.float32) / 4 if log.dtype == np.int8 else log.astype(np.int64)


class Map:
    """Every place: the most that was gained in one life on the way to it, how long that way is, the way, how many courses have come by, and what is seen there."""

    def __init__(self, way: dict):
        self.code, self.places, self.vain, self.lived, self.told = None, {}, 0, 0, 0           # vain: how often it went in vain from near the end of the farthest way; told: how much had been lived when the code was made
        self.spent, self.open = [0.] * 3, None                                                 # seconds for each way to begin; and the life from the beginning that was broken off when time was up: a chain, and how long it is
        self.lead(way)

    def lead(self, way: dict):
        """This is the farthest way from now on."""
        log = way["log"]
        self.way, self.far = way, ((None, 0, moved(log), way["ticks"]), len(way["ticks"]))     # as it is kept among the ways; and as a chain

    def enter(self, key: bytes, total: float, long: int, way: tuple, sight: np.ndarray, count: bool = True):
        p = self.places.get(key)
        if p is None:
            self.places[key] = [total, long, way, 1, sight.copy()]
            return
        p[3] += count
        if total > p[0] + 1e-6 + 1e-6 * abs(p[0]) or total == p[0] and long < p[1]:
            p[:3] = total, long, way

    def tell_apart(self, sample: np.ndarray, d: np.random.Generator):
        """Finds out anew what counts as one place."""
        self.code, self.told, old, self.places = Code(sample, d), self.lived, list(self.places.values()), {}
        for key, p in zip(self.code(np.stack([p[4] for p in old])), old) if old else ():
            q = self.places.setdefault(key, p)
            if q is not p:
                seen = p[3] + q[3]
                self.places[key] = q = p if (p[0], -p[1]) > (q[0], -q[1]) else q
                q[3] = seen

    def thin(self, most: int = PLACES):
        """Where there are too many places, those go by which most have come and to which least was gained."""
        if len(self.places) > most:
            gained = np.argsort(np.argsort([p[0] for p in self.places.values()], kind="stable")) / len(self.places)
            keep = set(np.argsort([p[3] * (1.5 - g) for p, g in zip(self.places.values(), gained)], kind="stable")[:most * 3 // 4].tolist())
            self.places = {k: p for i, (k, p) in enumerate(self.places.items()) if i in keep}

    def pack(self) -> bytes:
        """For keeping. What many places share is written down once."""
        while True:
            links, number = [], {}
            for way in [self.far[0]] + [p[2] for p in self.places.values()] + ([self.open[0]] if self.open else []):
                new = []
                while way is not None and id(way) not in number:
                    new.append(way)
                    way = way[0]
                for way in new[::-1]:
                    before, since, x, n = way
                    links.append((number.get(id(before), -1), since, x.astype(np.int16) if x.dtype.kind == "i" else np.rint(4 * x).astype(np.int8), None if n is None else np.asarray(n, np.uint8)))
                    number[id(way)] = len(links) - 1
            rows = [(k, p[0], p[1], number.get(id(p[2]), -1), p[3], p[4]) for k, p in self.places.items()]
            out = zlib.compress(pickle.dumps((self.way, number[id(self.far[0])], self.far[1], self.code, self.vain, self.lived, self.told, links, rows, self.spent, self.open and (number.get(id(self.open[0]), -1), self.open[1])), 4), 3)
            if len(out) < MOST or len(self.places) < 16:
                return out
            self.thin(len(self.places) * 2 // 3)

    @classmethod
    def unpack(cls, kept: bytes) -> "Map":
        way, far, long, code, vain, lived, told, links, rows, *spent = pickle.loads(zlib.decompress(kept))
        self, chains = cls(way), []
        for before, since, x, n in links:
            chains.append((chains[before] if before >= 0 else None, since, x.astype(np.int64) if x.dtype == np.int16 else x.astype(np.float32) / 4, n))
        self.far, self.code, self.vain, self.lived, self.told, (self.spent, on) = (chains[far], long), code, vain, lived, told, spent or (self.spent, None)
        self.open = on and (chains[on[0]] if on[0] >= 0 else None, on[1])
        self.places = {k: [total, n, chains[at] if at >= 0 else None, seen, sight] for k, total, n, at, seen, sight in rows}
        return self


class Scout(Pack):
    """One body in one world, always the same one, that can be anywhere in it."""

    def __init__(self, name: str, seed: int, way: dict | None, kept: Map | None, usual: float = 0., kin: tuple | None = None):
        """way: the farthest one known in this world; usual: what a step usually takes there; kin: moves that have brought something in worlds with the same hands. The map is of no use if that is a way through
        another course of the world."""
        if kept is not None and way is not None and (way["root"], way["seed"]) != (kept.way["root"], kept.way["seed"]):
            if way["best"] > kept.way["best"]:
                kept = None
            else:
                way = None
        first = way or (kept and kept.way)
        super().__init__(name, 1, 1, seed, 24, first and {**first, "early": 1., "ends": True}, usual=usual)
        self.road, self.d, self.new, self.sample, self.path, self.paces, self.seen = None, np.random.default_rng([seed, 7]), True, [], [], [], []
        self.walks = bool(getattr(self.engine, "walks", False))                                # no futures there: every course is really gone, one after the other
        self.fits = bool(self.n == 1 and not self.masks and not self.led and (self.walks or getattr(self.engine, "splits", False) and hasattr(self.engine, "futures")))
        none = {"root": self.root, "seed": self.seeds[0], "players": 1, "body": 0, "log": np.zeros((0, 1) if self.buttons else (0, 1, self.joints), np.int16 if self.buttons else np.int8),
                "ticks": np.zeros(0, np.uint8), "sums": np.zeros(0, np.float32), "best": 0., "over": False, "usual": self.usual}
        self.map = kept or Map(way or none)
        self.fresh = kept is None or way is not None and way["best"] > kept.way["best"]        # whether there is a way whose places are not on the map yet
        if self.fresh and way is not None:
            self.map.lead(way)
        self.kin = kin if kin is None else [moved(log) for log in kin if (log.dtype.kind == "i" and log.dtype != np.int8) == bool(self.buttons) and (int(log.max(initial=0)) < self.fingers if self.buttons else log.shape[1:] == (1, self.joints))]

    def go(self, way: tuple | None, long: int, look: bool = False):
        """To a place, from the beginning of the world."""
        if not self.new:
            self.engine.close()
            self.engine = self._engine()
            self.engine.start()
        self.new, (moves, ticks) = False, whole(way, long)
        self.log, self.beats, self.sums, self.stands, self.path, self.paces, self.seen = [], [], [], [], list(moves), ticks.tolist(), []
        self.total, self.best, self.when, self.over, self.done, self.anew = np.zeros(1), np.zeros(1), np.zeros(1, int), np.zeros(1, bool), np.zeros(1, bool), np.zeros(1, bool)
        for raw, n in zip(moves, ticks.tolist()):
            sight = self._moment(raw, n)[0]
            if look:
                self.seen.append(fine([x[None, None] for x in leaves(sight, [])])[0, 0])

    def courses(self, rest: np.ndarray | None) -> np.ndarray:
        """(MANY, LONG, 1[, joints]). rest: what is left of the course that it has just gone on along: that is one of them, and some others begin like it."""
        d, past = self.d, np.stack(self.path[-256:]) if self.path else self._hands(1)
        o, out, else_ = len(past), [], [] if self.kin is None else [x for x in [moved(self.map.way["log"])] + self.kin if len(x) > 8]
        for k in range(MANY):
            x, t = np.concatenate([past, np.zeros((LONG, *past.shape[1:]), past.dtype)]), 0
            hold, (chance, piece, again) = 2. ** d.integers(0, 6), np.cumsum(d.random(3) * (1, .6 * (len(self.path) > 8 or bool(else_)), .6 * (len(self.path) > 8)))
            if rest is not None and len(rest) and k < MANY // 4:
                t = int(d.integers(0, len(rest) + 1)) if k else len(rest)
                x[o:o + t] = rest[:t]
            while t < LONG:
                u, left = d.random() * again, LONG - t
                if u < chance:                                                                 # a hand by chance, held for a while
                    n = int(min(d.geometric(1 / hold), left))
                    x[o + t:o + t + n] = self._hands(1)
                elif u < piece:                                                                # a piece of the way that has led here, or of what has brought something elsewhere
                    c = else_[d.integers(len(else_))] if else_ and (len(self.path) <= 8 or d.random() < .5) else self.path
                    a = int(d.integers(0, len(c)))
                    c = c[a:a + int(min(d.geometric(1 / 16), left))]
                    n = len(c)
                    x[o + t:o + t + n] = c
                else:                                                                          # the same once more, as whoever walks
                    n, lag = int(min(d.geometric(1 / 24), left)), int(min(d.geometric(1 / 12), o))
                    for i in range(o + t, o + t + n):
                        x[i] = x[i - lag]
                t += n
            x = x[o:]
            if not self.buttons and d.random() < .5:
                x = np.clip(x + (d.random(x.shape) < .2) * d.integers(-2, 3, x.shape) / 4, -1, 1).astype(np.float32)
            out.append(x)
        return np.stack(out)

    def _hands(self, n: int) -> np.ndarray:
        return self.d.integers(0, self.fingers, (n, 1)) if self.buttons else (self.d.integers(0, 9, (n, 1, self.joints)) / 4 - 1).astype(np.float32)

    def _sampled(self, sights: np.ndarray):
        """Now and then it is found out anew what counts as one place."""
        self.sample = (self.sample + [sights[i] for i in self.d.choice(len(sights), min(len(sights), SAMPLE // 4), False)])[-SAMPLE:]
        m = self.map
        if m.code is None and len(self.sample) >= SAMPLE // 2 or m.code is not None and m.lived > 2 * m.told and len(self.sample) >= SAMPLE:
            m.tell_apart(np.stack(self.sample + [p[4] for p in m.places.values()][:SAMPLE]), self.d)

    def _along(self):
        """The places of a way that is known already."""
        m, (chain, long) = self.map, self.map.far
        self.go(chain, long, look=True)
        self.known = [(self.seen[t], float(m.way["sums"][t]), t + 1, chain) for t in range(0, long, 2)]
        self.fresh = False

    def session(self, seconds: float, past: list, family: str, nose: Nose | None = None) -> dict:
        """Goes about for so long. What it has come upon is on the map, and the farthest way with it. past: all starts in this world so far; nose: the law by which it begins and leaves (forage.py), then it stays up to four
        times as long. told: of every start how it began, how long it took, how much was found, and what was known before."""
        m, d, until, starts, before, past, told = self.map, self.d, time.monotonic() + seconds * (1 if nose is None else 4), 0, self.map.way["best"], list(past), []
        self.known, lived = [], m.lived
        if self.fresh and len(m.way["log"]):
            self._along()
        while time.monotonic() < until:
            can = [m.way["best"] > 0, bool(m.places), True]                                    # three ways to begin, each of which gets as much time
            kind = min((k for k in range(3) if can[k]), key=lambda k: (m.spent[k], -k))
            if nose is not None:
                kind, worth = nose.how(past, can[0], family, can, d)
                if told and not worth:                                                         # elsewhere a scout finds more in the same time
                    break
            last, before_it = until if nose is None else min(until, time.monotonic() + seconds), facts(past, can[0])[kind]
            if kind == 0:                                                                      # from the farthest way, some moments before its end: by a law that knows no scale, and the oftener in vain, the earlier
                way, long = m.far
                long = int(max(0, long - 4 * 2 ** min(m.vain / 4, 12) / (1 - d.random())))
            elif kind == 1:                                                                    # from where few have come by, and rather from where much has been gained
                places = list(m.places.values())
                much = np.array([p[0] for p in places])
                w = np.array([p[3] ** -.5 for p in places]) * np.exp(BENT * (much - much.min()) / max(np.ptp(much), 1e-9))
                p = places[d.choice(len(places), p=w / w.sum())]
                way, long = p[2], p[1]
                p[3] += MANY
            else:                                                                              # and one whole life from its beginning, always along what brings most: where every step brings something, nothing does more
                way, long = m.open or (None, 0)
            began, far = time.monotonic(), m.way["best"]
            self.go(way, long)
            starts += 1
            stays = last if kind == 2 and not self.walks else min(last, time.monotonic() * (1 + STAY) - STAY * began)
            end = self._walk(way, stays, last) if self.walks else self._go_on(way, stays, last, kind == 2)
            if kind == 2:
                m.open = None if self.done[0] or self.walks else (end, len(self.path))
            m.spent[kind] += time.monotonic() - began
            past.append((kind, round(time.monotonic() - began, 2), find(far, m.way["best"])))
            told.append((*past[-1], np.round(before_it, 4).tolist()))
            if kind == 0:
                m.vain = 0 if m.way["best"] > far else m.vain + 1
        m.thin()
        return {"lived": m.lived - lived, "starts": starts, "places": len(m.places), "gained": m.way["best"] - before, "told": told}

    def _walk(self, way: tuple | None, stays: float, until: float) -> tuple:
        """Where the world cannot be split: one course after the other, wherever they lead."""
        m, i = self.map, 0
        while not self.done[0] and time.monotonic() < (stays if i >= ROUNDS * 4 else until):
            if i % MANY == 0:
                courses = self.courses(None)
            x, stood, i, met = courses[i % MANY], len(self.path), i + 1, []
            for t in range(LONG):
                sight = self._moment(x[t], 1)[0]
                self.path.append(x[t])
                self.paces.append(1)
                if self.done[0]:                                                               # the last sight of a life may be that of the next one
                    break
                met.append((fine([s[None, None] for s in leaves(sight, [])])[0, 0], float(self.total[0]), stood + t + 1))
            m.lived, chain = m.lived + LONG, (way, stood, x, None)
            if met:
                self._met([(*s, chain) for s in met])
            way = chain
            if self.best[0] > m.way["best"] + 1e-3 * abs(m.way["best"]):
                self._write_down(way)
        return way

    def _met(self, met: list):
        """What the scout has really gone through comes on the map: sight, what had been gained, how long the way was, and the way."""
        m = self.map
        self._sampled(np.stack([s[0] for s in met]))
        for key, (sight, sum_, long, chain) in zip(m.code(np.stack([s[0] for s in met])), met) if m.code is not None else ():
            m.enter(key, sum_, long, chain, sight)

    def _go_on(self, way: tuple | None, stays: float, until: float, greedy: bool = False) -> tuple:
        """Where it can: many courses at once, and on along one of them. Gives back the way to where it has come."""
        m, d, rest, i = self.map, self.d, None, 0
        while not self.done[0] and time.monotonic() < (stays if i >= ROUNDS else until):
            i += 1
            x, stood = self.courses(rest), len(self.path)
            gain, _, over, _, shown = self.engine.futures(x, np.ones(LONG, int))
            shown = leaves(shown, [])
            seen = all(s.shape[1] >= LONG for s in shown)                                      # sights that are too large are not kept for every moment
            sights = fine(shown) if seen else None
            m.lived += MANY * LONG
            gain, over = np.nan_to_num(np.asarray(gain, np.float32), posinf=0., neginf=0.).reshape(MANY, LONG), np.asarray(over).reshape(MANY, LONG)
            dead, end = over.any(1), np.where(over.any(1), over.argmax(1) + 1, LONG)
            total, lives = self.total[0] + np.cumsum(gain - self.usual, 1), np.arange(LONG) < end[:, None]
            if seen:
                self._sampled(sights.reshape(MANY * LONG, -1)[lives.reshape(-1)])
            if m.code is not None and self.known:
                for key, (sight, sum_, t, chain) in zip(m.code(np.stack([k[0] for k in self.known])), self.known):
                    m.enter(key, sum_, t, chain, sight)
                self.known = []
            rare = np.where(np.arange(LONG) < (end - 8 * dead)[:, None], 1., 0.)
            if m.code is not None and seen:
                keys = m.code(sights.reshape(MANY * LONG, -1))
                for k in range(MANY):
                    mine, chain, met = keys[k * LONG:(k + 1) * LONG], (way, stood, x[k], None), set()
                    for t in range(int(end[k]) - int(dead[k])):                                # the last sight of a life may be that of the next one
                        if t == 0 or mine[t] != mine[t - 1] or t + 1 == LONG or mine[t + 1] != mine[t] and total[k, t] > total[k, t - 1]:
                            if mine[t] not in met:
                                m.enter(mine[t], float(total[k, t]), stood + t + 1, chain, sights[k, t])
                                met.add(mine[t])
                            elif total[k, t] > m.places[mine[t]][0]:
                                m.enter(mine[t], float(total[k, t]), stood + t + 1, chain, sights[k, t], False)
                rare *= np.array([m.places[q][3] if q in m.places else 1e9 for q in keys]).reshape(MANY, LONG) ** -1.
            top, at = np.where(lives, total, -np.inf).max(1), np.where(lives, total, -np.inf).argmax(1) + 1
            k = int((top + 1e-9 * d.random(MANY)).argmax())
            if top[k] > m.way["best"] + 1e-3 * abs(m.way["best"]) and top[k] > 0:              # farther than ever
                n = int(at[k])
            elif top[k] > self.total[0] + 1e-6 and (greedy or d.random() < .7):
                n = int(min(at[k], max(1, end[k] // 2 if dead[k] else LONG // 2)))
            elif greedy and np.ptp(total[~dead, -1]) > 1e-6 if (~dead).sum() > 1 else False:   # every step takes something: along what takes least
                k, n = int(np.where(dead, -np.inf, total[:, -1]).argmax()), LONG // 2
            else:                                                                              # to where fewest have come by
                k, n = divmod(int((rare * (1 + .1 * d.random(rare.shape))).argmax()), LONG)
                n += 1
            way, rest, met = (way, stood, x[k], None), x[k, n:], []
            for t in range(n):
                sight = self._moment(x[k, t], 1)[0]
                self.path.append(x[k, t])
                self.paces.append(1)
                if self.done[0]:
                    break
                if not seen:
                    met.append((fine([s[None, None] for s in leaves(sight, [])])[0, 0], float(self.total[0]), stood + t + 1, way))
            if met:                                                                            # there only what the scout has really gone through is on the map
                self._met(met)
            if self.best[0] > m.way["best"] + 1e-3 * abs(m.way["best"]):
                self._write_down(way)
        return way

    def _write_down(self, way: tuple):
        """Nobody has gained more here in one life."""
        end = int(self.when[0])
        log = np.stack(self.path[:end])
        self.map.far, self.map.way = (way, end), {"root": self.root, "seed": self.seeds[0], "players": 1, "body": 0, "log": log.astype(np.int16) if self.buttons else np.rint(4 * log).astype(np.int8), "ticks": np.array(self.paces[:end], np.uint8),
                        "sums": np.array([s[0] for s in self.sums[:end]], np.float32), "best": float(self.best[0]), "over": bool(self.over[0]), "usual": self.usual}


def scout(pipe, nice: int, place: str):
    """The process of a scout: one world after another, as it is told. place: where engines may drop files."""
    os.setsid()
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    os.nice(nice)
    with contextlib.suppress(OSError), open("/proc/self/oom_score_adj", "w") as f:             # should memory run out, a scout is missed least
        f.write("700")
    os.chdir(place)
    Brood.here = Brood()
    try:
        while (job := pipe.recv()) is not None:
            name, seed, way, usual, kept, seconds, kin, *more = job
            body, answer, came = None, {"name": name, "fits": True}, time.monotonic()
            try:
                body = Scout(name, seed, way, Map.unpack(kept) if kept else None, usual, kin)
                if body.fits:
                    was = body.map.way["best"]
                    answer.update(body.session(seconds, *more))
                    answer.update(way=body.map.way if body.map.way["best"] > was else None, map=body.map.pack())
                answer["fits"] = body.fits
            except Exception as e:                                                             # noqa: BLE001 - told to the mind; the next world is another one
                answer["why"] = repr(e)[:300]
            try:
                if body is not None:
                    body.close()
            except Exception:                                                                  # noqa: BLE001, S110 - what is left of it goes with this process
                pass
            body, answer["took"] = None, time.monotonic() - came
            gc.collect()
            pipe.send(answer)
    except (EOFError, OSError):                                                                # the mind is gone
        pass
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    os.killpg(0, signal.SIGTERM)


class Scouts:
    """The mind's side of them. Nobody ever waits for a scout."""

    def __init__(self, many: int, nice: int = 10):
        self.context, self.nice = mp.get_context("spawn"), nice
        self.jobs, self.pipes, self.places, self.out = [None] * many, [None] * many, [None] * many, [None] * many    # out: where each of them is, and until when it should be back
        for i in range(many):
            self._hire(i)

    def _hire(self, i: int):
        self.pipes[i], theirs = self.context.Pipe()
        self.places[i], self.out[i] = tempfile.mkdtemp(prefix="liquid_mind_"), None
        self.jobs[i] = self.context.Process(target=scout, args=(theirs, self.nice, self.places[i]), daemon=True)
        self.jobs[i].start()
        theirs.close()

    def _sweep(self, i: int):
        try:
            os.killpg(self.jobs[i].pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        if self.jobs[i].is_alive():
            self.jobs[i].kill()
        self.jobs[i].join(5)
        self.pipes[i].close()
        shutil.rmtree(self.places[i], ignore_errors=True)

    def idle(self) -> bool:
        return any(o is None for o in self.out)

    def send(self, name: str, seed: int, way: dict | None, usual: float, kept: bytes | None, seconds: float, kin: tuple | None = None, *more):
        i = self.out.index(None)
        self.out[i] = name, time.monotonic() + 4 * seconds + 300
        try:
            self.pipes[i].send((name, seed, way, usual, kept, seconds, kin, *more))
        except OSError:
            pass                                                                               # heard will find out

    def heard(self) -> list:
        """What those that are back have to tell; one that has died over a world, or does not come back from it, is replaced."""
        told = []
        for i, o in enumerate(self.out):
            if o is None:
                continue
            try:
                if self.pipes[i].poll(0):
                    told.append(self.pipes[i].recv())
                    self.out[i] = None
                elif not self.jobs[i].is_alive() or time.monotonic() > o[1]:
                    raise EOFError
            except (EOFError, OSError):
                told.append({"name": o[0], "fits": True, "died": True})
                self._sweep(i)
                self._hire(i)
        return told

    def end(self):
        for i in range(len(self.jobs)):
            self._sweep(i)
