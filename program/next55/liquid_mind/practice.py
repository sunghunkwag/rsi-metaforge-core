"""Practice. What a hand has learned in one visit was thrown away at its end, for the next one has other wires. Here a hand of one body goes on learning for as long as the mind lives: at the engine's own speed, in many worlds of this body at once, which nobody watches, with other laws, other paces and other waits every time.
The hand is a small net from what the body feels to its joints. It sways by chance, and what brought more than its judge had foreseen is done more often. It knows the body in one order of its readings and joints, that of the engine; how a body is found again under other wires is told in wires.py."""
import time

import numpy as np

from . import wires
from .worlds import Pool, Readings, reach, sheets_for

F = np.float32
WIDE = 64                                                                                          # cells in each of the two layers of a hand
WAITS, WAIT = 4, (.55, .2, .15, .1)                                                                # how many moments a move waits before it is felt, and how often: as in the worlds of the life
PACES = (1, 1, 1, 2, 3, 4)
SPAN = 64                                                                                          # moments lived between two lessons
KEEN, WISER, STEP, WISE = 5e-4, 1e-3, 96, 128                                                     # how fast the hand learns, and its judges; from how many moments at once; and cells in each of the two layers of a judge
FADE_, AHEAD_, AFTER_ = .99, 3, .01                                                                # how fast what comes later counts for less, a tick; after how many moments the judges are asked what else will come; and how fast the older judges, who are asked, follow
CHANCE, BODY, SOFT = 8, 128, .1                                                                      # one copy in so many always moves by chance; cells in each of the two layers of what the body is foreseen by; and how sure of itself that can be at most
PAST, UNIT = 1 << 18, .1                                                                           # so many moments are remembered while it practises; and in what unit the judges reckon
MOST_ = 4                                                                                          # no more than so many lessons for every moment of all copies
LOUDS, HELD, HOLD = (.05, .8), .02, 16                                                             # how loudly the copies sway, each in its own way; how often in a moment one takes up a hand that is held, and for how many moments at most
FULL = 5.
CAME, LATELY = 2, 20.                                                                              # what has come of its last moves is felt like a reading, and what came lately like another; how many ticks that lasts
WORLDS, LAWS, ROOM = 32, 4, 600.                                                                  # worlds that are practised in at once, by how many laws, and how many megabytes they may take
PLANS, PLAN, OFTEN, READY = 64, 12, 4, 1000                                                   # one copy in four is led by thought: so many plans at once, so many moments long, every so many moments; and only when so much of the body has been learned
LOOKS = 4                                                                                          # how often it is looked at, before every spell of practice, how the body shows itself in a visit


def weight() -> float:
    """Megabytes that this process holds."""
    with open("/proc/self/statm") as f:
        return int(f.read().split()[1]) * 4096 / 1e6


def numbers(sight, dice: list) -> list:
    """Where in a sight its readings are, or nothing if there is more to it than readings."""
    parts = sheets_for(sight, dice)
    return [p for path, _ in parts for p in path] if parts and all(isinstance(s, Readings) for _, s in parts) else []


def read(sight, paths: list) -> np.ndarray:
    """All readings of a sight in the order in which the engine has them, (bodies, readings)."""
    out = [np.nan_to_num(np.asarray(reach(sight, p)).reshape(len(np.asarray(reach(sight, p))), -1).astype(np.float64), nan=0., posinf=1e6, neginf=-1e6) for p in paths]
    return np.clip(np.concatenate(out, 1), -1e6, 1e6)


def tasted(came: np.ndarray, got: np.ndarray, ticks, fresh: np.ndarray) -> np.ndarray:
    """What bodies feel of what their moves have brought, (bodies, CAME): what the last moment gave, a tick, and what came lately. came: the same before it; fresh: whose life has begun anew."""
    now, q = got / ticks, np.exp(-ticks / LATELY)
    came = np.stack([now, q * came[..., 1] + (1 - q) * now], -1)
    came[fresh] = 0
    return came


class Net:
    """Two layers of cells and one of ends; all its weights lie in one row, so that a step of learning is one sum."""

    def __init__(self, first: int, last: int, dice: np.random.Generator, small: float, wide: int = WIDE):
        self.sizes = (first, wide, wide, last)
        self.flat = np.zeros(sum(a * b + b for a, b in zip(self.sizes, self.sizes[1:])), F)
        self.weights, self.slope = self._views(self.flat), np.zeros_like(self.flat)
        self.slopes = self._views(self.slope)
        for (w, _), g in zip(self.weights, (1.4, 1.4, small)):
            a = dice.normal(size=w.shape)
            q, r = np.linalg.qr(a if w.shape[0] >= w.shape[1] else a.T)
            w[:] = g * (q * np.sign(np.diagonal(r)) if w.shape[0] >= w.shape[1] else (q * np.sign(np.diagonal(r))).T)

    def _views(self, flat: np.ndarray) -> list:
        out, i = [], 0
        for a, b in zip(self.sizes, self.sizes[1:]):
            out.append((flat[i:i + a * b].reshape(a, b), flat[i + a * b:i + a * b + b]))
            i += a * b + b
        return out

    def __call__(self, x: np.ndarray, keep: list | None = None) -> np.ndarray:
        for i, (w, b) in enumerate(self.weights):
            if keep is not None:
                keep.append(x)
            x = x @ w + b
            if i < len(self.weights) - 1:
                x = np.tanh(x)
        return x

    def back(self, keep: list, g: np.ndarray, more: np.ndarray | None = None):
        """keep: what every layer was given; g: how much worse it gets with every one of the ends; more: and with every cell of the layer before them, by what else is read from it."""
        for i in range(len(self.weights) - 1, -1, -1):
            (w, _), (dw, db), x = self.weights[i], self.slopes[i], keep[i]
            np.matmul(x.T, g, out=dw)
            g.sum(0, out=db)
            if i:
                g = g @ w.T if more is None or i < len(self.weights) - 1 else g @ w.T + more
                g = g * (1 - x * x)                                                                # x is what the tanh below has given


class Judges:
    """Two judges at once of what will come after a move: two layers of cells, and what the cells of a layer say is measured against the others of the same layer, so that no judge can run away."""

    def __init__(self, first: int, dice: np.random.Generator, wide: int = WISE):
        self.sizes = (first, wide, wide, 1)
        self.flat = np.zeros(2 * sum(a * b + b for a, b in zip(self.sizes, self.sizes[1:])), F)
        self.weights, self.slope = self._views(self.flat), np.zeros_like(self.flat)
        self.slopes = self._views(self.slope)
        for (w, _), g in zip(self.weights, (1., 1.4, .1)):
            w[:] = g * dice.normal(size=w.shape) / w.shape[1] ** .5

    def _views(self, flat: np.ndarray) -> list:
        out, i = [], 0
        for a, b in zip(self.sizes, self.sizes[1:]):
            out.append((flat[i:i + 2 * a * b].reshape(2, a, b), flat[i + 2 * a * b:i + 2 * (a * b + b)].reshape(2, 1, b)))
            i += 2 * (a * b + b)
        return out

    def __call__(self, x: np.ndarray, keep: list | None = None) -> np.ndarray:
        """x: (moments, what is felt and done); what both say, (2, moments)."""
        for i, (w, b) in enumerate(self.weights):
            before, x = x, np.matmul(x, w) + b
            if i < 2:
                x -= x.mean(-1, keepdims=True)
                size = np.sqrt((x * x).mean(-1, keepdims=True) + 1e-5)
                x /= size
                if keep is not None:
                    keep.append((before, x, size))
                x = np.maximum(x, 0)
            elif keep is not None:
                keep.append((before,))
        return x[..., 0]

    def back(self, keep: list, g: np.ndarray, learn: bool = True) -> np.ndarray:
        """g: how much worse it gets with what each of them says, (2, moments). How much worse it gets with what is felt and done, (moments, ..)."""
        g = g[..., None].astype(F)
        for i in (2, 1, 0):
            if i < 2:
                _, y, size = keep[i]
                g = g * (y > 0)
                g = (g - g.mean(-1, keepdims=True) - y * (g * y).mean(-1, keepdims=True)) / size
            (w, _), (dw, db), x = self.weights[i], self.slopes[i], keep[i][0]
            if learn:
                np.matmul(np.swapaxes(np.broadcast_to(x, (2, *x.shape[-2:])), 1, 2), g, out=dw)
                g.sum(1, keepdims=True, out=db)
            if i or not learn:
                g = np.matmul(g, np.swapaxes(w, 1, 2))
        return g.sum(0) if not learn else None


class Steps:
    """Steps of learning, each measured by how large the slopes of its weight usually are."""

    def __init__(self, size: int):
        self.mean, self.square, self.count = np.zeros(size, F), np.zeros(size, F), 0

    def __call__(self, flat: np.ndarray, slope: np.ndarray, keen: float, most: float = 1.):
        size = float(np.sqrt(np.dot(slope, slope)))
        if not np.isfinite(size):
            return
        if size > most:
            slope *= most / size
        self.count += 1
        self.mean += .1 * (slope - self.mean)
        self.square += .001 * (slope * slope - self.square)
        flat -= keen / (1 - .9 ** self.count) * self.mean / (np.sqrt(self.square / (1 - .999 ** self.count)) + 1e-5)


class Body:
    """What a body does: how its readings change in the next moment, and what that brings, by how they stand and change and by what its joints are made to do. It leads nobody. By it a body is known again: under the right wires what comes is foreseen
    best. kept: what `keep` has given."""

    most = 10.                                                                                     # so many units a moment may bring at most in what is only foreseen

    def __init__(self, readings: int, joints: int, dice: np.random.Generator, kept: dict | None = None):
        self.D, self.J = readings, joints
        self.net, self.miss, self.lessons, self.much = Net(2 * readings + joints + 3, readings + 1, dice, .1, BODY), np.ones(readings + 1), 0, np.ones(readings + 1)
        self.ends = np.append(np.zeros(BODY, F), F(-3))                                            # by what of its cells it knows that a life is over with a moment
        if kept:
            self.ends = kept.get("ends", np.append(np.zeros(BODY, F), F(-30))).astype(F).copy()
            self.net.flat[:], self.miss, self.lessons, self.much = kept["net"], kept["miss"].astype(np.float64), kept["lessons"], kept.get("much", self.much).astype(np.float64)

    def keep(self) -> dict:
        return {"net": self.net.flat.copy(), "miss": self.miss.astype(F), "lessons": self.lessons, "much": self.much.astype(F), "ends": self.ends.copy()}

    def says(self, told: np.ndarray) -> np.ndarray:
        """What it foresees, and that as large as it has usually come: a net that learns from what is mostly noise says of everything a little too little."""
        return self.net(told) * self.much.astype(F)

    @staticmethod
    def told(z: np.ndarray, w: np.ndarray, moves: np.ndarray, ticks: np.ndarray, before: np.ndarray) -> np.ndarray:
        """z, w: how the readings stand and how they have changed, as the hand feels them, (.., readings); moves: what its joints are made to do now; ticks, before: how long this moment takes and how long the last one took."""
        return np.concatenate([z, w, moves, *(np.broadcast_to((np.log2(np.maximum(t, 1.)) - .7)[..., None], (*z.shape[:-1], 1)) for t in (ticks, before)), np.ones((*z.shape[:-1], 1))], -1).astype(F)

    def learn(self, told: np.ndarray, came: np.ndarray, over: np.ndarray, there: np.ndarray, steps, more, keen: float):
        """came: how the readings have changed, in their usual measure, and what it brought, (moments, readings + 1); over: whose life was over with that moment; there: where it was seen how they changed; what it brought is always known. steps, more: for the net and for what tells the end."""
        keep, self.lessons = [], self.lessons + 1
        seen = np.ones(came.shape)
        seen[:, :-1] = there[:, None]
        off = (self.net(told, keep) - came) * seen
        self.miss += max(1 / self.lessons, .002) * ((off ** 2).sum(0) / np.maximum(seen.sum(0), 1) - self.miss)
        g = (self.chance(keep[-1]) - over) / len(off)
        self.net.back(keep, (np.clip(off, -2, 2) / np.maximum(self.miss, SOFT) ** .5 / len(off)).astype(F), (g[:, None] * self.ends[None, :-1]).astype(F))
        steps(self.net.flat, self.net.slope, keen)
        more(self.ends, np.append(g @ keep[-1], g.sum()).astype(F), keen)

    def foresees(self, told: np.ndarray) -> tuple:
        """What it foresees, and how likely a life is over with this moment."""
        keep = []
        return np.clip(self.net(told, keep) * self.much.astype(F), -FULL, FULL), self.chance(keep[-1])

    def chance(self, cells: np.ndarray) -> np.ndarray:
        """How likely a life is over with this moment; cells: what the last layer is given."""
        return 1 / (1 + np.exp(-np.clip(cells @ self.ends[:-1] + self.ends[-1], -30, 30)))


class Hand:
    """A hand with what it feels by. kept: what `keep` has given."""

    def __init__(self, readings: int, joints: int, dice: np.random.Generator, kept: dict | None = None):
        self.D, self.J = readings, joints
        readings += CAME
        self.feels = 2 * readings + 3 * joints + 4 + WAITS                                         # readings, their change, the last three moves, a beat, how long the last moment took, one that is always there, and how long its moves wait
        self.net, self.judge, self.loud = Net(self.feels, joints, dice, .01), Judges(self.feels + joints, dice), np.zeros(joints)
        self.mean, self.var, self.quick, self.seen = np.zeros(readings), np.zeros(readings), np.full(readings, 1e-6), 0.
        self.beat, self.level, self.unit, self.lived, self.lessons = float(np.exp(dice.uniform(np.log(8), np.log(40)))), 0., 0., 0, 0
        for k, v in (kept or {}).items():
            if k in ("net", "judge"):
                getattr(self, k).flat[:] = v
            else:
                setattr(self, k, v.astype(np.float64) if isinstance(v, np.ndarray) else v)

    def keep(self) -> dict:
        return {"net": self.net.flat.copy(), "judge": self.judge.flat.copy(), "loud": self.loud.copy(), **{k: getattr(self, k).astype(F) for k in ("mean", "var", "quick")},
                **{k: float(getattr(self, k)) for k in ("seen", "beat", "level", "unit")}, "lived": int(self.lived), "lessons": int(self.lessons)}

    def know(self, x: np.ndarray, change: np.ndarray):
        """Where its readings usually stand and how much they usually change."""
        self.seen += len(x)
        r = max(len(x) / self.seen, .0005)
        self.mean += r * (x.mean(0) - self.mean)
        self.var += r * (((x - self.mean) ** 2).mean(0) - self.var)
        self.quick += r * ((change ** 2).mean(0) - self.quick)

    def feel(self, x: np.ndarray, change: np.ndarray, clock: np.ndarray, did: np.ndarray, dt: float, wait: np.ndarray) -> np.ndarray:
        """x: readings (bodies, readings); change: since the last moment, over the root of how long it took; clock: how often the beat has come round; did: the last moves (bodies, 3 or more, joints), the newest first."""
        live, n, turn = self.var > 1e-8 * (1 + self.mean ** 2), len(x), 2 * np.pi * clock
        z = np.where(live, np.clip((x - self.mean) / np.sqrt(np.maximum(self.var, 1e-12)), -FULL, FULL), 0)
        w = np.where(live, np.clip(change / np.sqrt(np.maximum(self.quick, 1e-12)), -FULL, FULL), 0)
        return np.concatenate([z, w, 1.4 * np.stack([np.sin(turn), np.cos(turn)], 1), did[:, :3].reshape(n, -1), np.broadcast_to(np.log2(np.maximum(dt, 1.)) - .7, n)[:, None], np.ones((n, 1)), np.eye(WAITS)[wait]], 1).astype(F)

    def expects(self, felt: np.ndarray, least: bool = False) -> np.ndarray:
        """What its judges think will come from here on, if this hand goes on, in its own units; least: the more careful of them."""
        said = self.judge(np.concatenate([felt, np.tanh(self.net(felt))], 1)) / UNIT
        return said.min(0) if least else said.mean(0)

    def moves(self, felt: np.ndarray, luck: np.ndarray | None = None) -> tuple:
        """What it would do, and the same on the steps on which a hand can stand (quarters between -1 and 1)."""
        a = np.tanh(self.net(felt))
        if luck is not None:
            a = a + luck
        return a, quarters(a)


def quarters(a: np.ndarray) -> np.ndarray:
    return np.rint(4 * np.clip(a, -1, 1)).astype(F) / 4


def settled(a: np.ndarray) -> np.ndarray:
    return np.clip(np.rint(4 * np.tanh(a)) / 4, -1, 1).astype(F)


def sway(luck: np.ndarray, dt: float, dice: np.random.Generator) -> np.ndarray:
    """Moves by chance that hold on for some ticks."""
    q = np.exp(-dt / 6)
    return q * luck + (1 - q * q) ** .5 * dice.normal(size=luck.shape)


def changed(plans: np.ndarray, dice: np.random.Generator, before: int) -> np.ndarray:
    """Plans, (bodies, many, moments, joints), with something of each done otherwise: some joints stand elsewhere for some moments. before: at which moment that begins at the latest."""
    n, many, long, J = plans.shape
    at, first = np.arange(long)[None, None, :, None], dice.integers(0, before, (n, many, 1, 1))
    turn = (dice.random((n, many, 1, J)) < max(.3, 1.5 / J)) & (at >= first) & (at < first + dice.integers(1, long + 1, (n, many, 1, 1)))
    return quarters(plans + np.where(turn, .7 * dice.normal(size=(n, many, 1, J)), 0))


def foretold(hand: Hand, body: "Body", now: np.ndarray, last: np.ndarray, did: np.ndarray, clock: np.ndarray, dt: float, wait: np.ndarray, tick: float, plans: np.ndarray, upto: np.ndarray, sways: np.ndarray | None = None) -> tuple:
    """Courses of moves gone through in what is foreseen of a body; nothing of it is lived. now, last: what it feels and has felt a moment ago (courses, readings + CAME); did: its last moves, the newest first; dt: how long the last moment
    took; wait: how long its moves wait; tick: how long every coming one will take. plans: what is done, (courses, moments, joints), as far as `upto`; from there on the hand goes on, with its sways. What each course would bring, with
    what the judges expect after it, (courses,); what it would bring by itself; and what is done in it."""
    D, N, long, rows, i = body.D, len(now), plans.shape[1], np.arange(len(now)), None
    quick, never, moves = np.sqrt(np.maximum(hand.quick[:D], 1e-12)), np.zeros(N, bool), plans.astype(F).copy()
    x, worth, gains, alive, fade, dt = now, np.zeros(N), np.zeros(N), np.ones(N), 1., np.full(N, float(dt))
    for t in range(long):
        felt = hand.feel(x, (x - last) / dt[:, None] ** .5, clock, did, dt, wait)
        if (i := np.flatnonzero(upto <= t)).size:
            moves[i, t] = hand.moves(felt[i], None if sways is None else sways[i, t])[1]
        did = np.concatenate([moves[:, t][:, None], did[:, :-1]], 1)
        said, fear = body.foresees(Body.told(felt[:, :D], felt[:, D + CAME:2 * D + CAME], did[rows, wait], np.full(N, tick), dt))
        last, dt, got = x, np.full(N, tick), said[:, -1] * hand.unit * tick
        x = np.concatenate([x[:, :D] + said[:, :D] * quick * tick ** .5, tasted(x[:, D:], got, tick, never)], 1)
        clock = clock + tick / hand.beat
        gains += fade * alive * np.clip(got / hand.unit, -body.most, body.most)
        fade *= FADE_ ** tick
        worth += fade * alive * fear * hand.level
        alive *= 1 - fear
    return gains + worth + fade * alive * hand.expects(hand.feel(x, (x - last) / dt[:, None] ** .5, clock, did, dt, wait), True), gains, moves


class Ground:
    """Worlds of one name in which nobody is watched: some engines side by side, each with laws of its own, and the uneven time of the life."""

    def __init__(self, name: str, worlds: int, laws: int, seed: int, one: bool = False, room: float = ROOM):
        """one: all of its worlds begin alike, as copies do. room: megabytes; where a world is heavy there are fewer engines."""
        d, many, before = np.random.default_rng([seed, 9]), worlds // laws, weight()
        self.dice, self.engines, met = d, [], []
        while len(self.engines) < laws and (not met or weight() + (weight() - before) / len(met) < before + room):
            self.engines.append(Pool(name, (d.integers(1, 2 ** 31 - 1, 1).repeat(many) if one else d.integers(1, 2 ** 31 - 1, many)).tolist(), np.random.default_rng([seed, 8, len(met)]), 1))
            e = self.engines[-1]
            met.append(e.start())
            if e.joints and not one:                                                               # many take what they need only when they move
                for _ in range(8):
                    met[-1] = e.step(d.choice([-1., 0., 1.], (e.n * e.players, e.joints)).astype(F))
        e = self.engines[0]
        self.paths = [] if not e.joints or e.turns or met[0][5] is not None else numbers(met[0][0], [np.random.default_rng(0) for _ in range(e.n * e.players)])
        self.joints, self.n, self.pace = e.joints, sum(x.n * x.players for x in self.engines), int(d.choice(PACES))
        self.x = np.concatenate([read(m[0], self.paths) for m in met]) if self.paths else np.zeros((self.n, 0))
        self.gone, self.anew = np.concatenate([(np.asarray(m[3]) > 0) | (np.asarray(m[4]) > 0) for m in met]), np.zeros(self.n, bool)    # whose life has just ended, so that this is its last sight; and whose sight is that of another life than the one before
        self.long, self.sums, self.lives = np.zeros(self.n), np.zeros(self.n), []

    def close(self):
        for e in self.engines:
            e.close()
        self.engines = []

    def ticks(self) -> int:
        d = self.dice
        if d.random() < .01:
            self.pace = int(d.choice(PACES))
        ticks = self.pace if self.pace == 1 else 1 + int(d.poisson(self.pace - 1))
        return ticks + (int(d.integers(1, 5)) if d.random() < .04 else 0)

    def step(self, raw: np.ndarray) -> tuple:
        """One moment with the same moves in all of its ticks: how long it took, what was gained and what it cost, whose life was over, and whose time was up."""
        ticks, k = self.ticks(), self.n // len(self.engines)
        gain, cost, over, cut, self.anew = np.zeros(self.n), np.zeros(self.n), np.zeros(self.n, bool), np.zeros(self.n, bool), np.zeros(self.n, bool)
        for _ in range(ticks):
            got = [e.step(raw[i * k:(i + 1) * k]) for i, e in enumerate(self.engines)]
            g, c, e, u = (np.nan_to_num(np.concatenate([np.asarray(x[j], np.float64) for x in got]), nan=0., posinf=0., neginf=0.) for j in (1, 2, 3, 4))
            gain, cost, over, cut, self.long, self.sums = gain + g, cost + c, over | (e > 0), cut | (u > 0), self.long + 1, self.sums + g
            done = (e > 0) | (u > 0)
            self.anew, self.gone = self.anew | self.gone, done
            if done.any():
                self.lives = (self.lives + list(zip(self.long[done], self.sums[done])))[-200:]
                self.long[done], self.sums[done] = 0, 0
        self.x = np.concatenate([read(x[0], self.paths) for x in got])
        return ticks, gain, cost, over, cut & ~over


class Practice:
    """One hand on its ground. Whatever was lived there lately is remembered moment by moment, and hand and judges go on learning from all of it, whoever has led: the judges by what came and by what older judges
    expect after it, the hand by what the judges say of its moves. weigh: what a gain and what a cost are worth, as the mind weighs them."""

    def __init__(self, hand: Hand, body: Body, ground: Ground, weigh: tuple, seed: int):
        self.hand, self.body, self.ground, self.weigh, self.dice = hand, body, ground, weigh, np.random.default_rng([seed, 11])
        n, d, J = ground.n, self.dice, hand.J
        self.steps, self.tests, self.older, self.elder = Steps(hand.net.flat.size), Steps(hand.judge.flat.size), Net(hand.feels, J, d, .01), Judges(hand.feels + J, d)
        self.knows, self.fears, self.blind = Steps(body.net.flat.size), Steps(body.ends.size), np.arange(n) < n // CHANCE
        self.older.flat[:], self.elder.flat[:] = hand.net.flat, hand.judge.flat
        self.came, self.new = np.zeros((n, CAME)), hand.lessons == 0
        self.now, self.fresh, self.dt, self.clock = np.concatenate([ground.x, self.came], 1), np.ones(n, bool), 1., d.random(n)
        self.last = self.now
        self.did, self.wait, self.rounds, self.brought = np.zeros((n, WAITS, J), F), d.choice(WAITS, n, p=WAIT), 0, []
        self.loud, self.luck = np.geomspace(*LOUDS, n)[d.permutation(n)], d.normal(size=(n, J))
        self.held, self.left = np.zeros((n, J), F), np.zeros(n, int)
        self.thinks = (np.arange(n) % 4 == 1) & ~self.blind                                        # these are led by plans that have been thought through
        self.plan, self.meant, self.led = np.zeros((n, PLAN + OFTEN, J), F), np.zeros(n, bool), []    # meant: for whose life the plan was made
        self.begun = []                                                                            # when and where lives have begun lately
        self.lived, self.learned, self.lessons = 0., 0., 0                                         # seconds; and lessons of this spell
        self.room, self.k, D = max(PAST // n, 4 * SPAN), 0, self.now.shape[1]
        self.past = {"x": np.zeros((self.room, n, D), F), "did": np.zeros((self.room, n, 3, J), F), "clock": np.zeros((self.room, n), F), "wait": np.zeros((self.room, n), np.int8), "fresh": np.zeros((self.room, n), bool), "dt": np.ones(self.room, F), "move": np.zeros((self.room, n, J), F), "goes": np.zeros((self.room, n, J), F),
                     "got": np.zeros((self.room, n), F), "ticks": np.zeros(self.room, F), "over": np.zeros((self.room, n), bool), "cut": np.zeros((self.room, n), bool),
                     "gone": np.zeros((self.room, n), bool)}

    def _felt(self) -> np.ndarray:
        change = np.where(self.fresh[:, None], 0., self.now - self.last) / self.dt ** .5
        self.hand.know(self.now, change)
        return self.hand.feel(self.now, change, self.clock, self.did, self.dt, self.wait)

    def _moves(self) -> np.ndarray:
        """Every copy sways about the hand, some hardly and some wildly, half of them from moment to moment and half for some moments on; now and then one holds a hand for a while; and in the beginning all move by chance."""
        n, d, J = self.ground.n, self.dice, self.hand.J
        felt, self.luck = self._felt(), np.where(np.arange(n)[:, None] % 2 | self.blind[:, None], sway(self.luck, self.dt, d), d.normal(size=(n, J)))
        moves = np.where(self.blind[:, None] | (self.new and self.k < 2 * SPAN), settled(self.luck), self.hand.moves(felt, self.luck * self.loud[:, None])[1])
        i = np.flatnonzero((self.left <= 0) & (d.random(n) < HELD) & ~self.blind)
        self.left[i], self.held[i] = d.integers(2, HOLD + 1, len(i)), (d.integers(0, 9, (len(i), J)) - 4).astype(F) / 4
        self.left -= 1
        self.own, moves = (self.left < 0) & ~self.blind & ~self.thinks, np.where(self.left[:, None] < 0, moves, self.held).astype(F)
        if self.body.lessons >= READY and self.k > 2 * SPAN and self.thinks.any():
            if self.k % OFTEN == 0:
                self._think()
            i = np.flatnonzero(self.thinks & self.meant)                                           # in a new life the hand leads until it is thought again
            moves[i] = self.plan[i, 0]
            self.plan = np.concatenate([self.plan[:, 1:], self.plan[:, -1:]], 1)
        return moves

    def _think(self):
        """Plans gone through in what is foreseen of this body, and the best of them for each copy that is led by thought: half of them sways of its hand, the others what is left of its last plan, something of it changed, and after that the
        hand. What comes after a plan the judges say."""
        who, h, d, K = np.flatnonzero(self.thinks), self.hand, self.dice, PLANS
        m, J, half, N = len(who), h.J, K // 2, len(who) * K
        w, loud = d.random((m, K, 1, 1)), np.concatenate([[0.], np.geomspace(.05, 1., half - 1), [0.], np.geomspace(.02, .5, K - half - 1)])[None, :, None, None]
        sways = (loud * (w * d.normal(size=(m, K, 1, J)) + (1 - w) * d.normal(size=(m, K, PLAN, J)))).reshape(N, PLAN, J)
        plans = changed(np.repeat(self.plan[who][:, None, :PLAN], K, 1), d, PLAN - OFTEN)
        plans[:, half] = self.plan[who, :PLAN]
        upto = np.where((np.arange(N) % K >= half) & np.repeat(self.meant[who], K), PLAN - OFTEN, 0)
        x, last, did, clock, wait = (np.repeat(v[who], K, 0) for v in (self.now, np.where(self.fresh[:, None], self.now, self.last), self.did, self.clock, self.wait))
        worth, _, plans = foretold(h, self.body, x, last, did, clock, self.dt, wait, float(self.ground.pace), plans.reshape(N, PLAN, J), upto, sways)
        best = worth.reshape(m, K).argmax(1) + K * np.arange(m)
        self.plan[who], self.meant[who] = np.concatenate([plans[best], np.repeat(plans[best, -1:], OFTEN, 1)], 1), True

    def moment(self) -> tuple:
        n, d, i, p = self.ground.n, self.dice, self.k % self.room, self.past
        moves = self._moves()
        p["x"][i], p["did"][i], p["clock"][i], p["fresh"][i], p["dt"][i], p["move"][i] = self.now, self.did[:, :3], self.clock, self.fresh, self.dt, moves
        self.did = np.concatenate([moves[:, None], self.did[:, :-1]], 1)
        p["goes"][i], p["wait"][i], p["gone"][i] = self.did[np.arange(n), self.wait], self.wait, self.ground.gone
        ticks, gain, cost, over, cut = self.ground.step(p["goes"][i])
        got = gain * self.weigh[0] + cost * self.weigh[1]
        p["got"][i], p["ticks"][i], p["over"][i], p["cut"][i] = got, ticks, over, cut
        self.k += 1
        self.clock, self.dt, self.fresh = self.clock + ticks / self.hand.beat, float(ticks), self.ground.anew
        j = np.flatnonzero(self.fresh)
        self.begun = [x for x in self.begun if x[0] > self.k - self.room + AHEAD_][-256:] + [(self.k, int(x)) for x in j]
        self.wait[j], self.clock[j], self.left[j], self.meant[j] = d.choice(WAITS, len(j), p=WAIT), d.random(len(j)), 0, False
        self.hand.lived += n
        self.came = tasted(self.came, got, ticks, self.fresh)
        self.last, self.now = self.now, np.concatenate([self.ground.x, self.came], 1)
        return ticks, got

    def _at(self, t: np.ndarray, b: np.ndarray) -> np.ndarray:
        """What was felt in moments of the past, as the hand feels it now."""
        p, h, i, j = self.past, self.hand, t % self.room, (t - 1) % self.room
        dt, x = p["dt"][i], p["x"][i, b].astype(np.float64)
        change = np.where(p["fresh"][i, b][:, None], 0., x - p["x"][j, b]) / dt[:, None] ** .5
        return h.feel(x, change, p["clock"][i, b], p["did"][i, b], dt, p["wait"][i, b])

    def lesson(self):
        """The judges learn from what came, and every second time the hand from its judges."""
        h, p, d, B = self.hand, self.past, self.dice, STEP
        t, b = d.integers(max(self.k - self.room, 0) + 1, self.k - AHEAD_, B), d.integers(0, self.ground.n, B)
        still, dead, end, came, fade = np.ones(B, bool), np.zeros(B, bool), np.full(B, AHEAD_), np.zeros(B), np.ones(B)
        for j in range(AHEAD_):
            i = (t + j) % self.room
            cut = p["cut"][i, b] & still                                                           # where time was up nobody knows what would have come: what is expected is asked just before
            end[cut] = j
            still &= ~cut
            came += np.where(still, fade * np.clip(p["got"][i, b] / h.unit, -10, 10) * UNIT, 0)
            fade *= np.where(still, FADE_ ** p["ticks"][i], 1)
            over = p["over"][i, b] & still
            dead, still = dead | over, still & ~over
        felt, then = self._at(t, b), self._at(t + end, b)
        next_ = np.clip(np.tanh(self.older(then)) + np.clip(.2 * d.normal(size=(B, h.J)), -.4, .4), -1, 1).astype(F)
        ahead = self.elder(np.concatenate([then, next_], 1)).min(0)
        aim = came + fade * np.where(dead, h.level * UNIT, ahead)
        keep = []
        says = h.judge(np.concatenate([felt, p["move"][t % self.room, b]], 1), keep)
        h.judge.back(keep, np.clip(says - aim, -FULL, FULL) * ((end > 0) & ~p["gone"][t % self.room, b]) / B)    # what is done after the end of a life moves nobody
        self.tests(h.judge.flat, h.judge.slope, WISER, 10.)
        h.lessons += 1
        if h.lessons % 2 == 0:
            keep, kept = [], []
            a = h.net(felt, keep)
            m = np.tanh(a)
            says = h.judge(np.concatenate([felt, m], 1), kept)
            slope = h.judge.back(kept, np.full((2, B), -.5 / B / (np.abs(says).mean() + .1)), False)[:, -h.J:]
            h.net.back(keep, (slope * (1 - m * m) + 1e-3 * a / B).astype(F))
            self.steps(h.net.flat, h.net.slope, KEEN)
        if h.lessons % 2:
            self._foresee()
        self.elder.flat += AFTER_ * (h.judge.flat - self.elder.flat)
        self.older.flat += AFTER_ * (h.net.flat - self.older.flat)

    def _seen(self, B: int) -> tuple:
        """Some moments of the past, half of them from those that move by chance: what the body is told and what came, in the usual measure of each reading."""
        h, p, d, D = self.hand, self.past, self.dice, self.body.D
        t, b = d.integers(max(self.k - self.room, 0) + 1, self.k - 1, B), d.integers(0, self.ground.n, B)
        if self.blind.any():
            b[::2] %= int(self.blind.sum())
        k = ~p["gone"][t % self.room, b]                                                           # what is done after the end of a life moves nobody
        t, b = t[k], b[k]
        i, j = t % self.room, (t + 1) % self.room
        felt, ticks = self._at(t, b), p["ticks"][i]
        w = np.clip((p["x"][j, b, :D] - p["x"][i, b, :D]) / ticks[:, None] ** .5 / np.sqrt(np.maximum(h.quick[:D], 1e-12)), -FULL, FULL)
        came = np.concatenate([np.where(h.var[:D] > 1e-8 * (1 + h.mean[:D] ** 2), w, 0), np.clip(p["got"][i, b] / ticks / h.unit, -FULL, FULL)[:, None]], 1)
        return Body.told(felt[:, :D], felt[:, D + CAME:2 * D + CAME], p["goes"][i, b], ticks, p["dt"][i]), came.astype(F), p["over"][i, b].astype(F), ~p["fresh"][j, b]

    def _foresee(self):
        """The body is learned as well."""
        self.body.learn(*self._seen(STEP), self.knows, self.fears, WISER)

    def measure(self):
        """How much more or less comes than the body net says, reading by reading."""
        said, came = np.zeros(self.body.D + 1), np.zeros(self.body.D + 1)
        for _ in range(32):
            told, t, _, there = self._seen(256)
            told, t = told[there], t[there]
            s = self.body.net(told)
            heed = np.minimum(1., 3 * np.median(np.abs(s - t), 0) / np.maximum(np.abs(s - t), 1e-12))
            said, came = said + (heed * s * s).sum(0), came + (heed * s * t).sum(0)
        self.body.much = np.clip(came / np.maximum(said, 1e-9), .5, 2.)

    def round(self) -> float:
        """Lives for a while and learns meanwhile, about as long as it lives. What those bring that hardly sway, a tick."""
        h, got, ticks, led, mine, clock = self.hand, 0., 0., np.zeros(2), ~self.blind & ~self.thinks, time.process_time
        calm = mine & (self.loud <= np.sort(self.loud[mine])[max(mine.sum() // 3, 1) - 1])
        for _ in range(SPAN):
            began = clock()
            dt, g = self.moment()
            got, ticks = got + g[calm & self.own].sum(), ticks + dt * (calm & self.own).sum()
            led += g[self.thinks].sum(), dt * self.thinks.sum()
            if h.unit == 0 and self.k == SPAN // 2 or self.k % SPAN == 0:
                std = float(self.past["got"][np.arange(max(self.k - SPAN, 0), self.k) % self.room].std())
                h.unit = std + 1e-9 if h.unit == 0 else .98 * h.unit + .02 * std
            self.lived += clock() - began
            while self.k > 2 * SPAN and self.learned < self.lived and self.lessons < MOST_ * (self.k - 2 * SPAN) * self.ground.n / WORLDS:
                began = clock()
                self.lesson()
                self.learned += clock() - began
                self.lessons += 1
        first = [x for x in self.begun if x[0] < self.k]
        if first:
            i = np.array(first)
            felt = self._at(i[:, 0], i[:, 1])
            h.level = min(float(self.elder(np.concatenate([felt, np.tanh(self.older(felt))], 1)).min(0).mean()) / UNIT, 0.)    # after the end of a life nothing good comes; but what is bad goes on in the next, so nobody wins by dying
        self.brought.append(float(got / max(ticks, 1)))
        self.led.append(float(led[0] / max(led[1], 1)))
        self.rounds += 1
        return self.brought[-1]


def heaviness(name: str, seed: int) -> float:
    """How many megabytes one more world of this name takes: a body of many muscles may take a hundred times as much as a cart. The first one loads what all of them need."""
    dice, weighed, pools = np.random.default_rng([seed, 16]), [], []
    try:
        for many in (1, 2):
            pools.append(Pool(name, dice.integers(1, 2 ** 31 - 1, many).tolist(), np.random.default_rng([seed, 17, many]), 1))
            e = pools[-1]
            e.start()
            for _ in range(4 if e.joints else 0):                                                  # many take what they need only when they move
                e.step(dice.choice([-1., 0., 1.], (e.n * e.players, e.joints)).astype(F))
            weighed.append(weight())
        return max((weighed[1] - weighed[0]) / 2, 1.)
    finally:
        for e in pools:
            e.close()


def look(name: str, known: dict | None, seed: int, weigh: tuple, worlds: int = 16) -> dict | None:
    """What a visit shows of a body whose hand moves by chance: it is by this that it will be known again, see wires.py. All its worlds are one, as the copies of a visit are; here the wires are its own, and nothing waits."""
    ground = Ground(name, worlds, 1, seed, one=True)
    try:
        if not ground.paths or ground.x.shape[1] > wires.MOST:
            return None
        n, dice = ground.n, np.random.default_rng([seed, 10])
        luck, x, moves, over, dt, worth = dice.normal(size=(n, ground.joints)), [ground.x], [], [np.zeros(n, bool)], [1.], []
        for _ in range(SPAN):
            moves.append(settled(luck))
            ticks, gain, cost, *_ = ground.step(moves[-1])
            worth.append(gain * weigh[0] + cost * weigh[1])
            luck = sway(luck, ticks, dice)
            x.append(ground.x)
            over.append(ground.anew)
            dt.append(float(ticks))
        return wires.add(known, wires.picture(np.stack(x), np.stack(moves), np.stack(over), np.array(dt), np.stack(worth), 0))
    finally:
        ground.close()


def practise(name: str, kept: dict | None, seconds: float, seed: int, weigh: tuple, worlds: int = WORLDS, laws: int = LAWS) -> dict | None:
    """Some time on the ground of one name, seconds: of a processor. The hand as it is now, by what its body is known, and what it brought in every round."""
    began, heavy = time.process_time(), (kept or {}).get("heavy") or heaviness(name, seed)
    before, fit = weight(), max(int(ROOM / heavy), 2)                                              # as many worlds as there is room for
    worlds, laws = min(worlds, fit // 2 * 2), min(laws, max(fit // 4, 1))
    ground, until = Ground(name, worlds // laws * laws, laws, seed), began + seconds
    try:
        if not ground.paths or ground.x.shape[1] > wires.MOST:
            return None
        known, hand = (kept or {}).get("known"), Hand(ground.x.shape[1], ground.joints, np.random.default_rng([seed, 7]), (kept or {}).get("hand"))
        for i in range(LOOKS if fit >= WORLDS else 1):                                             # what a world takes is not given back before the end
            known = look(name, known, 1000 * seed + i, weigh, min(16, max(fit // 2, 2)))
        body = Body(ground.x.shape[1], ground.joints, np.random.default_rng([seed, 15]), (kept or {}).get("body"))
        p = Practice(hand, body, ground, weigh, seed)
        while time.process_time() < until and (not p.rounds or weight() < before + 2 * ROOM):
            p.round()
        p.measure()
        return {"hand": hand.keep(), "body": body.keep(), "known": known, "brought": np.array(p.brought, F), "led": np.array(p.led, F), "lives": ground.lives, "heavy": heavy}
    finally:
        ground.close()
