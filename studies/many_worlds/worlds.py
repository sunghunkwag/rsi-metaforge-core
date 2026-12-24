"""Real worlds, none of them made up for this mind. An adapter converts formats and does nothing else: it knows no rules, shapes no reward and treats no world differently from any other.

`Party`: a few bodies that enter one world together. Whoever enters is rewired: buttons shuffled, pictures mirrored, turned, recoloured and rescaled, readings permuted, their sign and unit changed, controls delayed, the pace and, where the engine
lets it be changed, gravity, friction and masses altered. The mind is told nothing about it.

Any sight becomes pieces of 192 numbers: 8x8 pixels in 3 colours, one cell of a board, 16 readings, or a stretch of symbols. Only pieces that changed are handed on.
"""
from __future__ import annotations

import os
import re
import subprocess
import sys

import numpy as np

from . import nethack, physics
from .streams import Stream

PIECE, SIDE, POS = 192, 64, 20
PICTURE, READINGS, SYMBOLS = 0, 1, 2
HIDDEN = re.compile(r"critic|privileged|world_state|GLOBAL|WORLD|COLLECTIVE|bot_id")                # what a player in this world may not see


# ---------------------------------------------------------------- sight
def place(y, x):
    """Where something lies, both -1..1, as fourteen smooth numbers."""
    p = np.pi * np.stack([y, x], -1)
    return np.concatenate([y[..., None], x[..., None]] + [f(k * p) for k in (1, 2, 4) for f in (np.sin, np.cos)], -1).astype(np.float32)


def grid(rng, rows, h, w):
    """Places and neighbours of h x w pieces, for `rows` bodies; `mark` tells the sights of one body apart."""
    y, x = np.meshgrid((np.arange(h) + 0.5) / h * 2 - 1, (np.arange(w) + 0.5) / w * 2 - 1, indexing="ij")
    pos = np.concatenate([place(y, x).reshape(h * w, 14)[None].repeat(rows, 0), rng.normal(size=(rows, 1, POS - 14)).astype(np.float32).repeat(h * w, 1)], -1)
    n = np.arange(h * w).reshape(h, w)
    side = np.stack([n[np.maximum(np.arange(h) - 1, 0)], n[np.minimum(np.arange(h) + 1, h - 1)], n[:, np.maximum(np.arange(w) - 1, 0)], n[:, np.minimum(np.arange(w) + 1, w - 1)]], -1)
    return pos, side.reshape(h * w, 4)


def layout(a):
    """(height, width, colours, colours come first) of a sight with three dimensions."""
    d = a.shape[1:]
    first = d[0] <= 16 and d[1] == d[2] != d[0]
    return (d[1], d[2], d[0], True) if first else (d[0], d[1], d[2], False)


LEAST = 2e-3                                                                                         # a change smaller than this waits until it has added up


def handed(last, x, row, piece):
    if last is None:
        return x.copy()
    last[row, piece] = x[row, piece]
    return last


class Picture:
    """Seen through a lens of its own: 64 x 64 points, each the mean of up to four pixels. The whole way from pixel to piece is one list of places."""
    kind = PICTURE

    def __init__(self, rng, a):
        rows, (h, w, ch, first) = len(a), layout(a)
        per_pixel, per_colour, size = (1, h * w, h * w * ch) if first else (ch, 1, h * w * ch)
        lens = []
        for r in range(rows):
            zoom = np.exp(rng.uniform(np.log(0.8), np.log(1.08)))
            ways = []
            for n in (h, w):
                u = (np.arange(SIDE) + 0.5) / SIDE - 0.5
                step = n / SIDE / zoom
                tap = np.array([-0.25, 0.25]) * step if step > 1.02 else np.zeros(1)
                at = np.clip(np.floor(((u / zoom + rng.uniform(-0.04, 0.04) + 0.5) * n)[:, None] + tap), 0, n - 1).astype(np.int64)
                ways.append(at[::-1] if rng.random() < 0.5 else at)
            y, x = ways
            at = (y[:, None, :, None] * w + x[None, :, None, :]).reshape(SIDE, SIDE, -1)
            if rng.random() < 0.3:
                at = at.transpose(1, 0, 2)
            at = at.reshape(SIDE // 8, 8, SIDE // 8, 8, -1).transpose(0, 2, 1, 3, 4).reshape(64, 64, 1, -1)
            lens.append(at * per_pixel + (np.arange(ch) * per_colour)[None, None, :, None] + r * size)
        t = max(x.shape[-1] for x in lens)
        self.lens = np.ascontiguousarray(np.stack([np.broadcast_to(x, (64, 64, ch, t)) if x.shape[-1] in (1, t) else x.repeat(2, -1) for x in lens]).transpose(4, 0, 1, 2, 3).astype(np.intp))
        if ch == 3:
            mix = np.stack([np.eye(3)[rng.permutation(3)] * np.where(rng.random(3) < 0.25, -1, 1) * rng.uniform(0.7, 1.2, 3) + rng.normal(size=(3, 3)) * 0.15 for _ in range(rows)])
        else:
            mix = rng.normal(size=(rows, ch, 3))
            mix /= np.linalg.norm(mix, axis=(1, 2), keepdims=True) / np.sqrt(3)
        self.mix, self.last = mix.astype(np.float32), None
        self.pos, self.side = grid(rng, rows, SIDE // 8, SIDE // 8)

    def __getstate__(self):
        return dict(self.__dict__, lens=self.lens.astype(np.int32))

    def __setstate__(self, d):
        self.__dict__.update(d, lens=d["lens"].astype(np.intp))

    def look(self, a):
        x = np.take(a, self.lens)                                                                    # [taps, rows, 64 pieces, 64 points, colours]
        if a.dtype.kind == "f":
            x = (x.mean(0) * 255).astype(np.uint8)
        else:
            x = x[0] if len(x) == 1 else (np.add.reduce(x, 0, dtype=np.uint16) >> len(x) // 2).astype(np.uint8)
        if self.last is None:
            much = np.ones(x.shape[:2], np.float32)
        else:
            much = np.abs(x.astype(np.int16) - self.last).sum((2, 3)) / np.float32(32 * 64 * x.shape[-1])
        row, piece = np.nonzero(much > LEAST)
        self.last = handed(self.last, x, row, piece)
        y = np.matmul(x[row, piece].astype(np.float32) / 127.5 - 1, self.mix[row])
        return row, piece, y.reshape(len(row), PIECE), much[row, piece]


class Cells:
    """A board: every cell is a piece of its own. It is mirrored and turned, and what its layers mean changes places."""
    kind = SYMBOLS

    def __init__(self, rng, a):
        rows, (h, w, ch, self.first) = len(a), layout(a)
        self.bits = min(8, PIECE // ch) if a.dtype.kind in "iu" else 0                               # numbers that are names: up to eight bits each
        n = np.arange(h * w).reshape(h, w)
        order = []
        for r in range(rows):
            m = n[::-1] if rng.random() < 0.5 else n
            m = m[:, ::-1] if rng.random() < 0.5 else m
            order.append((m.T if h == w and rng.random() < 0.5 else m).reshape(-1))
        self.order, layers = np.stack(order), ch * max(1, self.bits)
        self.layers = np.stack([rng.permutation(layers) if rng.random() < 0.5 else np.arange(layers) for _ in range(rows)])
        self.last = None
        self.pos, self.side = grid(rng, rows, h, w)

    def look(self, a):
        a = a.transpose(0, 2, 3, 1) if self.first else a
        x = a.reshape(len(a), -1, a.shape[-1])[np.arange(len(a))[:, None], self.order]
        if self.bits:
            x = ((x[..., None].astype(np.int64) >> np.arange(self.bits)) & 1).reshape(*x.shape[:2], -1)
        x = np.take_along_axis(x, self.layers[:, None], 2).astype(np.float32)
        much = np.ones(x.shape[:2], np.float32) if self.last is None else np.abs(x - self.last).mean(-1) * 4
        row, piece = np.nonzero(much > LEAST)
        self.last = handed(self.last, x, row, piece)
        y = np.zeros((len(row), PIECE), np.float32)
        y[:, : x.shape[-1]] = np.clip(x[row, piece] * 1.5, -4, 4)
        return row, piece, y, much[row, piece]


class Readings:
    """Numbers in groups of sixteen. Every number is shown against its own past in this visit, so that its unit does not matter."""
    kind = READINGS

    def __init__(self, rng, a):
        rows, v = a.shape
        self.order = np.stack([rng.permutation(v) for _ in range(rows)])
        self.unit = (np.where(rng.random((rows, v)) < 0.5, -1, 1) * np.exp(rng.uniform(-1.5, 1.5, (rows, v)))).astype(np.float32)
        self.n, self.last = 0, None
        self.mean, self.var, self.dvar = (np.zeros((rows, v), np.float32) for _ in range(3))
        g = -(-v // 16)
        self.pos = rng.normal(size=(rows, g, POS)).astype(np.float32)
        n = np.arange(g)
        self.side = np.stack([np.maximum(n - 1, 0), np.minimum(n + 1, g - 1), n, n], -1)

    def look(self, a):
        x = np.take_along_axis(np.nan_to_num(a.astype(np.float32), posinf=1e6, neginf=-1e6), self.order, 1) * self.unit
        self.n += 1
        k = 1 / min(self.n, 1000)
        off = x - self.mean
        self.mean += off * k
        self.var += (off * (x - self.mean) - self.var) * k
        z = np.clip((x - self.mean) / (np.sqrt(self.var) + 1e-2 * np.abs(self.unit)), -6, 6)
        d = np.zeros_like(x) if self.last is None else x - self.last
        if self.last is not None:
            self.dvar += (d * d - self.dvar) / min(self.n - 1, 1000)
        dz = np.clip(d / (np.sqrt(self.dvar) + 1e-4 * np.abs(self.unit)), -6, 6)
        f = np.stack([np.tanh(z / 2) * 1.5, np.tanh(2 * z), z / 2, np.tanh(dz), dz / 2, (d != 0) - 0.5, np.sign(x) * np.log1p(np.abs(x)) / 2, np.sin(np.pi / 2 * z), np.cos(np.pi / 2 * z), np.sign(x), (x == 0) - 0.5, np.ones_like(x)], -1)
        rows, v = x.shape
        full = np.zeros((rows, len(self.side) * 16, 12), np.float32)
        full[:, :v] = f
        dz_ = np.zeros((rows, len(self.side) * 16), np.float32)
        dz_[:, :v] = np.abs(dz) if self.last is not None else 1.0
        self.last = x
        much = dz_.reshape(rows, -1, 16).mean(-1) / 2
        row, piece = np.nonzero(much > LEAST)
        return row, piece, full.reshape(rows, -1, PIECE)[row, piece], much[row, piece]


class Symbols:
    """A sheet of symbols: blocks of 3 x 4 characters with 16 bits each, lines of text with 24 characters to a piece."""
    kind = SYMBOLS

    def __init__(self, rng, a):
        rows, h, w, self.deep = a.shape                                                              # [rows, height, width, bytes for one symbol]
        bh, bw = (3, 4) if h > 1 else (1, 24 // self.deep)
        gh, gw = -(-h // bh), -(-w // bw)
        n = np.full((gh * bh, gw * bw), h * w)
        n[:h, :w] = np.arange(h * w).reshape(h, w)
        order = []
        for r in range(rows):
            m = n
            if h > 1:                                                                                # text stays text; a map is mirrored
                m = m[::-1] if rng.random() < 0.5 else m
                m = m[:, ::-1] if rng.random() < 0.5 else m
            order.append(m.reshape(gh, bh, gw, bw).transpose(0, 2, 1, 3).reshape(gh * gw, bh * bw))
        self.order, self.last = np.stack(order), None
        self.pos, self.side = grid(rng, rows, gh, gw)

    def look(self, a):
        flat = np.concatenate([a.reshape(len(a), -1, self.deep), np.zeros((len(a), 1, self.deep), np.uint8)], 1)
        x = flat[np.arange(len(a))[:, None, None], self.order].reshape(len(a), self.order.shape[1], -1)
        much = np.ones(x.shape[:2], np.float32) if self.last is None else (x != self.last).mean(-1, dtype=np.float32) * 4
        row, piece = np.nonzero(much > LEAST)
        self.last = x
        y = np.zeros((len(row), PIECE), np.float32)
        b = np.unpackbits(x[row, piece], axis=-1).astype(np.float32) * 2 - 1
        y[:, : b.shape[1]] = b
        return row, piece, y, much[row, piece]


def leaves(x, name=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from leaves(v, f"{name}/{k}")
    else:
        yield name, x


class Sight:
    """All sights of a body one after the other as one list of pieces."""

    def __init__(self, rng, obs, owner):
        self.parts, self.flat = [], []
        for name, a in self.each(obs, owner):
            if a.dtype == np.uint8 and a.ndim == 4 and name.startswith("/symbols"):
                self.parts.append((name, Symbols(rng, a)))
            elif a.ndim == 4 and min(layout(a)[:2]) >= 24:
                self.parts.append((name, Picture(rng, a)))
            elif a.ndim == 4 and min(layout(a)[:2]) >= 4 and layout(a)[2] <= PIECE:
                self.parts.append((name, Cells(rng, a)))
            else:
                self.flat.append(name)
        if self.flat:
            self.parts.append((None, Readings(rng, self.numbers(dict(self.each(obs, owner))))))
        n = np.cumsum([0] + [p.pos.shape[1] for _, p in self.parts])
        self.off, self.pieces = n[:-1], int(n[-1])
        self.pos = np.concatenate([p.pos for _, p in self.parts], 1)
        self.kind = np.concatenate([np.full(p.pos.shape[1], p.kind) for _, p in self.parts])
        self.side = np.concatenate([p.side + o for (_, p), o in zip(self.parts, self.off)])

    @staticmethod
    def each(obs, owner):
        for name, a in leaves(obs):
            a = np.asarray(a)
            if a.size and not HIDDEN.search(name):
                yield name, a if len(a) == len(owner) else a[owner]

    def numbers(self, seen):
        return np.concatenate([seen[k].reshape(len(seen[k]), -1).astype(np.float32) for k in self.flat], 1)

    def look(self, obs, owner):
        seen = dict(self.each(obs, owner))
        got = [p.look(self.numbers(seen) if name is None else seen[name]) for name, p in self.parts]
        return (np.concatenate([g[0] for g in got]), np.concatenate([g[1] + o for g, o in zip(got, self.off)]), np.concatenate([g[2] for g in got]), np.concatenate([g[3] for g in got]))


# ---------------------------------------------------------------- hand
class Hand:
    """Buttons (one of n at a time) or joints (many at once, seven positions each). `turn` leads from what the mind pressed to what the world gets."""

    def __init__(self, rng, form, rows, patient):
        self.n, self.k = (form["n"], 0) if form["kind"] == "one" else (0, len(form["lo"]))
        self.order = np.stack([rng.permutation(self.n or self.k) for _ in range(rows)])
        self.flip = rng.random((rows, self.k)) < 0.5
        self.delay = np.where(patient, 0, rng.choice(3, rows, p=(0.6, 0.25, 0.15)))
        self.line = None

    def turn(self, buttons, bins, awake, rest):
        """`rest`: what the world gets from a body that does nothing now."""
        r = np.arange(len(self.order))
        if self.n:
            now = np.where(buttons >= 0, self.order[r, np.maximum(buttons, 0)], rest)
        else:
            now = np.full((len(r), self.k), 3, np.int64)
            now[r[:, None], self.order] = np.where(self.flip, 6 - bins, bins)
            now[~awake] = 3
        self.line = [now] * 3 if self.line is None else [now] + self.line[:2]
        return np.stack(self.line)[self.delay, r]


def form_of(spec, one: bool):
    """What one player may do: one of n, or k numbers between lo and hi (`whole`: only whole ones)."""
    key = [k for k in spec._action_keys if k not in ("env_id", "players.env_id")]
    if len(key) != 1:
        raise ValueError(f"one kind of action expected, not {key}")
    a = spec.action_array_spec[key[0]]
    shape = [s for s in a.shape if s != -1]
    size = int(np.prod(shape, dtype=int))
    lo, hi = (np.broadcast_to(np.asarray(b), shape).reshape(size) for b in (a.minimum, a.maximum))
    whole = one or np.issubdtype(a.dtype, np.integer)
    if whole:
        lo, hi = lo.astype(np.int64), hi.astype(np.int64)
    else:
        wild = (np.abs(lo) > 1e30) | (np.abs(hi) > 1e30)
        lo, hi = np.where(wild, -1.0, lo).astype(float), np.where(wild, 1.0, hi).astype(float)
    return dict(kind="one" if whole and size == 1 else "many", n=int(hi[0] - lo[0] + 1) if whole and size == 1 else 0, lo=lo, hi=hi, whole=whole, key=key[0], dtype=a.dtype, shape=shape, per_seat=bool(len(a.shape)) and a.shape[0] == -1)


# ---------------------------------------------------------------- engines
WISH = dict(stack_num=1, gray_scale=False, use_combined_action=True)                                # pictures one at a time and in colour, buttons whole; asked of every engine that knows these words


def backgammon(o, mover):
    """The engine shows the waiting player the board from the other side; every seat sees it from its own."""
    k = np.arange(len(o))
    b = o[k, 1 - mover, :28]
    o[k, 1 - mover, :28] = -np.concatenate([b[:, 23::-1], b[:, 25:23:-1], b[:, 27:25:-1]], 1)
    return o


def own_stones_first(o, mover):
    """This engine shows for each past board the stones of its last mover first; every seat sees its own first."""
    j = np.arange(16)
    even, odd = np.r_[np.where(j // 2 % 2 == 0, j ^ 1, j), 16], np.r_[np.where(j // 2 % 2 == 1, j ^ 1, j), 16]
    k = np.arange(len(o))
    a, b = o[k, mover][..., even], o[k, 1 - mover][..., odd]
    o[k, mover], o[k, 1 - mover] = a, b
    return o


VIEW = {"Backgammon-v1": backgammon, "PettingZoo/Classic/Go-v6": own_stones_first, "PettingZoo/Classic/Go-v5": own_stones_first}


class Pool:
    """Worlds of envpool. `send` returns at once; the engine works in a thread of its own until `recv`."""

    def __init__(self, id, envs, seed, pace, body, cache):
        import envpool
        spec = envpool.make_spec(id)
        have = dict(zip(spec._config_keys, spec._config_values))
        cfg = {k: v for k, v in WISH.items() if k in have}
        if "frame_skip" in have and int(have["frame_skip"]) > 1:
            cfg["frame_skip"] = max(1, round(int(have["frame_skip"]) * pace))
        if body is not None:
            cfg.update(physics.vary(id, body, cache))
        self.env = envpool.make_gymnasium(id, num_envs=envs, num_threads=1, seed=seed, **cfg)
        self.form, self.ids, self.view = form_of(self.env.spec, hasattr(self.env.action_space, "n")), np.arange(envs, dtype=np.int32), VIEW.get(id)
        obs, info = self.env.reset()
        who = info.get("players", {})
        self.owner = np.asarray(who.get("env_id", info["env_id"]), np.int32).copy()
        self.seat = np.arange(len(self.owner)) - np.searchsorted(self.owner, self.owner)
        self.bots = np.asarray(who["bot_id"]) >= 0 if "bot_id" in who else np.zeros(len(self.owner), bool)
        self.table = "current_player" in info
        self.first = self.moment(obs, None, None, None, info)

    def moment(self, obs, r, te, tr, info):
        n, who = len(self.owner), info.get("players", {})
        over = np.zeros(len(self.ids), bool) if te is None else np.asarray(te) | np.asarray(tr)
        ended, started = over[self.owner], (np.asarray(info["elapsed_step"]) == 0)[self.owner]
        awake, legal = ~ended, None
        gone = [np.asarray(who[k], bool) for k in ("terminated", "crashed") if k in who]
        for g in gone:
            awake &= ~g
        if not gone and "bot_id" in who and isinstance(obs, dict) and "RGB" in obs:                   # nothing is drawn for a player who is off the map
            awake &= np.asarray(obs["RGB"]).reshape(n, -1).any(1)
        mask = who.get("action_mask")
        if self.table:
            mover = np.asarray(info["current_player"])
            awake &= mover[self.owner] == self.seat
            if "legal_action_mask" in info:
                mask = np.asarray(info["legal_action_mask"])[self.owner]
            if self.view:
                obs = self.view(np.array(obs).reshape(len(self.ids), -1, *obs.shape[1:]), mover).reshape(obs.shape)
        if mask is not None:
            legal = np.asarray(mask).astype(bool) & awake[:, None]
            awake &= legal.any(1)
        cost = np.asarray(info["cost"], np.float32) if "cost" in info else None
        return dict(obs=obs, r=np.zeros(n, np.float32) if r is None else np.array(r, np.float32).reshape(n), cost=None if cost is None else cost if len(cost) == n else cost[self.owner],
                    ended=ended, started=started, awake=awake, legal=legal)

    def send(self, a, awake):
        f = self.form
        if f["kind"] == "one":
            x = a + f["lo"][0]
        elif f["whole"]:
            x = f["lo"] + np.round(a / 6 * (f["hi"] - f["lo"])).astype(np.int64)
        else:
            v = a / 3 - 1
            x = f["lo"] + (np.sign(v) * np.abs(v) ** 1.4 + 1) / 2 * (f["hi"] - f["lo"])
        if self.table:                                                                               # one move for the whole table: the player whose turn it is speaks
            said = np.zeros(len(self.ids), x.dtype)
            said[self.owner[awake]] = x[awake]
            x = said
        self.env.send({f["key"]: x.astype(f["dtype"]).reshape(len(x), *f["shape"]), "env_id": self.ids, "players.env_id": self.ids if self.table else self.owner})

    def recv(self):
        return self.moment(*self.env.recv())

    def close(self):
        self.env.close()


def serve(ears: int, mouth: int):
    """The other end of `Apart`: a process that holds one pool and nothing else."""
    from multiprocessing.connection import Connection
    ears, mouth = Connection(ears, writable=False), Connection(mouth, readable=False)
    try:
        pool = Pool(*ears.recv())
        mouth.send({k: getattr(pool, k) for k in ("form", "owner", "seat", "bots", "table", "first")})
        while (asked := ears.recv()) is not None:
            pool.send(*asked)
            mouth.send(pool.recv())
    except (EOFError, BrokenPipeError):                          # the mind is gone
        pass


class Apart:
    """The same as `Pool`, in a process of its own. For engines that never give back the memory they took: here it goes with the process."""

    def __init__(self, id, envs, seed, pace, body, cache):
        from multiprocessing.connection import Connection
        a, b = os.pipe(), os.pipe()
        self.child = subprocess.Popen([sys.executable, "-c", f"from {__name__} import serve; serve({a[0]}, {b[1]})"], pass_fds=(a[0], b[1]), env={**os.environ, "PYTHONPATH": os.pathsep.join(x for x in sys.path if x)})
        os.close(a[0]), os.close(b[1])
        self.mouth, self.ears = Connection(a[1], readable=False), Connection(b[0], writable=False)
        self.mouth.send((id, envs, seed, pace, body, cache))
        self.__dict__.update(self.ears.recv())

    def send(self, a, awake):
        self.mouth.send((a, awake))

    def recv(self):
        return self.ears.recv()

    def close(self):
        try:
            self.mouth.send(None)
        except OSError:
            pass
        self.mouth.close(), self.ears.close()
        self.child.wait()


class Dungeon:
    """NetHack as one more pool."""

    def __init__(self, id, envs, seed, pace, body, cache):
        self.games = nethack.open(envs, seed, watch=("chars", "colors", "specials", "message", "blstats", "inv_letters", "inv_glyphs", "misc"))
        self.form = dict(kind="one", n=len(nethack.KEYS), lo=np.zeros(1, int), hi=None, whole=True)
        self.owner, self.seat, self.bots = np.arange(envs, dtype=np.int32), np.zeros(envs, int), np.zeros(envs, bool)
        self.new = np.ones(envs, bool)
        self.first = self.moment(nethack.look(self.games), np.zeros(envs, np.float32), np.zeros(envs, bool))

    def moment(self, x, r, end):
        thing = x["inv_glyphs"].astype(np.uint16)
        sheet = np.stack([x["chars"], (x["colors"] & 15) | (x["specials"] & 15) << 4], -1).astype(np.uint8)
        bag = np.stack([x["inv_letters"], thing >> 8, thing & 255], -1).astype(np.uint8)[:, None]
        obs = {"symbols": {"map": sheet, "message": x["message"][:, None, :, None], "bag": bag}, "status": np.concatenate([x["blstats"], x["misc"]], 1).astype(np.float32)}
        started, self.new = self.new, end
        return dict(obs=obs, r=r, cost=None, ended=end, started=started, awake=~end, legal=None)

    def send(self, a, awake):
        self.next = a

    def recv(self):
        x, r, end = nethack.step_all(self.games, self.next)
        return self.moment(x, r, end)

    def close(self):
        nethack.close_all(self.games)


class Party:
    """Bodies that enter one world together. Everything but the engine is plain arrays and can be saved; the engine is opened again and gets the same moves once more."""

    def __init__(self, id, seed, envs, cache, past=None, apart=False):
        rng = np.random.default_rng(seed)
        self.id, self.seed, self.envs, self.cache, self.apart = id, seed, envs, cache, apart
        self.start = dict(seed=int(rng.integers(1 << 30)), pace=float(np.exp(rng.uniform(np.log(0.7), np.log(1.5)))), body=int(rng.integers(1 << 20)) if rng.random() < 0.85 else None)
        self.log = []
        self.open()
        e = self.engine
        self.rows, now = len(e.owner), e.first
        self.sight = Sight(rng, now["obs"], e.owner)
        self.hand = Hand(rng, e.form, self.rows, now["legal"] is not None)
        self.pieces, self.n, self.k = self.sight.pieces, self.hand.n, self.hand.k
        # utility is measured against its own past: the largest sum that a while in this world has brought
        self.most, self.sum = np.tile(np.asarray(past if past else [1e-6, 1e-6], np.float64), (self.rows, 1)), np.zeros((self.rows, 2))
        self.gain = np.zeros(self.rows)
        self.now = self.show(now)

    def open(self):
        self.engine = (Dungeon if self.id == "NetHack" else Stream if self.id.startswith("Stream/") else Apart if self.apart else Pool)(self.id, self.envs, cache=self.cache, **self.start)
        self.awake, self.mask = self.engine.first["awake"], self.engine.first["legal"]

    def show(self, now):
        row, piece, x, much = self.sight.look(now["obs"], self.engine.owner)
        r, own = now["r"], np.zeros(self.rows) if now["cost"] is None else now["cost"]
        self.gain += r
        self.sum = 0.99 * self.sum + np.stack([np.abs(r), own], 1)
        self.most = np.maximum(self.most * 0.9998, self.sum)
        r, own = r / np.maximum(self.most[:, 0], 1e-6), own / np.maximum(self.most[:, 1], 1e-6)
        self.awake, self.mask = now["awake"], now["legal"]
        legal = None if self.mask is None else np.take_along_axis(self.mask, self.hand.order, 1)
        return dict(row=row, piece=piece, x=x.astype(np.float32, copy=False), much=np.minimum(much, 4).astype(np.float32), u=np.maximum(r, 0).astype(np.float32), cost=(np.maximum(-r, 0) + own).astype(np.float32), ended=now["ended"], started=now["started"], awake=now["awake"], legal=legal)

    def send(self, buttons, bins):
        rest = 0 if self.mask is None else np.where(self.mask.any(1), self.mask.argmax(1), 0)
        a = self.hand.turn(buttons, bins, self.awake, rest)
        self.log.append(a.astype(np.int16 if self.n else np.int8))
        self.engine.send(a, self.awake)

    def recv(self):
        self.now = self.show(self.engine.recv())
        return self.now

    def close(self):
        self.engine.close()

    # -- exact resuming
    def __getstate__(self):
        """Everything but the engine; and with it the moves that lead the engine back to this moment."""
        d = {k: v for k, v in self.__dict__.items() if k not in ("engine", "log", "cache")}
        d["log"] = np.stack(self.log) if self.log else None
        return d

    def again(self, cache):
        """The world is opened anew and lives through the same moves."""
        self.cache, self.log = cache, [] if self.log is None else list(self.log)
        mine = self.awake, self.mask
        self.open()
        awake = self.awake
        for a in self.log:
            self.engine.send(a.astype(np.int64), awake)
            awake = self.engine.recv()["awake"]
        same = np.array_equal(awake, mine[0])
        self.awake, self.mask = mine
        return same
