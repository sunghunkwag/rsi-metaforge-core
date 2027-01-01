"""Worlds in one common form.

A pack is one engine with a few bodies in it. Whatever the world is, a body gets the same kind of moment: up to K pieces of its sight (those that changed most since it last read them), the time
that has passed, what it gained and what it cost, whether its world ended, and which fingers it can use now. And it gives back the same kind of move. Adapters convert formats and nothing else: no
rule tables, no shaped rewards, no settings per world. Every visit is wired anew, and nobody tells the mind how.

The engine side of a pack is a function of its name, its seed and the moves it was given, so its place is saved as exactly that and found again by making the same moves. In the same way bodies are led
again to where one of them has been before (see ways.py). While they live, worlds are split and brought together by forks.py.
"""
from __future__ import annotations

import glob
import os
import re
import shutil
import tempfile
import time

import numpy as np

from .craft import FRESH, KEEPS, MOST, SPAN, Guide
from .forks import Broken, Split, flat
from .living import Cells, cells
from .machines import Terminal, machines
from .music import Room, rooms
from .plants import Plant, plants
from .records import record, records

EDGE = 8                                # a piece is a little sheet of EDGE x EDGE cells with three layers, whatever it is cut from
PIECE = EDGE * EDGE * 3
FIELD = 12                              # a picture fills at most FIELD x FIELD pieces
WHERE = 20                              # numbers that say where a piece lies
FINGERS = 128                           # fingers a body can choose from in one moment
TURNS = 320                             # and the most joints a body may have; those not under the fingers stay as they are
WHOLE, WHOLES = 48, 2                   # so many numbers a picture, a board or a page of signs gives as a whole; and so many of them are taken in like that
AGAIN = 16                              # no sooner than so many moments after it has come there does a pack go back once more to where it has been farthest
SPARE = .5                              # seconds a hand that is tried out may take for all the copies that are still one

OWNER = None                            # the process whose pack an engine belongs to, where that is not this one

LEFT_OUT = {"toy_text", "classic_control", "gymnax", "minigrid", "xminigrid", "marlgrid", "mpe2", "mo_gymnasium", "jumanji", "box2d"}
# Within the other families: poles, pendulums, point masses and what is at toy level; twins of a name; worlds that need a file from elsewhere or a sight that another entry shows already.
SKIP = re.compile(r"(?i)cartpole|pendulum|acrobot|pointmass|lqr|safetypoint|ballincup|tictactoe|rps|kuhn|2048|connectfour|connect_four|switch_riddle|coin_game|storm|jaxnav|tracking-flat|no-state|"
                  r"mjlab-cartpole|vizdoomcustom|autoreset|symbolic|basicaudio|basicnotifications|simplerbasic|debug|random-road|lane-keeping|lanekeeping|vision|^mo-|pointmaze")
ALIAS = re.compile(r"^(MuJoCoPlayground/|MyoSuite/|PettingZoo/|Craftax/|JaxMARL/MPE|dm_control/|Crafter/)|^(Highway|Exit|Intersection|IntersectionMultiAgent|Merge|MergeGeneric|Racetrack|RacetrackLarge|"
                   r"RacetrackOval|Roundabout|RoundaboutGeneric|UTurn|Parking|ParkingActionRepeat|ParkingParked|TwoWay|HighwayFast|RandomRoad|LaneKeeping)-v|Gymnasium-v")


def unmet(path: str = "") -> list:
    """Family and name of the worlds that are kept from the life for good, so that it can be read what a new world costs (see unmet.py)."""
    with open(path or os.path.join(os.path.dirname(os.path.abspath(__file__)), "unmet.txt")) as f:
        return [tuple(x.split()) for x in f if x.strip() and not x.startswith("#")]


def catalog() -> dict:
    """Family -> names of all worlds the mind may be put into."""
    import envpool
    from envpool.registration import registry
    out, kept = {}, {name for _, name in unmet()}
    for name in envpool.list_all_envs():
        module = str(registry.specs[name][0]).replace("envpool.", "")
        if module.split(".")[0] in LEFT_OUT or SKIP.search(name) or ALIAS.search(name) or name in kept:
            continue
        out.setdefault(module.split(".")[-1], []).append(name)
    try:
        import nle  # noqa: F401
        out["nethack"] = [f"NetHack{x}-v0{y}" for x in ("Score", "Scout", "Gold", "Staircase", "Eat", "Oracle") for y in ("", ":keyboard")]
    except ImportError:
        pass
    return {**{k: sorted(v) for k, v in sorted(out.items())}, **beyond()}


def beyond() -> dict:
    """The same for what is no game, as far as it is there by now: records of the real world, machines, plants, living things, and instruments."""
    return {**records(), **machines(), **plants(), **cells(), **rooms()}


# ------------------------------------------------------------------------------------------------------------------------------------------------------------- from any sight to pieces


def where_code(n_rows: int, n_cols: int, sheet: int) -> np.ndarray:
    """Where the pieces of a sheet lie: waves over both directions, and which sheet it is."""
    y, x = np.meshgrid((np.arange(n_rows) + .5) / max(n_rows, 1), (np.arange(n_cols) + .5) / max(n_cols, 1), indexing="ij")
    parts = [f(np.pi * 2 ** k * a.ravel()) for a in (x, y) for k in range(4) for f in (np.sin, np.cos)]
    mark = np.random.default_rng(77 + sheet).choice([-1.0, 1.0], 4)
    return np.concatenate([np.stack(parts, 1), np.tile(mark, (n_rows * n_cols, 1))], 1).astype(np.float32)


class Picture:
    """uint8 or 0..1 pictures: turned, mirrored, rescaled and recoloured per body, then cut into patches."""

    def __init__(self, shape, last: bool, dice: list, sheet: int):
        self.last = last
        h, w, c = (shape if last else (shape[1], shape[2], shape[0]))
        self.halve = (2 if h > 144 else 1, 2 if w > 144 else 1)
        h, w = h // self.halve[0], w // self.halve[1]
        self.h, self.w, self.c, self.maps, self.mix, self.off = h, w, c, [], [], []
        size = FIELD * EDGE
        for d in dice:
            zoom = int(d.integers(FIELD * 2 // 3, FIELD + 1)) * EDGE                          # how large the picture is drawn
            flip_y, flip_x, turn = d.random() < .5, d.random() < .5, int(d.integers(4))
            ys, xs = np.meshgrid(np.arange(size), np.arange(size), indexing="ij")
            for _ in range(turn):
                ys, xs = xs, size - 1 - ys
            top = left = (size - zoom) // 2
            sy, sx = np.floor((ys - top + .5) * h / zoom).astype(int), np.floor((xs - left + .5) * w / zoom).astype(int)
            inside = (sy >= 0) & (sy < h) & (sx >= 0) & (sx < w)
            sy, sx = (h - 1 - sy if flip_y else sy), (w - 1 - sx if flip_x else sx)
            flat = np.where(inside, sy * w + sx, h * w)                                       # one more place for "outside"
            self.maps.append(flat.reshape(FIELD, EDGE, FIELD, EDGE).transpose(0, 2, 1, 3).reshape(FIELD * FIELD, EDGE * EDGE))
            if c == 1:
                mix = d.uniform(-1, 1, (3, 1))
                mix = np.sign(mix) * (.4 + .6 * np.abs(mix))
            else:
                a, _ = np.linalg.qr(d.normal(size=(max(c, 3), max(c, 3))))
                mix = (.7 * np.eye(max(c, 3))[d.permutation(max(c, 3))] * d.choice([-1., 1.], (max(c, 3), 1)) + .5 * a)[:3, :c]
            low = np.minimum(mix, 0).sum(1) * 255
            high = np.maximum(mix, 0).sum(1) * 255
            gain = 255 / np.maximum(high - low, 1)
            self.mix.append(mix * gain[:, None])
            self.off.append(-low * gain)
        self.maps, self.mix = np.stack(self.maps), np.stack(self.mix).astype(np.float32).transpose(0, 2, 1)
        self.off = np.stack(self.off).astype(np.float32)[:, None]
        self.n = FIELD * FIELD
        self.where = where_code(FIELD, FIELD, sheet)

    def raw(self, x: np.ndarray, rows) -> np.ndarray:
        """The picture as every body has it before its eye, colours still those of the engine: four bytes for every point."""
        if x.dtype != np.uint8:
            x = (np.clip(x, 0, 1) * 255).astype(np.uint8)
        hy, hx = self.halve
        if hy > 1 or hx > 1:
            y = x if self.last else x.transpose(0, 2, 3, 1)
            y = y[:, :self.h * hy, :self.w * hx]
            x = np.maximum.reduce([y[:, i::hy, j::hx] for i in range(hy) for j in range(hx)])                 # small bright things stay
        b = len(x)
        full = np.zeros((b, self.h * self.w + 1, 4), np.uint8)
        for k in range(self.c):
            full[:, :-1, k] = (x[..., k] if self.last or hy > 1 or hx > 1 else x[:, k]).reshape(b, -1)
        full = full.view(np.uint32)[..., 0]
        return np.stack([full[i][self.maps[i]] for i in range(b)]).view(np.uint8).reshape(b, self.n, -1)

    def show(self, raw: np.ndarray, row: np.ndarray, which) -> np.ndarray:
        """Pieces out of what `raw` gave, one row for each, for the bodies `row`: in this visit's own colours."""
        x = raw.reshape(len(raw), EDGE * EDGE, 4)[..., :self.c].astype(np.float32)
        return np.clip(np.matmul(x, self.mix[row]) + self.off[row], 0, 255).astype(np.uint8).reshape(len(raw), PIECE)


class Planes:
    """Boards whose cells carry many small marks: cells are mirrored and turned, marks shuffled; a piece is eight cells with twenty-four marks each."""

    def __init__(self, shape, last: bool, dice: list, sheet: int, top: float):
        self.last, self.top = last, top
        h, w, c = shape if last else (shape[1], shape[2], shape[0])
        self.cells, self.wide, self.c = h * w, w, c
        self.rows = -(-self.cells // EDGE)
        self.chunks = -(-c // (3 * EDGE))
        self.order = []
        for d in dice:
            grid = np.arange(h * w).reshape(h, w)
            if d.random() < .5:
                grid = grid[::-1]
            if d.random() < .5:
                grid = grid[:, ::-1]
            grid = np.rot90(grid, int(d.integers(4)))
            pad = np.full(self.rows * EDGE - self.cells, self.cells)
            marks = np.concatenate([d.permutation(c), np.full(self.chunks * 3 * EDGE - c, c)])
            self.order.append((np.concatenate([grid.reshape(-1), pad]), marks))
        self.n = self.rows * self.chunks
        self.where = where_code(self.rows, self.chunks, sheet)

    def raw(self, x: np.ndarray, rows) -> np.ndarray:
        b = len(x)
        x = x if self.last else x.transpose(0, 2, 3, 1)
        x = x.reshape(b, self.cells, self.c)
        x = x.astype(np.uint8) * 255 if x.dtype == bool else np.clip(x.astype(np.float32) * (255 / self.top), 0, 255).astype(np.uint8)
        x = np.pad(x, ((0, 0), (0, 1), (0, 1)))
        out = np.stack([x[i][self.order[i][0]][:, self.order[i][1]] for i in range(b)])
        return out.reshape(b, self.rows, EDGE, self.chunks, 3 * EDGE).transpose(0, 1, 3, 2, 4).reshape(b, self.n, PIECE)

    def show(self, raw, row, which):
        return raw


class Readings:
    """Numbers of any unit: shuffled, turned over and rescaled per body; then each is shown against its own past in this visit, as a small gauge."""

    MARKS = np.linspace(-2.2, 2.2, 16, dtype=np.float32)
    SWAY = np.linspace(-2.0, 2.0, 8, dtype=np.float32)

    def __init__(self, count: int, dice: list, sheet: int):
        self.count = count
        self.order = np.stack([d.permutation(count) for d in dice])
        self.unit = np.stack([d.choice([-1., 1.], count) * np.exp(d.uniform(-2.3, 2.3, count)) for d in dice]).astype(np.float32)
        b = len(dice)
        self.mean, self.var, self.seen = np.zeros((b, count), np.float32), np.zeros((b, count), np.float32), np.zeros((b, 1), np.float32)
        self.last, self.sway, self.prior = np.zeros((b, count), np.float32), np.zeros((b, count), np.float32), np.zeros((b, count), np.float32)
        self.n = -(-count // EDGE)
        self.where = where_code(1, self.n, sheet)

    def units(self, x: np.ndarray) -> np.ndarray:
        """In the units of this visit, (.., bodies, count)."""
        return np.nan_to_num(np.take_along_axis(x.astype(np.float32), np.broadcast_to(self.order, x.shape), -1), nan=0., posinf=1e6, neginf=-1e6).clip(-1e12, 1e12) * self.unit

    def raw(self, x: np.ndarray, rows) -> np.ndarray:
        x = self.units(x)
        n = self.seen = self.seen + 1
        rate = np.maximum(1 / n, .003)                                                         # the visit's own mean and spread, slowly forgetting
        off = x - self.mean
        self.mean = self.mean + rate * off
        self.var = (1 - rate) * (self.var + rate * off * off)
        step = np.where(n > 1, x - self.last, 0)
        self.sway, self.prior, self.last = (1 - rate) * self.sway + rate * step * step, np.where(n > 1, self.last, x), x
        return self.gauge(x, step)

    def peek(self, x: np.ndarray, before: np.ndarray) -> np.ndarray:
        """What a sight would show of which only the end was seen: the past of this visit stays what it is. before: the sight before it."""
        x = self.units(x)
        return self.gauge(x, x - self.units(before))

    def gauge(self, x: np.ndarray, step: np.ndarray) -> np.ndarray:
        """Where every number stands in its own past, and how far it has just moved."""
        tiny = 1e-5 * (1 + np.abs(self.mean))
        z, s = (x - self.mean) / (np.sqrt(self.var) + tiny), step / (np.sqrt(self.sway) + tiny)
        show = np.concatenate([z[..., None] - self.MARKS, s[..., None] - self.SWAY], -1)
        show = (255 / (1 + np.exp(np.clip(-4 * show, -30, 30)))).astype(np.uint8)
        b, pad = len(x), self.n * EDGE - self.count
        if pad:
            show = np.concatenate([show, np.zeros((b, pad, 24), np.uint8)], 1)
        return show.reshape(b, self.n, EDGE, 3, EDGE).transpose(0, 1, 2, 4, 3).reshape(b, self.n, PIECE)

    def show(self, raw, row, which):
        return raw

    def follow(self, rows):
        """Every body has from now on the past of another one."""
        for k in ("mean", "var", "seen", "last", "sway", "prior"):
            setattr(self, k, getattr(self, k, self.last)[rows])

    def course(self, x: np.ndarray) -> np.ndarray:
        """What many sights would show one after the other, beginning with the last two there were: (futures, moments, bodies, count) -> (futures, 2 + moments, bodies, n, EDGE), for every row of a piece how bright it is,
        as grasp.numbers reads it off, in steps of a byte. The past of this visit stays what it is."""
        x = np.nan_to_num(np.take_along_axis(x.astype(np.float32), self.order[None, None], -1), nan=0., posinf=1e6, neginf=-1e6) * self.unit
        x = np.concatenate([np.broadcast_to(np.stack([getattr(self, "prior", self.last), self.last]), (len(x), 2, *self.last.shape)), x], 1)
        z = (x - self.mean) / (np.sqrt(self.var) + 1e-5 * (1 + np.abs(self.mean)))
        shows = (255 / (1 + np.exp(np.clip(-4 * (z[..., None] - self.MARKS), -30, 30)))).astype(np.uint8).sum(-1, dtype=np.uint16)
        return np.pad(shows, ((0, 0), (0, 0), (0, 0), (0, self.n * EDGE - self.count))).reshape(*shows.shape[:-1], self.n, EDGE)


class Symbols:
    """A sheet of bytes: the bits of eight neighbouring symbols, of their colours, and where the cursor stands. In every second visit the alphabet is another one."""

    BITS = np.unpackbits(np.arange(256, dtype=np.uint8)[:, None], axis=1) * 255

    def __init__(self, shape, dice: list, sheet: int):
        self.h, self.w = shape
        self.cols = -(-self.w // EDGE)
        new = [d.random() < .5 for d in dice]
        self.table = np.stack([np.concatenate([[0], 1 + d.permutation(255)]) if x else np.arange(256) for d, x in zip(dice, new)]).astype(np.uint8)
        self.tint = np.stack([d.permutation(16) if x else np.arange(16) for d, x in zip(dice, new)]).astype(np.uint8)
        self.n = self.h * self.cols
        self.where = where_code(self.h, self.cols, sheet)

    def raw(self, x, rows) -> np.ndarray:
        chars, colours, cursor = x
        b = len(chars)
        blank = (chars == 32) | (chars == 0)
        cells = np.zeros((b, self.h, self.cols * EDGE, 3), np.uint8)
        cells[:, :, :self.w, 0], cells[:, :, :self.w, 1] = np.where(blank, 0, chars), np.where(blank, 0, colours & 15)
        cells[np.arange(b), np.clip(cursor[:, 0], 0, self.h - 1), np.clip(cursor[:, 1], 0, self.w - 1), 2] = 255
        return cells.reshape(b, self.n, 3 * EDGE)

    def show(self, raw: np.ndarray, row: np.ndarray, which) -> np.ndarray:
        x = raw.reshape(len(raw), EDGE, 3)
        chars, colours = self.table[row[:, None], x[..., 0]], np.where(x[..., 0] > 0, self.tint[row[:, None], x[..., 1]], 0)
        return np.stack([self.BITS[chars], self.BITS[colours], x[..., 2:].repeat(8, -1)], -1).reshape(len(raw), PIECE)


def _smooth(rows: int, cols: int) -> np.ndarray:
    """Fifteen functions of the place on a sheet that change little from one point to the next, (15, rows, cols): the same everywhere; growing downwards, or across; their squares and their product; and nine wide hills."""
    parts = []
    for n in (rows, cols):
        u = np.linspace(-1, 1, n) if n > 1 else np.zeros(1)
        parts.append([np.ones(n), u, u * u, *(np.exp(-((u - m) / .4) ** 2) for m in (-2 / 3, 0., 2 / 3))])
    down, across = parts
    return np.stack([np.outer(down[i], across[j]) for i, j in [(0, 0), (1, 0), (0, 1), (2, 0), (0, 2), (1, 1)] + [(i, j) for i in (3, 4, 5) for j in (3, 4, 5)]]).astype(np.float32)


class Whole:
    """What no piece shows by itself: the whole of a picture, a board or a page of signs. A small thing that is moved leaves one piece and comes into another, and no row of any piece tells that it is still the same. But
    how much of a colour there is in the whole picture, weighed by where it lies, slides along with it. So each of three colours is summed up fifteen times, each time weighed by another smooth function of the place, in steps
    of a byte. What else moves in the picture moves these sums as well; which of them answer to the hand is told by hands that were tried out from the same moment on (see Grasp.tried)."""

    PLAN = _smooth(FIELD * EDGE, FIELD * EDGE).reshape(-1, FIELD, EDGE, FIELD, EDGE).transpose(0, 1, 3, 2, 4).reshape(15, -1)    # of a picture, point by point as its pieces hold them

    def __init__(self, sheets: list, bodies: int):
        self.of, self.plans = [i for i, (_, sheet) in enumerate(sheets) if not isinstance(sheet, Readings)][:WHOLES], {}
        self.last = np.zeros((bodies, WHOLES * WHOLE), np.float32)
        for i in self.of:
            sheet = sheets[i][1]
            if isinstance(sheet, Symbols):
                self.plans[i] = _smooth(sheet.h, sheet.cols * EDGE).reshape(15, -1)
            elif isinstance(sheet, Planes):                                                    # the marks of a board are laid upon three colours, each of them by a sign of its own
                wide = getattr(sheet, "wide", max(1, round(sheet.cells ** .5)))                # one from before that was kept is taken for a square one
                self.plans[i] = np.pad(_smooth(-(-sheet.cells // wide), wide).reshape(15, -1)[:, :sheet.cells], ((0, 0), (0, 1))), np.pad(np.random.default_rng(5).choice([-1., 1.], (sheet.c, 3)), ((0, 1), (0, 0))).astype(np.float32)

    def sums(self, sheets: list, i: int, raw: np.ndarray) -> np.ndarray:
        """raw: a sheet as it lies before every body, at many times, (.., bodies, pieces, bytes). (.., bodies, WHOLE)"""
        sheet, lead, bodies = sheets[i][1], raw.shape[:-2], raw.shape[-3]
        if isinstance(sheet, Picture):
            x = (self.PLAN @ raw.reshape(*lead, -1, 4)[..., :sheet.c].astype(np.float32)) @ sheet.mix[:bodies]
        elif isinstance(sheet, Symbols):
            x = self.plans[i] @ (raw.reshape(*lead, -1, 3) * np.array([1, 16, 1], np.float32)).clip(0, 255)
        else:
            plan, marks = self.plans[i]
            cells = raw.reshape(*lead, sheet.rows, sheet.chunks, EDGE, 3 * EDGE).swapaxes(-3, -2).reshape(*lead, sheet.rows * EDGE, -1).astype(np.float32)
            x = np.stack([plan[:, sheet.order[b][0]] @ (cells[..., b, :, :] @ marks[sheet.order[b][1]]) for b in range(bodies)], -3)
        return np.pad(np.rint(x).swapaxes(-1, -2).reshape(*lead, -1), [(0, 0)] * len(lead) + [(0, WHOLE - 45)])

    def see(self, sheets: list, raws: list, late: np.ndarray) -> np.ndarray:
        """The present sight; late: whose sight has not come, so that what was there before is still there."""
        now = np.zeros_like(self.last)
        for k, i in enumerate(self.of):
            now[:, k * WHOLE:(k + 1) * WHOLE] = self.sums(sheets, i, raws[i])
        now[late] = self.last[late]
        self.last = now
        return now


class Glance:
    """Up to chapter 3400 a sight as a whole was told in other numbers; a pack that was kept then brings them along, and nothing of it is needed any more."""


def sheets_for(sight, dice: list) -> list:
    """Looks once at a sight and says how each part of it is to be cut: [(path, sheet)]."""
    parts, loose = [], []

    def walk(x, path):
        if isinstance(x, dict):
            for k, v in x.items():
                walk(v, path + (k,))
            return
        if isinstance(x, tuple):
            parts.append((path, Symbols(x[0].shape[1:], dice, len(parts))))
            return
        shape = x.shape[1:]
        while len(shape) > 3 and shape[0] == 1:
            shape = shape[1:]
        if len(shape) == 3:
            small = x.dtype == np.uint8 or (x.dtype.kind == "f" and x.min() >= 0 and x.max() <= 1)
            for last in (True, False):
                h, w, c = shape if last else (shape[1], shape[2], shape[0])
                if small and min(h, w) >= 32 and c <= 4:
                    parts.append((path, Picture(shape, last, dice, len(parts))))
                    return
            if x.dtype.kind in "biu" or x.min() >= 0:
                last = not (shape[0] < shape[1] and shape[0] < shape[2])
                parts.append((path, Planes(shape, last, dice, len(parts), 1. if x.dtype == bool else float(max(1, min(8, x.max()))))))
                return
        count = int(np.prod(shape)) if shape else 1
        if count:
            loose.append((path, count))
    walk(sight, ())
    if loose:
        parts.append((tuple(p for p, _ in loose), Readings(sum(c for _, c in loose), dice, len(parts))))
    return parts


def reach(x, path):
    for k in path:
        x = x[k]
    return x


# ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- engines


def other_physics(name: str, dice: np.random.Generator, laws: int = 0) -> dict:
    """Every visit has laws of its own, as far as the engine allows it: another gravity, other masses, another friction, another pace, and whatever else its numbers say. What to turn is told by the names of the
    numbers, never by the world. laws: 0 for worlds from before, which are made as they were made then."""
    import envpool
    from envpool.registration import registry
    config = envpool.make_spec(name).config
    has = config._asdict() if hasattr(config, "_asdict") else {}
    out, trash = {}, None
    if isinstance(has.get("frame_skip"), int) and has["frame_skip"] > 1 and dice.random() < .5:
        out["frame_skip"] = int(np.clip(round(has["frame_skip"] * np.exp(dice.uniform(-.7, .5))), 1, 2 * has["frame_skip"]))
    if laws:
        for k in sorted(has):
            v = has[k]
            if isinstance(v, bool) or not isinstance(v, (int, float)) or dice.random() < .3:
                continue
            if k in PLAYS:
                out[k] = int(dice.integers(PLAYS[k]))
            elif TURNED.fullmatch(k) and v > 0:
                v = v * np.exp(dice.uniform(-.7, .7))
                out[k] = max(1, int(round(v))) if isinstance(has[k], int) else float(v)
        if dice.random() < .7:
            trash = other_bodies(has.get("base_path"), str(registry.specs[name][0]).rpartition(".")[2], has.get("xml_file"), dice)
            if trash:
                out["base_path"] = trash
    elif isinstance(has.get("xml_file"), str) and has["xml_file"].endswith(".xml") and dice.random() < .7:
        import envpool_assets
        root = os.path.join(os.path.dirname(envpool_assets.__file__), "mujoco")
        found = [p for p in (os.path.join(root, d, has["xml_file"]) for d in sorted(os.listdir(root))) if os.path.exists(p)]
        if found:
            handle, trash = tempfile.mkstemp(prefix="lm_", suffix=".xml", dir=os.path.dirname(found[0]))
            with os.fdopen(handle, "w", encoding="utf-8") as f:
                f.write(other_body(open(found[0], encoding="utf-8").read(), *drawn(dice), True))
            out["xml_file"] = os.path.join(os.path.dirname(has["xml_file"]), os.path.basename(trash))
    return {"set": out, "trash": trash}


PLAYS = {"mode": 16, "difficulty": 4}    # numbers that say which of its games a machine plays, and how many there may be
# and those that say how the things of a world behave
TURNED = re.compile(r"vehicles_density|ego_spacing|lanes_count|physics_steps_per_frame|ball_\w+|\w+_paddle_speed|day_length|\w+_health|spawn_\w*(chance|probability|delay)|mob_despawn_distance|k[pd]|action_scale")


def drawn(dice: np.random.Generator) -> tuple:
    """How heavy everything is, how rough, and what pulls it down."""
    return np.exp(dice.uniform(-.6, .6)), np.exp(dice.uniform(-.9, .7)), dice.uniform(3., 14.)


def other_body(text: str, heavy: float, rough: float, pull: float, whole: bool) -> str:
    """The description of a body, with other numbers. whole: it is one by itself and no part of another, so gravity must stand in it."""
    scale = lambda k: lambda m: m.group(1) + " ".join(f"{float(v) * k:.6g}" for v in m.group(2).split()) + '"'                                                                        # noqa: E731
    text = re.sub(r'((?:\bmass|\bdensity)=")([-\d.eE+ ]+)"', scale(heavy), text)
    text = re.sub(r'(\bfriction=")([-\d.eE+ ]+)"', scale(rough), text)
    if "<option" in text:
        return re.sub(r"<option\b", f'<option gravity="0 0 {-pull:.4g}"', re.sub(r'\bgravity="[^"]*"', "", text), count=1)
    return re.sub(r"(<mujoco[^>]*>)", rf'\1<option gravity="0 0 {-pull:.4g}"/>', text, count=1) if whole else text


def other_bodies(base, engine: str, file, dice: np.random.Generator) -> str | None:
    """Most engines take the descriptions of their bodies from a folder, and say which. They are shown another one: links to all that is there, and rewritten copies of the descriptions. Some read them again at
    every new beginning, so it stays for as long as the engine does; what helpers that died have left behind is cleared away."""
    source = os.path.join(base or "", "mujoco")
    parts = sorted(os.listdir(source)) if os.path.isdir(source) else []
    mine = [d for d in parts if engine in d or file and os.path.exists(os.path.join(source, d, file))]
    if not mine:
        return None
    for old in glob.glob(os.path.join(tempfile.gettempdir(), "lm_*_*")):
        if not os.path.exists("/proc/" + os.path.basename(old).split("_")[1]):
            shutil.rmtree(old, ignore_errors=True)
    how, top = drawn(dice), tempfile.mkdtemp(prefix=f"lm_{OWNER or os.getpid()}_")
    os.mkdir(os.path.join(top, "mujoco"))
    for d in os.listdir(base):
        if d != "mujoco":
            os.symlink(os.path.join(base, d), os.path.join(top, d))
    for d in parts:
        if d not in mine:
            os.symlink(os.path.join(source, d), os.path.join(top, "mujoco", d))
            continue
        for place, _, files in os.walk(os.path.join(source, d)):
            to = os.path.join(top, "mujoco", os.path.relpath(place, source))
            os.makedirs(to, exist_ok=True)
            for f in files:
                one, two = os.path.join(place, f), os.path.join(to, f)
                text = open(one, encoding="utf-8").read() if f.endswith(".xml") else ""
                other = other_body(text, *how, bool(file) and f == os.path.basename(file))
                if other == text:
                    os.symlink(one, two)
                else:
                    with open(two, "w", encoding="utf-8") as x:
                        x.write(other)
    return top


class Pool:
    """An envpool engine: n worlds of one name, every one with one or several players, all of them bodies of the mind."""

    def __init__(self, name: str, seeds: list, dice: np.random.Generator, laws: int = 0):
        import envpool
        from envpool.registration import registry
        module = str(registry.specs[name][0])
        more = {}
        if "vizdoom" in module:
            more.update(use_combined_action=True, stack_num=1)
        if module.endswith(".atari"):
            more.update(stack_num=1, gray_scale=False)
        state = dice.bit_generator.state
        for attempt in range(8 if laws else 1, -1, -1):                                        # what the engine refuses is drawn again, and in the end it is taken as it was
            if not laws:
                dice.bit_generator.state = state
            physics = other_physics(name, dice, laws) if attempt or not laws else {"set": {}, "trash": None}
            try:
                self.env = envpool.make(name, env_type="gymnasium", num_envs=len(seeds), batch_size=len(seeds), num_threads=1, seed=[int(s) for s in seeds], **more, **(physics["set"] if attempt else {}))
                self.first = self.env.reset()
                break
            except Exception:                                                                  # noqa: BLE001
                self._clear(physics["trash"])
                if not attempt:
                    raise
            finally:
                if physics["trash"] and not laws:
                    os.unlink(physics["trash"])
        self.trash = physics["trash"] if laws else None
        self.n = len(seeds)
        info = self.first[1]
        self.per_player = "players.action" in self.env.spec.action_array_spec
        self.players = len(info["players"]["env_id"]) // self.n
        self.turns = "current_player" in info
        space = self.env.action_space
        self.buttons = int(space.n) if hasattr(space, "n") else 0
        self.joints = 0 if self.buttons else int(np.prod(space.shape))
        self.space = space
        if not self.buttons:
            low, high = np.broadcast_to(space.low, space.shape).reshape(-1), np.broadcast_to(space.high, space.shape).reshape(-1)
            self.low, self.high = np.where(np.isfinite(low), low, -1.).astype(np.float64), np.where(np.isfinite(high), high, 1.).astype(np.float64)
        self.per_env = not self.per_player and (self.turns or self.players == 1)

    def _told(self, sight, info, gain, ended, cut):
        n, p = self.n, self.players
        b = n * p
        gain = np.zeros(b, np.float32) if gain is None else np.asarray(gain, np.float32).reshape(-1)
        if len(gain) != b:
            gain = gain.repeat(p)
        spread = lambda x: np.zeros(b, bool) if x is None else (x if len(x) == b else x.repeat(p))                                                                                   # noqa: E731
        can = None
        mask = info.get("legal_action_mask", info["players"].get("action_mask"))
        if mask is not None:
            mask = np.asarray(mask).astype(bool)
            can = mask if len(mask) == b else mask.repeat(p, 0)
        if self.turns:                                                                         # whose turn it is not can do nothing
            self.turn = np.asarray(info["current_player"]).astype(int)
            mine = np.tile(np.arange(p), n) == self.turn.repeat(p)
            can = (np.ones((b, self.buttons), bool) if can is None else can) & mine[:, None]
        cost = info.get("cost")
        cost = np.zeros(b, np.float32) if cost is None else spread(np.asarray(cost, np.float32).reshape(n, -1).sum(1))
        return sight, gain, cost, spread(ended), spread(cut), can

    def start(self):
        sight, info = self.first
        self.first = None
        return self._told(sight, info, None, None, None)

    def step(self, moves: np.ndarray):
        if self.buttons:
            a = moves.astype(np.int32)
        else:
            a = (self.low + (np.clip(moves, -1, 1) + 1) / 2 * (self.high - self.low)).astype(self.space.dtype).reshape((-1,) + self.space.shape)
        if self.turns:                                                                         # one move for every world, by whoever's turn it is
            a = a.reshape((self.n, self.players) + a.shape[1:])[np.arange(self.n), self.turn]
        if self.per_player:
            a = {"players.action": a, "players.env_id": np.arange(self.n, dtype=np.int32).repeat(self.players), "env_id": np.arange(self.n, dtype=np.int32)}
        sight, gain, ended, cut, info = self.env.step(a)
        return self._told(sight, info, gain, np.asarray(ended), np.asarray(cut))

    @staticmethod
    def _clear(trash):
        if trash and os.path.isdir(trash):
            shutil.rmtree(trash, ignore_errors=True)

    def close(self):
        self.env.close()
        self._clear(self.trash)


class Dungeon:
    """NetHack: the whole screen as a player sees it, another hero in every life, every world stepped in turn."""

    walks = True                                                                               # it cannot be split, but it is so quick that a scout may go every way to its places again

    def __init__(self, name: str, seeds: list, dice: np.random.Generator):
        import gymnasium as gym
        from nle import nethack
        name, _, keys = name.partition(":")
        more = {"actions": nethack.ACTIONS} if keys else {}                                    # the task's own keys, or the whole keyboard
        more["fix_moon_phase"] = True                                                          # or the luck of a hero hangs on the true moon and the hour, and no way leads to the same place on another day
        self.envs = [gym.make(name, character="@", max_episode_steps=10 ** 6, **more).unwrapped for _ in seeds]
        self.n, self.players, self.turns, self.joints = len(seeds), 1, False, 0
        self.buttons = len(self.envs[0].actions)
        self.seeds, self.lives = [int(s) for s in seeds], np.zeros(len(seeds), int)
        self.done = np.zeros(self.n, bool)

    def _begin(self, i: int):
        core = (self.seeds[i] * 1000003 + int(self.lives[i]) * 7919) % (2 ** 31)
        self.envs[i].seed(core, (core ^ 0x5bd1e995) & 0x7fffffff, False)
        self.lives[i] += 1
        return self.envs[i].reset()[0]

    @staticmethod
    def _screen(all_):
        return {"tty": (np.stack([o["tty_chars"] for o in all_]), np.stack([o["tty_colors"] for o in all_]).astype(np.uint8), np.stack([o["tty_cursor"] for o in all_]).astype(int))}

    def start(self):
        z = np.zeros(self.n, np.float32)
        return self._screen([self._begin(i) for i in range(self.n)]), z, z.copy(), z.astype(bool), z.astype(bool), None

    def step(self, moves: np.ndarray):
        seen, gain, ended, cut = [], np.zeros(self.n, np.float32), np.zeros(self.n, bool), np.zeros(self.n, bool)
        for i, env in enumerate(self.envs):
            if self.done[i]:
                seen.append(self._begin(i))
                self.done[i] = False
                continue
            o, gain[i], ended[i], cut[i], _ = env.step(int(moves[i]))
            self.done[i] = ended[i] or cut[i]
            seen.append(o)
        return self._screen(seen), gain, np.zeros(self.n, np.float32), ended, cut, None

    def close(self):
        for env in self.envs:
            env.close()


class Both:
    """Two worlds that have nothing in common, around one body. It sees both at once, and both give and take. Joints reach into both of them; with buttons one is pressed in either of them, and in the other
    stays down what was pressed there last."""
    players, turns = 1, False

    def __init__(self, name: str, seeds: list, dice: np.random.Generator, laws: int = 0):
        self.sides = []
        try:
            for x in name.partition("/")[2].split("|"):
                self.sides.append(engine(x, seeds, dice, laws))
        except BaseException:
            self.close()
            raise
        self.buttons, self.joints = (sum(getattr(x, k) for x in self.sides) for k in ("buttons", "joints"))
        self.first, self.down = self.sides[0].buttons or self.sides[0].joints, np.zeros((2, len(seeds)), int)

    @staticmethod
    def _told(one, other):
        return {"one": one[0], "other": other[0]}, one[1] + other[1], one[2] + other[2], one[3] | other[3], one[4] | other[4], None

    def start(self):
        return self._told(*(x.start() for x in self.sides))

    def step(self, moves: np.ndarray):
        if self.joints:
            return self._told(self.sides[0].step(moves[:, :self.first]), self.sides[1].step(moves[:, self.first:]))
        here = moves < self.first
        self.down = np.where([here, ~here], [moves, moves - self.first], self.down)
        return self._told(*(x.step(m) for x, m in zip(self.sides, self.down)))

    @property
    def splits(self) -> bool:
        return all(getattr(x, "splits", False) for x in self.sides)

    def gather(self, world: int):
        self.down[:] = self.down[:, [world]]
        return self._told(*(x.gather(world) for x in self.sides))

    def weighs(self) -> float:
        return sum(x.weighs() for x in self.sides if hasattr(x, "weighs"))

    def close(self):
        for x in self.sides:
            x.close()


def engine(name: str, seeds: list, dice: np.random.Generator, laws: int = 0):
    beyond_games = {"record": record, "machine": Terminal, "plant": Plant, "cell": Cells, "music": Room, "both": Both}
    kind = Dungeon if name.startswith("NetHack") else beyond_games.get(name.partition("/")[0], Split)    # a Pool, in a process of its own
    return kind(name, seeds, dice, laws) if kind in (Split, Both) else kind(name, seeds, dice)


# ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- a pack


class Pack:
    """Bodies that live in one world. `step` takes their moves and writes what each of them meets into the rows `at` of the shared arrays `out`."""

    guide, runs, leads, ahead = None, False, False, ()                                         # the practised hand of this body, see craft.py; whether copies go ahead with the next moment; whether the hand that has won there moves this one;
                                                                                               # and what has been lived there and is still to be shown
    won, since = False, 0                                                                      # whether it did no worse there than what was found by trying, where it made a difference what was done; and how long ago hands were tried out

    def __init__(self, name: str, worlds: int, litter: int, seed: int, pieces: int, way: dict | None = None, quick: int = 16, usual: float = 0.):
        """litter: so many of the first worlds are one and the same, with the same wiring and the same accidents. way: what was once done in a world of this name. All worlds of the pack are that one then, and
        the hands are led along it; quick: how many of its moments pass in one until its end is near; usual: what this world usually takes with every step, see `usually`: what is gained in a life is what comes beyond
        that."""
        self.name, self.worlds, self.litter, self.seed, self.pieces = name, worlds, litter, seed, pieces
        self.root, self.seeds = ((seed, worlds, 1), self._seeds(seed, worlds, litter)) if way is None else (way["root"], [way["seed"]] * worlds)    # 1: by which laws; see other_physics
        self.engine = self._engine()
        p = self.engine.players
        self.log, self.beats, self.sums, self.stands = [], [], [], []                          # the moves of every tick; ticks and steps of the engine in every moment, what had been gained in this life after it; and how many moments every body had behind it when it looked
        self.n = b = worlds * p
        own = np.random.default_rng([seed, 2]).integers(2 ** 62, size=(worlds, p))
        own[1:litter] = own[:1]
        self.twin = np.full(b, -1)                                                             # of a litter: the body in its first world that each of them is a copy of
        self.twin[:litter * p] = np.tile(np.arange(p), litter)
        wire = [np.random.default_rng(int(s)) for s in own.reshape(-1)]
        met = self.engine.start()
        self.sheets = sheets_for(met[0], wire)
        self.where = np.concatenate([s.where for _, s in self.sheets]).astype(np.float32)
        self.sights = len(self.where)
        self.held = None                                                                       # what every body last read of every piece
        self.whole_ = Whole(self.sheets, b)
        self.buttons, self.joints, self.masks, self.led = self.engine.buttons, self.engine.joints, met[5] is not None, getattr(self.engine, "led", False)
        count = self.fingers = self.buttons or self.joints
        self.perm = np.stack([w.permutation(count) for w in wire])                             # finger -> button
        self.turned = np.stack([w.choice([-1., 1.], count) for w in wire]) if self.joints else None
        waits = met[5] is None and not self.engine.turns and not self.led
        self.delay = np.array([w.choice(4, p=(.55, .2, .15, .1)) for w in wire]) if waits else np.zeros(b, int)
        self.queue = np.zeros((b, 4), np.int64) if self.buttons else np.zeros((b, 4, count), np.float32)
        self.dice = np.random.default_rng([seed, 1])                                           # time has dice of its own
        self.pace, self.age, self.met = int(self.dice.choice([1, 1, 1, 2, 3, 4])), 0, met        # no world waits until it is known before its time turns uneven
        self.usual = usual if way is None else way.get("usual", 0.)
        self.total, self.best, self.when, self.over = np.zeros(b), np.zeros(b), np.zeros(b, int), np.zeros(b, bool)    # gained in this life; the most in any life, after how many moments, and whether time was up then
        self.road, self.astray, self.able = None, False, np.ones(b, bool)                      # able: whose last move could move anything
        self.done, self.anew = np.zeros(b, bool), np.zeros(b, bool)                            # whose life has just ended, so that the next sight is that of another one; and whether the present sight is
        self.returns, self.past = bool(way and way.get("returns")), np.zeros(b, bool)          # whether it goes back within the visit, see _back; and for whom the life in which it was led is over
        self.found, self.went, self.vain, self.returned = way if self.returns else None, None, 0, 0    # the farthest way known when it last went back, how the one on which it had come ended, how often in a row it went back to the same, and how often at all
        self.homing, self.landed = False, -AGAIN                                               # whether it goes back now, and at what age it last came there
        if way is not None:
            d, many = np.random.default_rng([seed, 3]), len(way["ticks"])
            back = d.integers(1, many + 1) if way["over"] else way["early"] / (1 - d.random())  # how long before the end the hands are let go: by a law that knows no scale; or anywhere, where the end is that of all time
            self.last = np.clip(min(back, many) * d.uniform(.7, 1, worlds), min(4, many), many).astype(int) * (not way.get("ends"))    # ends: or at the very end, to go on from there
            self.last[1:litter] = self.last[:1]
            self.road = self._road(way)
            self.loose, self.again = (many - self.last).repeat(p), np.zeros(worlds, bool)      # after how many moments every hand is let go; whether it has then come to the end by itself
            self.look, self.quick = max(0, many - int(self.last.max()) - int(d.integers(64, 129))), quick

    def _road(self, way: dict) -> dict:
        return {"log": way["log"].astype(np.int64) if self.buttons else way["log"].astype(np.float32) / 4, **{k: way[k] for k in ("ticks", "sums", "best", "body")}}

    @staticmethod
    def _seeds(seed: int, worlds: int, litter: int) -> list:
        seeds = np.random.default_rng(seed).integers(1, 2 ** 31 - 1, worlds)
        seeds[1:litter] = seeds[:1]
        return seeds.tolist()

    def _engine(self):
        seed, many, *laws = self.root
        dice = np.random.default_rng(seed)
        dice.integers(1, 2 ** 31 - 1, many)
        return engine(self.name, self.seeds, dice, *laws)

    def lent(self) -> np.ndarray:
        """Bodies whose hand somebody else will move in the coming step."""
        if self.road is not None:
            return len(self.beats) < self.loose
        if self.guide is not None:
            return np.full(self.n, self.leads)
        return np.broadcast_to(np.asarray(getattr(self.engine, "lent", self.led)), self.n)

    def fly(self, spare: float) -> bool:
        """The way is still long, and nobody has to sit and watch it pass: before anybody takes a seat here its moments are gone through, for so many seconds at a time. Whether its end is near now."""
        road, until = self.road, time.perf_counter() + spare
        if road is None or self.met is None:
            return True
        who, none = np.arange(self.n) % self.engine.players, np.zeros(self.n, np.float32)
        while len(self.beats) < self.look:
            t = len(self.beats)
            sight, _, _, ended, cut, can, _, _ = self._moment(road["log"][t, who], int(road["ticks"][t]))
            self.met = (sight, none, none.copy(), ended, cut, can)                             # what was gained on the way is not gained in this visit; but whose life has just ended there is told
            if time.perf_counter() > until:
                break
        return len(self.beats) >= self.look

    def _back(self):
        """The life in which it was led is over in all of its worlds. What its bodies have learned in this visit is worth most where that life had come to: so they go back there, in the same clothes. A new engine begins
        and is brought there by the moves that have led there, see fly. The oftener that was in vain, the earlier their hands are let go."""
        self.went, way = self.way()["back"] or [], self._farthest()
        self.vain, self.found, self.returned, self.homing, b = self.vain + 1 if way is self.found else 0, way, self.returned + 1, False, self.n
        self.engine.close()
        try:
            self.engine = self._engine()
            met = self.engine.start()
        except Exception as e:                                                                 # noqa: BLE001 - it was here before; now it cannot be opened any more
            raise Broken(f"{self.name}: {e!r}") from e
        d, many = np.random.default_rng([self.seed, 3, self.returned]), len(way["ticks"])
        back = d.integers(1, many + 1) if way["over"] else 4 * 2 ** self.vain / (1 - d.random())
        last = int(np.clip(min(back, many) * d.uniform(.7, 1), min(4, many), many))
        self.road, self.last, self.again, self.loose, self.look = self._road(way), np.full(self.worlds, last), np.zeros(self.worlds, bool), np.full(b, many - last), many - last
        self.log, self.beats, self.sums, self.stands = [], [], [], []
        self.total, self.best, self.when = np.zeros(b), np.zeros(b), np.zeros(b, int)
        self.over, self.done, self.past, self.able = np.zeros(b, bool), np.zeros(b, bool), np.zeros(b, bool), np.ones(b, bool)
        self.queue[:] = self.road["log"][max(self.look - 1, 0), np.arange(b) % self.engine.players][:, None]    # as if they had held what was done there last
        self.met = (met[0], np.zeros(b, np.float32), np.zeros(b, np.float32), np.zeros(b, bool), np.zeros(b, bool), met[5])

    # -- time
    def _ticks(self) -> int:
        """How many ticks of the world pass until the next moment: the pace changes within a visit, and now and then moments are dropped."""
        d = self.dice
        if d.random() < .01:
            self.pace = int(d.choice([1, 1, 1, 2, 3, 4]))
        ticks = self.pace if self.pace == 1 else 1 + d.poisson(self.pace - 1)
        if d.random() < .04:
            ticks += d.integers(1, 5)
        return 1 if self.engine.turns else int(ticks)

    def _moment(self, raw: np.ndarray, ticks: int) -> tuple:
        """The world goes on by some ticks, with the same moves in all of them. What it gave in this life is summed up, and where that was most is remembered."""
        b, did, steps = self.n, 0., 0
        gain, cost, ended, cut = np.zeros(b, np.float32), np.zeros(b, np.float32), np.zeros(b, bool), np.zeros(b, bool)
        for _ in range(ticks):
            sight, g, c, e, u, can = self.engine.step(raw)
            self.anew, self.done = self.anew | self.done, e | u
            self.log.append(raw.astype(np.int16 if self.buttons else np.float32))
            gain, cost = (x + np.nan_to_num(np.asarray(more, np.float32), nan=0., posinf=0., neginf=0.) for x, more in ((gain, g), (cost, c)))    # where a simulation breaks apart, nothing is gained
            ended, cut, steps = ended | e, cut | u, steps + 1
            did = 0. if not self.led else did + self.engine.did / ticks if self.joints else self.engine.did if ticks == 1 else np.full(b, -1)
            if can is not None:                                                                # what may be done has changed; the same move may be forbidden now
                break
        self.beats.append((ticks, steps))
        self.total = self.total + gain - self.usual * steps
        more = self.total > self.best + 1e-4 * np.abs(self.best) + 1e-9
        self.best[more], self.when[more], self.over[more] = self.total[more], len(self.beats), cut[more]
        self.sums.append(self.total.astype(np.float32))
        if self.road is not None:
            self._check(len(self.beats) - 1)
        self.total[ended | cut] = 0
        return sight, gain, cost, ended, cut, can, did, steps

    def _check(self, t: int):
        """Does the world take the same course again? And has a hand that was let go come by itself to where the way ends?"""
        r, p = self.road, self.engine.players
        mine, loose, late = self.total[r["body"]::p], self.loose[r["body"]::p], self.delay.reshape(-1, p).max(1)
        if t < len(r["sums"]):
            self.astray |= bool((np.abs(mine - r["sums"][t]) > 1e-3 * (1 + abs(r["sums"][t])))[t < loose].any())
        self.again |= (t >= loose + late) & (mine >= r["best"] - 1e-3 * abs(r["best"])) & (r["best"] > 0)

    def step(self, moves, out: dict, at: np.ndarray):
        """moves: finger of every body, or a number in -1..1 for every joint; None right after arriving."""
        if self.homing:
            self._back()
        if moves is not None and self.met is not None and not self.fly(.002):                  # they are still on their way back: nothing comes meanwhile, and what they do does nothing
            for k, v in {"count": 0, "dt": 1, "gain": 0, "cost": 0, "ended": False, "cut": True, "led": 255, "did": -1, "lent": False, "taken": False, "won": False, "flew": True, "past": False}.items():
                out[k][at] = v
            return
        b, d, rows, road, lent = self.n, self.dice, np.arange(self.n), self.road, self.lent()
        ticks, here, flew, able, self.anew, taken, stands, late = 1, len(self.beats), False, self.able, np.zeros(b, bool), False, None, None
        if self.met is not None:
            sight, gain, cost, ended, cut, can = self.met
            self.met, flew, self.landed = None, moves is not None, self.age if self.returned else self.landed
        elif road is not None and here < self.look:                                            # the way is still long: its moments fly past, and only where they lead is seen
            who, did, ticks, flew = rows % self.engine.players, 0., 0, True
            gain, cost, ended, cut = np.zeros(b, np.float32), np.zeros(b, np.float32), np.zeros(b, bool), np.zeros(b, bool)
            for t in range(here, min(here + self.quick, self.look)):
                sight, g, c, e, u, can, _, steps = self._moment(road["log"][t, who], int(road["ticks"][t]))
                gain, cost, ended, cut, ticks = gain + g, cost + c, ended | e, cut | u, ticks + steps
                did = did + road["log"][t, who]
            did = np.full(b, -1) if self.buttons else did / (t + 1 - here)
        elif self.ahead or self.runs:                                                          # the best of what copies have gone ahead to do is shown moment by moment
            if not self.ahead:
                self._run_ahead(moves)
            (did, sight, gain, cost, ended, cut, can, ticks, stands, late), self.ahead = self.ahead[0], self.ahead[1:]
            taken = not lent[0] and bool((np.abs(did - self._wired(moves)) > 1e-3).any())      # the mind had not been told that its hand would be led
            self.leads = self.leads and bool(self.ahead)
        else:
            raw = self.perm[rows, moves] if self.buttons else self._wired(moves)
            if road is not None and lent.any():                                                # what the hand that is led does now is what the world will hear of when its delay is over
                i = np.flatnonzero(lent)
                raw[i] = road["log"][np.minimum(here + self.delay[i], len(road["log"]) - 1), i % self.engine.players]
            made, self.queue = raw, np.concatenate([raw[:, None], self.queue[:, :-1]], 1)
            raw = self.queue[rows, self.delay]
            if road is not None and here < len(road["log"]):
                i = np.flatnonzero(here < self.loose + self.delay)
                raw[i] = road["log"][here, i % self.engine.players]
            if self.led and self.buttons:
                raw = np.where(lent, -1, raw)
            ticks = int(road["ticks"][here]) if road is not None and here < len(road["log"]) else self._ticks()
            sight, gain, cost, ended, cut, can, did, ticks = self._moment(raw, ticks)
            did = did if self.led else made
            if self.returns:
                self.past |= (ended | cut) & (here >= self.loose)
                self.homing = bool(self.past.all() and self.age >= self.landed + AGAIN)
                cut = cut | self.homing                                                        # now all of them go back, and whatever else they were in ends here
            if self.guide is not None:
                self.guide.see(self.reads(sight), moves, gain, cost, ticks, self.anew)
        if moves is not None:
            self.stands.append(stands or len(self.beats))
        self.earlier, self.sight = getattr(self, "sight", sight), sight
        raws = [sheet.raw(self._part(sheet, path, sight), rows) for path, sheet in self.sheets]
        late = d.random((self.worlds, self.engine.players)) < .06 if late is None else late    # or nothing new, where the sight comes late
        late[1:self.litter] = late[:1]
        late = late.reshape(-1) & (self.age > 0)
        if self.held is None:
            self.held = [np.zeros_like(x) for x in raws]
        change = np.concatenate([(np.maximum(x, y) - np.minimum(x, y)).mean(-1, dtype=np.float32) for x, y in zip(raws, self.held)], 1)
        change[late] = 0
        out["whole"][at] = self.whole_.see(self.sheets, raws, late)
        k = min(self.pieces, self.sights)
        pick = np.sort(np.argpartition(-change, k - 1, 1)[:, :k], 1) if k < self.sights else np.tile(np.arange(k), (b, 1))
        news = np.take_along_axis(change, pick, 1) > .3
        order = np.argsort(~news, 1, kind="stable")                                            # what is new comes first
        pick, news = np.take_along_axis(pick, order, 1), np.take_along_axis(news, order, 1)
        r, c = np.nonzero(news)
        piece, start = np.zeros((len(r), PIECE), np.uint8), 0
        for (_, sheet), x, y in zip(self.sheets, raws, self.held):
            i = np.flatnonzero((pick[r, c] >= start) & (pick[r, c] < start + sheet.n))
            which = pick[r[i], c[i]] - start
            y[r[i], which] = x[r[i], which]
            piece[i] = sheet.show(x[r[i], which], r[i], which)
            start += sheet.n
        out["count"][at] = news.sum(1)
        out["index"][at] = out["piece"][at] = 0
        out["index"][at[:, None], np.arange(k)] = pick * news
        out["piece"][at[r], c] = piece
        out["dt"][at], out["gain"][at], out["cost"][at], out["ended"][at], out["cut"][at] = ticks, gain, cost, ended, cut
        out["led"][at], out["did"][at], out["lent"][at], out["flew"][at], out["past"][at], out["taken"][at], out["won"][at] = 255, -1, self.lent(), flew, self.past, taken, self.won
        if moves is not None and (self.led or lent.any() or taken):                                     # somebody else led the hand: what it really did, joint by joint, or which finger was used
            if self.joints:
                out["led"][at, :self.joints] = np.rint(4 * np.take_along_axis(did, self.perm, 1) * self.turned) + 4
            else:
                out["did"][at] = np.where((did < 0) | ~able, -1, (self.perm == did[:, None]).argmax(1))
        self._hand(can, out, at)
        self.able = out["free"][at].any(1) & ~(ended | cut)
        self.age += 1

    def futures(self, hands: np.ndarray, long: int, tells: bool = True, most: int | None = None) -> tuple:
        """What every one of several hands (copies, bodies[, joints]) would bring if it were held from here for so many moments, or, where it presses another button in every one of them, (copies, bodies, moments), was carried through, as long as moments last now: gain and cost and whether a life ended, (copies, moments, bodies);
        what has been lived to its end, (copies, bodies); how long every moment has lasted, (moments,); what sets the ends apart, see _ends; and all that was seen on the way, see _seen. As long as some worlds are one and the
        same there is only one of them, and nothing is lived but what is done in the first. What would be done in the others is lived after that, by all of them, as long as it does not take too much time;
        most: of no more than so many of them."""
        rows, ticks, had = np.arange(self.n), np.full(long, 1 if self.engine.turns else max(int(self.pace), 1)), 1
        moves = np.moveaxis(hands, 2, 1) if self.buttons and hands.ndim == 3 else np.repeat(hands[:, None], long, 1)
        if self.road is not None:                                                              # on a way back it is known how long moments last
            known = np.asarray(self.road["ticks"][len(self.beats):][:long], int)
            ticks[:len(known)] = np.maximum(known, 1)
        raw = self.perm[rows, moves] if self.buttons else self._wired(moves)
        late = np.broadcast_to(np.moveaxis(self.queue, 0, 1)[::-1], (len(moves), 4, *raw.shape[2:]))    # what is still on its way to the world, the oldest first
        raw = np.concatenate([late.astype(raw.dtype), raw], 1)[:, (4 + np.arange(long))[:, None] - self.delay, rows]
        like, began = self._same(), time.perf_counter()
        turns = np.array([(like[:w] == like[w]).sum() for w in range(self.worlds)])            # the how manieth of those that are one with it every world is
        by, each = raw.reshape(*raw.shape[:2], self.worlds, -1), self.n // self.worlds
        other = bool((by != by[:, :, like]).any())
        *told, over, done, shown = self.engine.futures(in_turn(raw, like, turns, 0, each) if other else raw, ticks)    # which of those that are one is really lived depends on whose way all of them have gone
        if other:
            met = own((*told, over, (np.asarray(done, bool) & (np.repeat(turns, each) == 0))[:, None], shown))
            for t in range(1, min(turns.max() + 1, most or self.worlds)):
                if (time.perf_counter() - began) * (t + 1) / t > SPARE * len(hands):
                    break
                *told, over, done, shown = self.engine.futures(in_turn(raw, like, turns, t, each), ticks)
                take_over(met, (*told, over, done[:, None], shown), np.repeat(turns, each) == t)
                had = t + 1
            *told, over, done, shown = met
            done = done[:, 0]
        if self.guide is not None:
            self._listen(hands, *told, over, done, ticks, shown, had)
        return *told, over, done, ticks, self._ends(shown, ~over.any(1) & done) if tells else None, self._seen(shown, long)

    def _wired(self, moves: np.ndarray) -> np.ndarray:
        """What joints do when hands are turned so, (.., bodies, joints)."""
        raw = np.empty_like(moves, np.float32)
        np.put_along_axis(raw, np.broadcast_to(self.perm, moves.shape), moves * self.turned, -1)
        return raw

    def reads(self, sight, moments: int = 0) -> np.ndarray | None:
        """All that the bodies read in a sight, or in the last moments of every future, in the order and the units of this visit, (.., bodies, readings); nothing, where there is more to be seen than a few readings."""
        if not all(isinstance(sheet, Readings) for _, sheet in self.sheets) or sum(sheet.count for _, sheet in self.sheets) > MOST:
            return None
        part = lambda path: [x[:, -moments:].reshape(len(x), moments, self.n, -1) if moments else x.reshape(self.n, -1) for x in (np.asarray(reach(sight, q)) for q in path)]    # noqa: E731
        return np.concatenate([sheet.units(np.concatenate(part(path), -1)) for path, sheet in self.sheets], -1)

    # -- a hand that has practised
    def lead(self, craft, weigh: tuple) -> bool:
        """From the next time that hands are tried out, what has been practised goes beside them. craft: see craft.py, or nothing any more; weigh: what a gain and a cost are worth beside each other. Whether that can be: only
        where all worlds are one and the same, and no more is seen than a few readings."""
        alone = self.joints and self.engine.players == 1 and self.litter == self.worlds and self.road is None and not (self.returns or self.led or self.masks)
        x = self.reads(self.sight if self.met is None else self.met[0]) if craft is not None and alone else None
        self.runs, self.guide = False, None if x is None else Guide(craft, self.n, x.shape[1], self.joints, weigh, np.random.default_rng([self.seed, 4, self.age]))    # what has been lived ahead is still shown to its end
        if x is not None:
            self.guide.arrive(x)
        return x is not None

    def _listen(self, hands: np.ndarray, gain, cost, over, done, ticks, shown, had: int):
        """The practised hand hears what has come of hands that were tried out: as long as copies are one, of those of the first `had` of them."""
        both, sees = lambda x: np.concatenate([x[..., b] for b in range(had)]), self.reads(shown, len(ticks))                                                                                  # noqa: E731
        self.guide.hear(np.concatenate([sees[:, :, b] for b in range(had)]), np.concatenate([hands[:, b] for b in range(had)]), both(gain), both(cost), both(over), both(done), ticks)
        self.runs, self.since = self.guide.sums is not None, 0

    def _run_ahead(self, moves: np.ndarray):
        """Hands have just been tried out, and for some moments copies go on from there: the first does what was found by trying, the others what the practised hand does, each a little otherwise. Then all of them go on from
        where the best has come to, by what really came and by what that place is worth; nobody sees any more of it than the way that has led there."""
        g, b, lived, brought, left, far = self.guide, self.n, [], np.zeros(self.n), 1., len(self.log)
        for _ in range(SPAN):
            hands = g.moves()
            hands[0] = moves[0]
            made = self._wired(hands.astype(np.float32))
            self.queue, self.anew = np.concatenate([made[:, None], self.queue[:, :-1]], 1), np.zeros(b, bool)
            sight, gain, cost, ended, cut, can, _, ticks = self._moment(self.queue[np.arange(b), self.delay], self._ticks())
            g.see(self.reads(sight), hands, gain, cost, ticks, self.anew)
            brought, left = brought + left * (gain * g.weigh[0] + cost * g.weigh[1]), left * KEEPS ** ticks
            lived.append((made, sight, gain, cost, ended, cut, can, ticks, len(self.beats), self.dice.random((self.worlds, self.engine.players)) < .06))    # so that time has the same luck as where nobody runs ahead
        good = brought + left * g.worth()
        best = int((good + 1e-9 * np.ptp(good) * g.dice.random(b)).argmax())
        rows = np.full(b, best)
        self.engine.gather(best)
        g.follow(best)
        self.log[far:], self.sums[-SPAN:] = [x[rows] for x in self.log[far:]], [x[rows] for x in self.sums[-SPAN:]]
        for k in self.OWN:
            setattr(self, k, getattr(self, k)[rows])
        self.ahead = [(made[rows], taken_from(sight, rows), *(x[rows] for x in (gain, cost, ended, cut)), can, ticks, stands, late) for made, sight, gain, cost, ended, cut, can, ticks, stands, late in lived]
        self.leads, self.won, self.since = best > 0, bool(np.ptp(good) > 1e-6 * np.abs(good).max() and good[1] >= good[0] - 1e-6 * np.ptp(good)), self.since + SPAN    # and so it goes on, whether hands are tried out again before that or not
        if self.since >= FRESH:
            g.forget()

    def _same(self) -> np.ndarray:
        """For every world the first of those that are one with it, (worlds,): of a litter those in which just the same has been done so far."""
        one = np.eye(self.worlds, dtype=bool)
        one[:self.litter, :self.litter] = True
        for raw in reversed(self.log):
            if one.sum() == self.worlds:
                break
            x = raw.reshape(self.worlds, -1)
            one &= (x[:, None] == x[None]).all(-1)
        return one.argmax(1)

    def _seen(self, shown, long: int) -> tuple | None:
        """What lay before the eye in the last two moments and in every moment of every future: how bright each row of each piece is, (copies, 2 + long, bodies, sights, EDGE), and what the sight gave as a whole, (.., bodies,
        WHOLES * WHOLE). Nothing, where a sight is too large to be kept that often."""
        flat(shown, every := [])
        if any(x.shape[1] < long for x in every):
            return None
        whole = np.zeros((len(every[0]), 2 + long, self.n, WHOLES * WHOLE), np.float32)
        return np.concatenate([self._course(i, sheet, path, shown, len(every[0]), long, whole) for i, (path, sheet) in enumerate(self.sheets)], 3), whole

    def _course(self, number: int, sheet, path, shown, copies: int, long: int, whole: np.ndarray) -> np.ndarray:
        """One sheet of it; what it gives as a whole goes into `whole`."""
        if isinstance(sheet, Readings):
            return sheet.course(np.concatenate([np.asarray(reach(shown, q))[:, -long:].reshape(copies, long, self.n, -1) for q in path], -1))
        see = lambda sight: sheet.raw(self._part(sheet, path, sight), np.arange(self.n))       # noqa: E731
        first = [see(getattr(self, "earlier", self.sight)), see(self.sight)]
        raws = np.empty((copies, 2 + long, *first[1].shape), np.uint8)
        raws[:, 0], raws[:, 1] = first
        for c in range(copies):
            for q in range(long):
                raws[c, 2 + q] = see(moment(shown, c, q - long))
        if number in self.whole_.of:
            k = self.whole_.of.index(number)
            whole[..., k * WHOLE:(k + 1) * WHOLE] = self.whole_.sums(self.sheets, number, raws)
        out, words = np.empty((*raws.shape[:-1], EDGE), np.uint16), raws.view(np.uint64)
        out[:] = bright(sheet, first[1], np.arange(self.n)[:, None], np.arange(sheet.n))
        r, i = np.nonzero((words != words[:1, 1:2]).any((0, 1, 4)))                            # most of a sight never changes
        out[:, :, r, i] = bright(sheet, raws[:, :, r, i], r, i)
        return out

    def _ends(self, shown, whole: np.ndarray) -> dict:
        """What sets the ends of futures apart, for every body: in which places of its sight, (bodies, places), -1 for none, the same for all copies; what lies there in the end and lay there the moment before, (copies, bodies,
        places, PIECE); and whose life has gone on to the end, (copies, bodies). shown: the last sights, at least three, (copies, 3, bodies, ..)."""
        copies, first, rows = len(whole), whole.argmax(0), np.arange(self.n)
        sides, wide = [[], []], []
        for path, sheet in self.sheets:
            for side, q in zip(sides, (-2, -1)):                                               # the moment before, and the end
                parts = [self._part(sheet, path, moment(shown, c, q)) for c in range(copies)]
                side.append(np.stack([sheet.peek(x, self._part(sheet, path, moment(shown, c, q - 1))) if isinstance(sheet, Readings) else sheet.raw(x, rows) for c, x in enumerate(parts)]))
            end = np.where(whole[:, :, None, None], sides[1][-1], sides[1][-1][first, rows])    # who has come into another life stands where the first of the others does, and sets nothing apart
            wide.append((np.maximum.reduce(end) - np.minimum.reduce(end)).mean(-1, dtype=np.float32))
        wide, k = np.concatenate(wide, 1), min(self.pieces, self.sights)
        pick = np.argsort(-wide, 1, kind="stable")[:, :k]
        use = (np.take_along_axis(wide, pick, 1) > .3) & (whole.sum(0) > 1)[:, None]
        (r, c), start, (was, end) = np.nonzero(use), 0, np.zeros((2, copies, self.n, k, PIECE), np.uint8)
        for s, (_, sheet) in enumerate(self.sheets):
            i = np.flatnonzero((pick[r, c] >= start) & (pick[r, c] < start + sheet.n))
            which = pick[r[i], c[i]] - start
            for out, side in ((was, sides[0][s]), (end, sides[1][s])):
                for g in range(copies):
                    out[g, r[i], c[i]] = sheet.show(side[g][r[i], which], r[i], which)
            start += sheet.n
        return {"index": np.where(use, pick, -1).astype(np.int16), "was": was, "end": end, "whole": whole}

    def _part(self, sheet, path, sight):
        if isinstance(sheet, Readings):
            return np.concatenate([np.asarray(reach(sight, q)).reshape(self.n, -1) for q in path], 1)
        x = reach(sight, path)
        if isinstance(sheet, Symbols):
            return x
        x = np.asarray(x)
        while x.ndim > 4 and x.shape[1] == 1:
            x = x[:, 0]
        return x

    def whole(self, body: int) -> np.ndarray:
        """All pieces as this body last read them."""
        out = []
        for (_, sheet), y in zip(self.sheets, self.held):
            out.append(sheet.show(y[body], np.full(sheet.n, body), np.arange(sheet.n)))
        return np.concatenate(out)

    def _hand(self, can, out, at):
        """Which buttons lie under the fingers now. Where there are more than fingers, the ones that can be used, by chance if even these are too many."""
        hand, free, f = np.full((self.n, FINGERS), -1, np.int64), np.zeros((self.n, FINGERS), bool), self.fingers
        mine = None if can is None else np.take_along_axis(can, self.perm, 1)
        if f <= FINGERS:
            hand[:, :f] = np.arange(f)
            free[:, :f] = True if mine is None else mine
        else:
            for i in range(self.n):
                usable = np.flatnonzero(mine[i]) if mine is not None else np.arange(f)
                if len(usable) > FINGERS:
                    usable = np.sort(np.random.default_rng([self.seed, self.age, i if self.twin[i] < 0 else self.twin[i]]).choice(usable, FINGERS, replace=False))
                hand[i, :len(usable)], free[i, :len(usable)] = usable, True
        out["hand"][at], out["free"][at] = hand, free

    def way(self, mark: tuple | None = None) -> dict:
        """What this visit brings home: the way to where most was gained in one life, or, where nothing was, to the moment `mark` (a body, and how many moments it had behind it) at which the mind was most
        surprised; and what has come of the way it went itself."""
        told = {"way": None, "back": self.went, "astray": self.astray, "returned": self.returned, "usual": self.usual + usually(np.array(self.sums), np.array(self.beats)[:, 1]) if len(self.beats) > 32 else None}
        if self.road is not None and self.went is None:                                        # whoever had to leave before the way was at its end has not missed it
            told["back"] = [(last, again) for last, again in zip(self.last.tolist(), self.again.tolist()) if last and (again or len(self.beats) >= len(self.road["ticks"]))]
        if not self.led:
            told["way"] = self._farthest(mark)
        return told

    def _farthest(self, mark: tuple | None = None) -> dict | None:
        """The way to where most was gained in one life, now or before it went back, or to `mark`."""
        i, over, p = int(np.argmax(self.best)), False, self.engine.players
        if self.found is not None and self.best[i] <= self.found["best"] + 1e-3 * abs(self.found["best"]):
            return self.found
        if self.beats and self.best[i] > 0:
            end, over = int(self.when[i]), bool(self.over[i])
        elif self.beats and mark is not None:
            i, end = mark[0], self.stands[mark[1] - 1]
        else:
            return None
        w, body = divmod(i, p)
        ticks, steps = np.array(self.beats[:end]).T
        log = np.stack([self.log[k].reshape((self.worlds, p) + self.log[k].shape[1:])[w] for k in np.cumsum(steps) - steps])     # one row for every moment: in all its ticks the moves are the same
        return {"root": self.root, "seed": self.seeds[w], "players": p, "body": body, "log": log if self.buttons else np.rint(4 * log).astype(np.int8), "ticks": ticks.astype(np.uint8),
                "sums": np.array([s[i] for s in self.sums[:end]], np.float32), "best": float(self.best[i]), "over": over, "usual": self.usual}

    # -- the place in the world
    LISTS, OWN = ("log", "beats", "sums", "stands"), ("queue", "total", "best", "when", "over", "able", "done", "past")    # and what belongs to one body in it

    def gather(self, world: int) -> dict | None:
        """All worlds of a litter go on from where one of them has come to. An engine that can be split goes on as so many copies of that one; of any other a new one begins and is brought there by the moves that were
        made in it. Should most have been gained in another of them, the way there is given back, or it would be lost. If the world takes another course this time, everything stays as it was, and nothing is given
        back."""
        rows = np.tile(np.arange(self.engine.players), self.worlds) + world * self.engine.players
        if self.met is not None:                                                               # they are on their way back, all of them to one place
            new, met, log = self.engine, (self.sight,), [raw[rows] for raw in self.log]
        elif getattr(self.engine, "splits", False):
            new, met, log = self.engine, self.engine.gather(world), [raw[rows] for raw in self.log]
        else:
            new, same = self._engine(), False
            log = [raw[rows] for raw in self.log]
            try:
                met = new.start()
                for raw in log:
                    met = new.step(raw)
                same = alike(met[0], self.sight, rows)
            finally:
                if not same:
                    new.close()
            if not same:
                return None
        told = {"way": self.way()["way"] if self.best.max() > self.best[rows].max() + 1e-4 else None, "back": None, "astray": False}
        if new is not self.engine:
            self.engine.close()
        self.engine, self.log, self.earlier, self.sight, self.sums, self.held = new, log, met[0], met[0], [x[rows] for x in self.sums], [x[rows] for x in self.held]
        for k in self.OWN:
            setattr(self, k, getattr(self, k)[rows])
        if self.road is not None:
            self.again[:] = self.again[world]
        for _, sheet in self.sheets:
            if isinstance(sheet, Readings):
                sheet.follow(rows)
        self.whole_.last = self.whole_.last[rows]
        return told

    def keep(self) -> dict:
        while self.age and self.met is not None and not self.fly(1.):                          # whoever is on the way back arrives first
            pass
        rest = {k: v for k, v in self.__dict__.items() if k not in ("engine", "sight", "earlier", "guide", "runs") and k not in self.LISTS}    # the mind gives it its guide anew
        return {"rest": rest, **{k: np.array(v) if v else None for k, v in ((k, getattr(self, k)) for k in self.LISTS)}, "turn": getattr(self.engine, "turn", None)}

    @classmethod
    def take_up(cls, kept: dict) -> "Pack":
        """The same engine again, brought to the same place by the same moves."""
        self, r = cls.__new__(cls), kept["rest"]
        if "twins" in r:                                                                       # from before there were litters: at most one pair, each of which pointed at the other
            r["litter"] = 2 * r.pop("twins")
            r["twin"] = np.where(r["twin"] < 0, -1, np.minimum(r["twin"], np.arange(r["n"])))
        self.__dict__.update(r)
        if "whole_" not in r:                                                                  # from before a sight as a whole was told in smooth sums
            self.whole_ = Whole(self.sheets, self.n)
            self.__dict__.pop("glance", None)
        if "done" not in r:                                                                    # from before it was told apart whose sight is that of another life
            self.done, self.anew = np.zeros(self.n, bool), np.zeros(self.n, bool)
        self.usual = r.get("usual", 0.)
        if "past" not in r:                                                                    # from before anybody went back within a visit
            self.returns, self.past, self.found, self.went, self.vain, self.returned, self.homing, self.landed = False, np.zeros(self.n, bool), None, None, 0, 0, False, 0
        self.engine = self._engine()
        self.sight = self.engine.start()[0]
        for k in self.LISTS:
            setattr(self, k, [] if kept.get(k) is None else list(kept[k]))
        for raw in self.log:
            self.earlier, self.sight = self.sight, self.engine.step(raw)[0]
        return self

    def close(self):
        self.engine.close()


def usually(sums: np.ndarray, steps: np.ndarray) -> float:
    """What half of all steps brought less than, where that is a loss. sums: what had been gained in a life after every moment (moments, ..). Many worlds only take, a little with every step until something is reached; there
    nothing would ever count as gained, were it not measured against what is usual."""
    each = np.diff(sums, axis=0).reshape(len(sums) - 1, -1) / np.maximum(steps[1:], 1)[:, None]
    return min(float(np.median(each)), 0.)


def moment(shown, copy: int, at: int):
    """The sight of one moment of one future."""
    if isinstance(shown, dict):
        return {k: moment(v, copy, at) for k, v in shown.items()}
    return tuple(moment(v, copy, at) for v in shown) if isinstance(shown, tuple) else None if shown is None else shown[copy, at]


def in_turn(moves: np.ndarray, like: np.ndarray, turns: np.ndarray, t: int, each: int) -> np.ndarray:
    """What is done in every world, each of so many bodies, (futures, moments, bodies, ..), when it is the turn of the t-th of those that are one: they all do what it would do. like: the first of those that are one with it; turns:
    the how manieth of them it is."""
    out = moves.copy()
    for w in np.flatnonzero(turns == t):
        for v in np.flatnonzero(like == like[w]):
            out[:, :, v * each:(v + 1) * each] = moves[:, :, w * each:(w + 1) * each]
    return out


def take_over(met, told, who: np.ndarray):
    """What these bodies have met in some futures, (futures, moments, bodies, ..), goes into the place of what was written down of them."""
    if isinstance(met, dict):
        for k in met:
            take_over(met[k], told[k], who)
    elif isinstance(met, tuple):
        for a, b in zip(met, told):
            take_over(a, b, who)
    elif met is not None:
        met[:, :, who] = told[:, :, who]


def taken_from(sight, rows: np.ndarray):
    """What these bodies see."""
    if isinstance(sight, dict):
        return {k: taken_from(v, rows) for k, v in sight.items()}
    return tuple(taken_from(v, rows) for v in sight) if isinstance(sight, tuple) else None if sight is None else np.asarray(sight)[rows]


def own(told):
    """A copy of what was told or shown, for an engine may write over what it has given."""
    if isinstance(told, dict):
        return {k: own(v) for k, v in told.items()}
    return tuple(own(v) for v in told) if isinstance(told, tuple) else None if told is None else np.array(told)


def bright(sheet, raw: np.ndarray, row: np.ndarray, which: np.ndarray) -> np.ndarray:
    """How bright the eight rows of pieces are, (.., EDGE), in steps of a byte: what grasp.numbers reads off. raw: (.., bytes), as the sheet has them, of the bodies `row` and at the places `which`."""
    lead = raw.shape[:-1]
    if isinstance(sheet, Picture):                                                             # without painting them first, which takes ten times as long; what rounding every point would take off is taken off on average
        x = raw.view(np.uint32).reshape(*lead, EDGE, EDGE)
        even, odd = (x & 0xFF00FF).sum(-1, dtype=np.uint32), (x >> 8 & 0xFF00FF).sum(-1, dtype=np.uint32)
        parts = (even & 0xFFFF, odd & 0xFFFF, even >> 16, odd >> 16)[:sheet.c]
        mix, off = sheet.mix[..., :2].sum(-1), EDGE * (sheet.off[:, 0, :2].sum(-1) - 1)
        return np.rint(sum(p.astype(np.float32) * mix[row, k][..., None] for k, p in enumerate(parts)) + off[row][..., None]).clip(0).astype(np.uint16)
    row, which = (np.broadcast_to(x, lead).ravel() for x in (row, which))
    return sheet.show(raw.reshape(len(row), -1), row, which).reshape(*lead, EDGE, EDGE, 3)[..., :2].sum((-2, -1), dtype=np.uint16)


def alike(sight, other, rows) -> bool:
    """Whether every body sees what the body `rows` of the other sight sees."""
    if isinstance(sight, dict):
        return all(alike(v, other[k], rows) for k, v in sight.items())
    if isinstance(sight, tuple):
        return all(alike(v, w, rows) for v, w in zip(sight, other))
    one, two = np.asarray(sight).reshape(len(rows), -1), np.asarray(other).reshape(len(rows), -1)[rows]
    return np.allclose(one, two, 1e-5, 1e-6, True) if one.dtype.kind == "f" else np.array_equal(one, two)


def blank(bodies: int, pieces: int) -> dict:
    """The arrays all packs write into, one row for every body."""
    return {"count": np.zeros(bodies, np.int64), "index": np.zeros((bodies, pieces), np.int64), "piece": np.zeros((bodies, pieces, PIECE), np.uint8), "dt": np.ones(bodies, np.float32),
            "gain": np.zeros(bodies, np.float32), "cost": np.zeros(bodies, np.float32), "ended": np.zeros(bodies, bool), "cut": np.zeros(bodies, bool),
            "hand": np.full((bodies, FINGERS), -1, np.int64), "free": np.zeros((bodies, FINGERS), bool), "led": np.full((bodies, TURNS), 255, np.uint8), "did": np.full(bodies, -1, np.int32),
            "lent": np.zeros(bodies, bool), "taken": np.zeros(bodies, bool), "won": np.zeros(bodies, bool), "flew": np.zeros(bodies, bool), "past": np.zeros(bodies, bool), "whole": np.zeros((bodies, WHOLES * WHOLE), np.float32)}
