"""Machines that are read and written as bytes. In front stands always the same terminal, a sheet of symbols and a keyboard; behind it a real machine that takes a line and answers it: the Python
interpreter, the checking machine of Metamath, a program that knows molecules, a simulator of electric circuits. Each runs in a process of its own behind a fence (see `fenced.py`).

A keyboard is free, or somebody who knows the machine sits at it and types what people once wrote for it; then the hand of the mind is led, as with the robot arm. But before a session is over the hand is
let go, mostly for its last key or two, sometimes long before its end, and what was begun has to be brought to its end alone. Nothing is to be gained, except where the machine itself has a word for success:
a proof that it accepts.
"""
from __future__ import annotations

import functools
import glob
import importlib.util
import json
import os
import platform
import select
import subprocess
import sys

import numpy as np

from .forks import holds
from .records import place

ROWS, COLS, LONGEST = 16, 64, 160
KEYS = [chr(c) for c in range(32, 127)] + ["\n", "\b"]
KINDS = ("python", "proofs", "chemistry", "circuits")
HERE = os.path.dirname(os.path.abspath(__file__))


def needs(kind: str):
    """What a machine reads before its fence is closed; None if that is not there."""
    if platform.system() != "Linux" or platform.machine() != "x86_64":                         # the fence is written for this kernel
        return None
    if kind == "proofs":
        found = [f"{place()}/proofs/set.mm", os.path.dirname(os.path.dirname(HERE))]
        return found if os.path.exists(found[0]) and os.path.exists(f"{found[1]}/rsi6/kernel/metamath.py") else None
    if kind == "chemistry":
        spec = importlib.util.find_spec("rdkit")
        return [os.path.dirname(os.path.dirname(spec.origin))] if spec else None
    if kind == "circuits":
        return sorted(glob.glob("/usr/lib/*/libngspice.so*"))[:1] or None
    return []


@functools.lru_cache(2)
def _pages(path: str) -> list:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def book(kind: str) -> list:
    """What people wrote for a machine: sessions, each with what it is about and its lines."""
    path = f"{place()}/{kind}/book.json"
    return _pages(path) if place() and os.path.exists(path) else []


@functools.cache
def works(kind: str) -> bool:
    """Tried once: a machine around which this kernel puts no fence does not answer."""
    machine = Fenced(kind, 1)
    answer = machine.tell("b0 " + (book(kind)[0][0] if kind == "proofs" else ""))
    machine.close()
    return answer is not None


def machines() -> dict:
    """Family -> names of the machines that are there, with a free keyboard and with somebody at it."""
    out = {}
    for kind in KINDS:
        if needs(kind) is not None and (kind != "proofs" or book(kind)) and works(kind):
            out[kind] = [f"machine/{kind}"] + ([f"machine/{kind}/led"] if book(kind) else [])
    return out


class Fenced:
    """This side of the fence: tells a machine a line and waits for its answer, but not for long."""

    def __init__(self, kind: str, seed: int):
        self.job = subprocess.Popen([sys.executable, "-s", "-S", "-P", f"{HERE}/fenced.py", kind, str(seed), *needs(kind)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd="/",
                                    env={"PYTHONHASHSEED": str(seed % 2 ** 32), "LC_ALL": "C.UTF-8"}, bufsize=0)
        self.rest, self.ready = b"", False

    def _hear(self, wait: float):
        while b"\n" not in self.rest:
            if not select.select([self.job.stdout], [], [], wait)[0]:
                return None
            more = os.read(self.job.stdout.fileno(), 1 << 16)
            if not more or len(self.rest) > 1 << 20:
                return None
            self.rest += more
        line, _, self.rest = self.rest.partition(b"\n")
        try:
            return json.loads(line)
        except ValueError:
            return None

    def tell(self, text: str):
        """None: it gave no answer, and it never will."""
        try:
            if not self.ready:
                self.ready = self._hear(60) is not None
            self.job.stdin.write(text.encode("latin-1", "replace") + b"\n")
            got = self._hear(3)
        except OSError:
            got = None
        if not isinstance(got, dict) or "text" not in got:
            self.close()
            return None
        return got

    def close(self):
        self.job.kill()
        self.job.wait()
        for pipe in (self.job.stdin, self.job.stdout):
            try:
                pipe.close()
            except OSError:
                pass


class Terminal:
    """A sheet of symbols with a cursor, a keyboard, and what stands behind it."""
    players, turns, joints, buttons = 1, False, 0, len(KEYS)

    def weighs(self) -> float:
        """Megabytes that the machines hold."""
        return sum(holds(x.job.pid) for x in self.jobs if x is not None)

    def __init__(self, name: str, seeds: list, dice: np.random.Generator):
        _, self.kind, *led = name.split("/")
        self.led, self.n, self.seeds, self.dice, self.book = bool(led), len(seeds), seeds, [np.random.default_rng(s) for s in seeds], book(self.kind)
        self.own = self.kind in ("python", "circuits")                                         # a process for every body, or one for all of them
        self.jobs = [Fenced(self.kind, s) for s in (seeds if self.own else seeds[:1])]
        self.used, self.done, self.did = [False] * len(self.jobs), np.zeros(self.n, bool), np.full(self.n, -1)
        self.chars, self.colours, self.cursor = np.full((self.n, ROWS, COLS), 32, np.uint8), np.zeros((self.n, ROWS, COLS), np.uint8), np.zeros((self.n, 2), int)
        self.line, self.todo = [""] * self.n, [""] * self.n
        self.last, self.time = np.zeros(self.n, int), np.zeros(self.n, int)                    # with how many keys to go the hand is let go, and how many keys it may use from there on

    @property
    def lent(self) -> np.ndarray:
        """Whose next key somebody else will press."""
        return np.array([self.led and (bool(over) or len(todo) > last) for over, todo, last in zip(self.done, self.todo, self.last)])

    # -- the sheet
    def write(self, i: int, text: str, colour: int):
        row, col = self.cursor[i]
        for c in text:
            if c == "\n" or col == COLS:
                row, col = row + 1, 0
                if row == ROWS:                                                                # the sheet is full: its lower half moves up
                    for sheet, blank in ((self.chars, 32), (self.colours, 0)):
                        sheet[i, :ROWS // 2], sheet[i, ROWS // 2:] = sheet[i, ROWS // 2:].copy(), blank
                    row = ROWS // 2
                if c == "\n":
                    continue
            self.chars[i, row, col], self.colours[i, row, col] = ord(c) if 32 <= ord(c) < 127 else 63, colour
            col += 1
        self.cursor[i] = row, col

    def sight(self):
        at = np.stack([self.cursor[:, 0], np.minimum(self.cursor[:, 1], COLS - 1)], 1)
        return {"tty": (self.chars.copy(), self.colours.copy(), at)}

    # -- what stands behind it
    def tell(self, i: int, what: str, text: str) -> tuple:
        k = i if self.own else 0
        got = self.jobs[k].tell(f"{what}{0 if self.own else i} {text}")
        if got is None:                                                                        # it ran on without end, or broke down
            self.jobs[k] = Fenced(self.kind, self.seeds[k])
            self.used[k] = False
            if not self.own:
                self.done[:] = True
            return 0., True
        self.used[k] = True
        self.write(i, got["text"], 2)
        self.write(i, got["prompt"], 3)
        return float(got["gain"]), bool(got["ended"])

    def begin(self, i: int):
        """A new machine, or a new thing to do with it."""
        if self.own and self.used[i]:
            self.jobs[i].close()
            self.jobs[i], self.used[i] = Fenced(self.kind, self.seeds[i]), False
        self.chars[i], self.colours[i], self.cursor[i], self.line[i], self.todo[i] = 32, 0, 0, "", ""
        about = ""
        if self.book:
            about, lines = self.book[self.dice[i].integers(len(self.book))]
            self.todo[i] = "".join(x + "\n" for x in lines) if self.led else ""
            if self.led:
                self.last[i] = min(int(1 / (1 - self.dice[i].random())), len(self.todo[i]))
                self.time[i] = 4 * self.last[i] + 4
        self.tell(i, "b", about)

    def press(self, i: int, key: str) -> tuple:
        if key == "\n":
            line, self.line[i] = self.line[i], ""
            self.write(i, "\n", 7)
            return self.tell(i, "t", line)
        if key == "\b":
            if self.line[i]:
                self.line[i] = self.line[i][:-1]
                row, col = self.cursor[i]
                row, col = (row, col - 1) if col else (max(row - 1, 0), COLS - 1)
                self.chars[i, row, col], self.colours[i, row, col], self.cursor[i] = 32, 0, (row, col)
        elif len(self.line[i]) < LONGEST:
            self.line[i] += key
            self.write(i, key, 7)
        return 0., False

    # -- as every engine
    def start(self):
        for i in range(self.n):
            self.begin(i)
        z = np.zeros(self.n, np.float32)
        return self.sight(), z, z.copy(), z.astype(bool), z.astype(bool), None

    def step(self, moves: np.ndarray):
        gain, ended, cut = np.zeros(self.n, np.float32), np.zeros(self.n, bool), np.zeros(self.n, bool)
        self.did = np.full(self.n, -1)
        for i in range(self.n):
            if self.done[i]:
                self.done[i] = False
                self.begin(i)
                continue
            if self.led and len(self.todo[i]) > self.last[i]:
                key, self.todo[i] = self.todo[i][0], self.todo[i][1:]
                self.did[i] = KEYS.index(key)
            elif moves[i] < 0:                                                                 # the hand has been let go just now, and has not yet moved by itself
                continue
            else:
                key = KEYS[int(moves[i])]
                self.time[i] -= 1
            gain[i], ended[i] = self.press(i, key)
            cut[i] = self.led and self.time[i] <= 0
        self.done |= ended | cut
        return self.sight(), gain, np.zeros(self.n, np.float32), ended, cut, None

    def close(self):
        for job in self.jobs:
            job.close()
