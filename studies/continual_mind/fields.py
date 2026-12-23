"""Places to live in: existing interactive worlds behind one interface.

A field hands out events (a sight, the utility and the cost of the last move, the time that has passed) and takes the number of a move. The learner is told which body it wears, that is which
wires come in and how many moves go out. It is never told the name of a field, what a move means, or that two fields have something in common.
"""
from __future__ import annotations

from typing import NamedTuple

import numpy as np


class Body(NamedTuple):
    socket: str                                                 # which wiring this is; bodies with the same wiring share it
    sight: tuple                                                # (channels, height, width) of a picture or (n,) readings
    moves: int


class Event(NamedTuple):
    """One moment of several streams, as arrays [streams, ...]."""
    sight: np.ndarray
    utility: np.ndarray
    cost: np.ndarray
    first: np.ndarray                                           # an episode begins: there was no move before
    last: np.ndarray                                            # an episode is over: the next move is not carried out
    ended: np.ndarray                                           # ... because the world ended it, not because time was up
    elapsed: np.ndarray                                         # time since the last moment


GRID, SEEN = 0.01, 1.0                                          # cost of a moment where something has to be reached; cost of coming to harm


class World:
    """One existing environment. `late`: how many moments pass before a move has its effect; several numbers, if that changes between two episodes about every hundred moments, of which nobody is told.
    `ticks`: the shortest and the longest time between two moments."""

    def __init__(self, make, body: Body, look, outcome, late: tuple = (0,), ticks: tuple = (1, 1), seed: int = 0):
        self.env, self.body, self.look, self.outcome, self.lates, self.ticks = make(), body, look, outcome, late, ticks
        self.rng = np.random.default_rng(seed)
        self.over, self.late, self.waiting, self.since = True, None, [], 0

    def _moment(self, sight, utility=0.0, cost=0.0, first=0.0, last=0.0, ended=0.0, elapsed=1.0) -> tuple:
        self.over = bool(last)
        return self.look(sight), utility, cost, first, last, ended, elapsed

    def step(self, move: int) -> tuple:
        self.since += 1
        if self.over:
            if self.late is None or (len(self.lates) > 1 and self.since > 100):
                self.late, self.since = int(self.rng.choice(self.lates)), 0
            self.waiting = [0] * self.late
            return self._moment(self.env.reset(seed=int(self.rng.integers(2 ** 31)))[0], first=1.0)
        self.waiting.append(int(move))
        move, n = self.waiting.pop(0), int(self.rng.integers(self.ticks[0], self.ticks[1] + 1))
        utility = cost = 0.0
        for i in range(n):
            sight, reward, ended, timeout, _ = self.env.step(move)
            u, c = self.outcome(reward, ended, move)
            utility, cost = utility + u, cost + c
            if ended or timeout:
                break
        return self._moment(sight, utility, cost, 0.0, float(ended or timeout), float(ended), float(i + 1))


def _grid(name: str, **args):
    def make():
        import gymnasium
        from minigrid.wrappers import ImgObsWrapper, RGBImgPartialObsWrapper             # (importing it registers its worlds)
        return ImgObsWrapper(RGBImgPartialObsWrapper(gymnasium.make(name, **args), tile_size=4))
    return make


def _classic(name: str, limit: int):
    def make():
        import gymnasium
        return gymnasium.make(name, max_episode_steps=limit)
    return make


class _Turned:
    """A world with a continuous force, given as a few levels."""

    def __init__(self, env, levels):
        self.env, self.levels = env, [np.array([x], np.float32) for x in levels]

    def reset(self, seed=None):
        return self.env.reset(seed=seed)

    def step(self, move):
        return self.env.step(self.levels[move])


class _Board:
    """A walk on a board of 4 by 12 with a cliff along one side; what is read is the row and the column. A fall leads back to the start."""

    def __init__(self, limit: int):
        import gymnasium
        self.env = gymnasium.make("CliffWalking-v1", max_episode_steps=limit)

    @staticmethod
    def _read(place):
        return np.array(divmod(int(place), 12), np.float32)

    def reset(self, seed=None):
        place, info = self.env.reset(seed=seed)
        return self._read(place), info

    def step(self, move):
        place, reward, ended, timeout, info = self.env.step(int(move))
        return self._read(place), 1.0 if ended else float(reward), ended, timeout, info


class _Crafter:
    def __init__(self):
        import crafter
        self.make = crafter.Env
        self.env = crafter.Env(length=2000)

    def reset(self, seed=None):
        self.env = self.make(length=2000, seed=seed)
        return self.env.reset(), {}

    def step(self, move):
        sight, reward, done, info = self.env.step(move)
        return sight, reward, done and info["discount"] == 0, done, info


def _picture(x):
    return np.ascontiguousarray(x.transpose(2, 0, 1))


def _part(*which):
    which = list(which)
    return lambda x: np.asarray(x, np.float32)[which]


def _reach(reward, ended, move):
    return max(float(reward), 0.0), GRID + (SEEN if ended and reward <= 0 else 0.0)


CAMERA = Body("camera28-7", (3, 28, 28), 7)                      # an egocentric 7 x 7 view of a larger room
RAIL = Body("rail2-2", (2,), 2)                                  # two positions, no speeds
ARMS = Body("arms4-3", (4,), 3)                                  # two joint angles, no speeds
WHEEL = Body("wheel2-5", (2,), 5)                                # one angle, no speed
SLOPE = Body("slope1-3", (1,), 3)
BOARD = Body("board2-4", (2,), 4)                                # row and column
OPEN = Body("camera64-17", (3, 64, 64), 17)


def _pole(reward, ended, move):
    return 0.1, SEEN if ended else 0.0


def _swing_up(reward, ended, move):
    return 1.0 if ended else 0.0, 0.003


def _upright(reward, ended, move):
    return 0.05 * (1 + float(reward) / 16.3), 0.002 * abs(move - 2)


def _walk(reward, ended, move):
    return max(reward, 0.0), GRID + (SEEN if reward < -1 else 0.0)


def _wheel():
    return _Turned(_classic("Pendulum-v1", 200)(), (-2, -1, 0, 1, 2))


FIELDS = {
    # a camera in a room: partial sight, discrete time
    "room": (_grid("MiniGrid-Empty-Random-5x5-v0", max_steps=60), CAMERA, _picture, _reach, {}),
    "room-late": (_grid("MiniGrid-Empty-Random-5x5-v0", max_steps=80), CAMERA, _picture, _reach, {"late": (2,)}),
    "hall": (_grid("MiniGrid-Empty-8x8-v0", max_steps=120), CAMERA, _picture, _reach, {}),
    "gap": (_grid("MiniGrid-LavaGapS5-v0", max_steps=60), CAMERA, _picture, _reach, {}),
    "door": (_grid("MiniGrid-DoorKey-5x5-v0", max_steps=120), CAMERA, _picture, _reach, {}),
    "memory": (_grid("MiniGrid-MemoryS7-v0", max_steps=120), CAMERA, _picture, _reach, {}),
    # bodies in motion: a few readings without their speeds, at irregular intervals
    "pole": (_classic("CartPole-v1", 200), RAIL, _part(0, 2), _pole, {"ticks": (1, 3)}),
    "pole-late": (_classic("CartPole-v1", 200), RAIL, _part(0, 2), _pole, {"ticks": (1, 2), "late": (2,)}),
    "arms": (_classic("Acrobot-v1", 300), ARMS, _part(0, 1, 2, 3), _swing_up, {"ticks": (1, 4)}),
    "wheel": (_wheel, WHEEL, _part(0, 1), _upright, {"ticks": (1, 3)}),
    "wheel-late": (_wheel, WHEEL, _part(0, 1), _upright,
                   {"ticks": (1, 3), "late": (2,)}),
    "slope": (_classic("MountainCar-v0", 200), SLOPE, _part(0), _swing_up, {"ticks": (1, 4)}),
    "board": (lambda: _Board(100), BOARD, _part(0, 1), _walk, {}),
    # the same bodies, but how late a move takes effect changes now and then: something to find out again and again, and the same thing whatever the body
    "room-shifting": (_grid("MiniGrid-Empty-Random-5x5-v0", max_steps=80), CAMERA, _picture, _reach, {"late": (0, 1, 2, 3)}),
    "gap-shifting": (_grid("MiniGrid-LavaGapS5-v0", max_steps=80), CAMERA, _picture, _reach, {"late": (0, 1, 2, 3)}),
    "pole-shifting": (_classic("CartPole-v1", 200), RAIL, _part(0, 2), _pole, {"ticks": (1, 2), "late": (0, 1, 2, 3)}),
    "arms-shifting": (_classic("Acrobot-v1", 300), ARMS, _part(0, 1, 2, 3), _swing_up, {"ticks": (1, 4), "late": (0, 1, 2, 3)}),
    "wheel-shifting": (_wheel, WHEEL, _part(0, 1), _upright, {"ticks": (1, 3), "late": (0, 1, 2, 3)}),
    "slope-shifting": (_classic("MountainCar-v0", 200), SLOPE, _part(0), _swing_up, {"ticks": (1, 4), "late": (0, 1, 2, 3)}),
    "board-shifting": (lambda: _Board(100), BOARD, _part(0, 1), _walk, {"late": (0, 1, 2, 3)}),
    # an open world, seen through a camera of its own (needs the package crafter)
    "open": (_Crafter, OPEN, _picture, lambda r, ended, m: (max(float(r), 0.0), max(-float(r), 0.0) + (SEEN if ended else 0.0)), {}),
}

BODIES = {body.socket: body for _, body, *_ in FIELDS.values()}


class Streams:
    """Several copies of one field, side by side."""

    def __init__(self, name: str, n: int, seed: int):
        make, body, look, outcome, extra = FIELDS[name]
        self.name, self.body = name, body
        self.worlds = [World(make, body, look, outcome, seed=seed * 1009 + i, **extra) for i in range(n)]
        self.sums, self.done = np.zeros((n, 2)), []              # for the log only: what every finished episode brought

    def step(self, moves) -> Event:
        columns = list(zip(*(w.step(m) for w, m in zip(self.worlds, moves))))
        event = Event(np.stack(columns[0]), *(np.array(c, np.float32) for c in columns[1:]))
        self.sums = self.sums * (1 - event.first[:, None]) + np.stack([event.utility, event.cost], 1)
        self.done += [tuple(x) for x in self.sums[event.last > 0]]
        return event

    def __getstate__(self):                                     # the worlds themselves are kept, in the middle of whatever is going on
        return {"name": self.name, "sums": self.sums, "done": self.done, "worlds": [(w.env, w.rng, w.over, w.waiting, w.late, w.since) for w in self.worlds]}

    def __setstate__(self, kept):
        self.__init__(kept["name"], len(kept["worlds"]), 0)
        self.sums, self.done = kept["sums"], kept["done"]
        for w, (env, rng, over, waiting, late, since) in zip(self.worlds, kept["worlds"]):
            w.env, w.rng, w.over, w.waiting, w.late, w.since = env, rng, over, waiting, late, since


if __name__ == "__main__":                                      # python -m studies.continual_mind.fields: every field that is installed, under moves drawn by chance
    print("field, episodes, utility and cost of an episode")
    for name in FIELDS:
        try:
            streams, dice = Streams(name, 4, 3), np.random.default_rng(0)
        except ImportError as missing:
            print(f"{name}: {missing}")
            continue
        for _ in range(1500):
            streams.step(dice.integers(0, streams.body.moves, 4))
        done = np.array(streams.done)
        print(f"{name}, {len(done)}, {done[:, 0].mean():.2f}, {done[:, 1].mean():.2f}")
