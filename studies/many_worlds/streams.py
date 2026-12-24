"""The real world itself, as it was recorded: the weather of the whole earth, people who read aloud, a robot arm led by human hands. It goes on whatever a body does. All a body can do there is say what comes next.

A stream world has eight joints. With each of them the body says how one number of the stream will have changed a little later: a reading at some place on earth, the loudness of a band of the voice, what a joint of the arm is told to do. When that
moment comes, its utility is by how much it was nearer to the truth than somebody who says that nothing changes. The same holds for every stream.

    python -m studies.many_worlds.streams <folder>        fetches the recordings (about 400 MB, once)
"""
from __future__ import annotations

import os
import sys
from functools import lru_cache

import numpy as np

from . import readers

SAID = 8                                                         # numbers a body speaks about


def home(cache):
    return os.environ.get("MANY_WORLDS_STREAMS") or os.path.join(cache, "streams")


@lru_cache(4)
def recording(kind, folder):
    return dict(weather=readers.era5, speech=readers.speech, robot=readers.robot)[kind](folder)


def there(cache):
    """The kinds of recordings that have been fetched."""
    at = home(cache)
    names = [x for x in os.listdir(at) if not x.endswith(".part")] if os.path.isdir(at) else []
    return {k for k, n in dict(weather="era5_", speech="speech_", robot="robot_").items() if any(x.startswith(n) for x in names)}


class Weather:
    """Three quantities over the whole earth, every six hours, as a picture. A body speaks about eight places."""
    KEYS = "TPUVW"                                               # temperature, pressure, wind to the east, wind to the north, water in the air

    def __init__(self, folder, what):
        self.x, self.see3 = recording("weather", folder)["x"], [self.KEYS.index(k) for k in what]
        self.ends, self.long = np.array([len(self.x)]), 400

    def ask(self, rng):
        return np.stack([rng.choice(self.see3, SAID), rng.integers(2, 30, SAID), rng.integers(0, 64, SAID)])

    def track(self, at, ask):
        return self.x[at[:, None], ask[:, 0], ask[:, 1], ask[:, 2]]

    def look(self, at):
        x = self.x[at][:, self.see3].transpose(0, 2, 3, 1)
        day, year = 2 * np.pi * (at % 4) / 4, 2 * np.pi * at / 1461
        return dict(picture=(np.clip(x / 7 + 0.5, 0, 1) * 255).astype(np.uint8), clock=np.stack([np.sin(day), np.cos(day), np.sin(year), np.cos(year)], -1))


class Speech:
    """Somebody reads aloud: the strength of 144 pitches, fifty times a second. A body speaks about eight bands."""
    HOP, WIDE = 320, 512

    def __init__(self, folder, what):
        d = recording("speech", folder)
        self.wave, self.ends, self.long = d["wave"], np.maximum(d["ends"] - self.WIDE, 0) // self.HOP, 1 << 30
        self.window = np.hanning(self.WIDE).astype(np.float32) / 3000
        edge = np.unique(np.round(np.geomspace(4, 256, SAID + 1)).astype(int))
        self.bands = np.stack([(np.arange(257) >= a) & (np.arange(257) < b) for a, b in zip(edge[:-1], edge[1:])], 1).astype(np.float32)
        self.last = None, None

    def power(self, at):
        if self.last[0] is None or not np.array_equal(self.last[0], at):
            x = np.fft.rfft(self.wave[at[:, None] * self.HOP + np.arange(self.WIDE)] * self.window)
            self.last = at.copy(), (x.real ** 2 + x.imag ** 2).astype(np.float32)
        return self.last[1]

    def ask(self, rng):
        return np.zeros((3, SAID), int)

    def track(self, at, ask):
        return np.log(self.power(at) @ self.bands + 1e-4)

    def look(self, at):
        p = np.log(self.power(at) + 1e-4)
        return dict(sound=np.concatenate([p[:, :128], p[:, 128:256].reshape(len(at), 16, 8).mean(-1)], 1))


class Arm:
    """A robot arm with seven joints and a gripper, led by people through hundreds of tasks. A body speaks about what each of them will be told to do."""

    def __init__(self, folder, what):
        d = recording("robot", folder)
        self.state, self.told, self.camera = d["state"], d["action"], d["camera"] if what == "eye" else None
        self.ends, self.long = d["ends"] if self.camera is None else d["ends"][d["ends"] <= len(self.camera)], 1 << 30

    def ask(self, rng):
        return np.zeros((3, SAID), int)

    def track(self, at, ask):
        return self.told[at]

    def look(self, at):
        return dict(arm=self.state[at]) if self.camera is None else dict(arm=self.state[at], picture=self.camera[at])


KINDS = dict(weather=Weather, speech=Speech, robot=Arm)


def names():
    """Every stream world by family: what is seen, and how far ahead a body speaks."""
    k = Weather.KEYS
    three = [a + b + c for i, a in enumerate(k) for j, b in enumerate(k) for c in k[j + 1:] if i < j]
    return dict(weather=[f"Stream/weather/{w}/{n}" for w in three for n in (1, 4, 12)], speech=[f"Stream/speech/voice/{n}" for n in (1, 2, 4, 8)], robot_logs=[f"Stream/robot/{w}/{n}" for w in ("arm", "eye") for n in (1, 3, 8, 20)])


class Stream:
    """The same to a party as a pool of an engine."""

    def __init__(self, id, envs, seed, pace, body, cache):
        _, kind, what, later = id.split("/")
        self.tape, self.rng, self.later = KINDS[kind](home(cache), what), np.random.default_rng(seed), int(later)
        self.hop, ends = max(1, round(1.4 * pace)), np.asarray(self.tape.ends)
        self.first_of = np.concatenate([[0], ends[:-1]])
        self.fit = np.nonzero(ends - self.first_of > self.hop * (self.later + 8))[0]                 # stretches that are long enough to speak about
        self.form = dict(kind="many", n=0, lo=-np.ones(SAID), hi=np.ones(SAID), whole=False)
        self.owner, self.seat, self.bots = np.arange(envs, dtype=np.int32), np.zeros(envs, int), np.zeros(envs, bool)
        self.at, self.end, self.age, self.new = np.zeros(envs, int), np.zeros(envs, int), np.zeros(envs, int), np.ones(envs, bool)
        self.asked, self.usual = np.zeros((envs, 3, SAID), int), np.ones((envs, SAID), np.float32)
        self.was, self.said = np.zeros((2, envs, self.later + 1, SAID), np.float32)
        self.first = self.moment()

    def begin(self, e):
        """Somewhere else in the recording, and other numbers to speak about."""
        s = int(self.rng.choice(self.fit))
        a, b = int(self.first_of[s]), int(self.tape.ends[s])
        if b - a > self.tape.long * self.hop:
            a = int(self.rng.integers(a, b - self.tape.long * self.hop))
            b = a + self.tape.long * self.hop
        self.at[e], self.end[e], self.age[e], self.asked[e], self.was[e], self.said[e] = a, b, 0, self.tape.ask(self.rng), 0.0, 0.0
        far = self.hop * self.later
        some = self.fit[np.linspace(0, len(self.fit) - 1, 64).astype(int)]                           # how much these numbers usually change in that time
        room = np.asarray(self.tape.ends)[some] - self.first_of[some] - far
        t = np.concatenate([self.first_of[some] + (room * k / 4).astype(int) for k in range(4)])
        ask = np.broadcast_to(self.asked[e], (len(t), 3, SAID))
        self.usual[e] = np.sqrt(np.square(self.tape.track(t + far, ask) - self.tape.track(t, ask)).mean(0)) + 1e-3

    def moment(self):
        for e in np.nonzero(self.new)[0]:
            self.begin(e)
        n, k, started = np.arange(len(self.at)), self.age % (self.later + 1), self.new
        now = self.was[n, k] = np.asarray(self.tape.track(self.at, self.asked), np.float32)
        then = (self.age + 1) % (self.later + 1)
        due = (self.age >= self.later)[:, None]
        came = np.clip((now - self.was[n, then]) / (2 * self.usual), -1, 1) * due
        said = self.said[n, then] * due
        r = (np.abs(came) - np.abs(said - came)).mean(1).astype(np.float32)
        obs = dict(self.tape.look(self.at), told=np.concatenate([now, came, said, self.said[n, (self.age - 1) % (self.later + 1)] * (self.age > 0)[:, None]], 1))
        self.new = self.at + self.hop >= self.end
        return dict(obs=obs, r=r, cost=None, ended=self.new, started=started, awake=~self.new, legal=None)

    def send(self, a, awake):
        v = a / 3 - 1
        self.said[np.arange(len(a)), self.age % (self.later + 1)] = np.sign(v) * np.abs(v) ** 1.4

    def recv(self):
        self.at, self.age = self.at + self.hop, self.age + 1
        return self.moment()

    def close(self):
        pass


if __name__ == "__main__":
    for kind in KINDS:
        try:
            d = recording(kind, sys.argv[1])
            print(kind, {k: v.shape for k, v in d.items() if v.ndim}, flush=True)
        except Exception as e:                                                                       # noqa: BLE001  (without this recording the mind lives in the other worlds)
            print(f"{kind} could not be fetched: {e!r}"[:300], flush=True)
