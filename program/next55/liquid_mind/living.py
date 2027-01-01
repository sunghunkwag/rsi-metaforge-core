"""Living things as biologists have written them down, tended by hand: the clock of a cell, a signal on its way inward, a yeast that ferments, a virus in a body, an epidemic. Every one of them is a model from a
published article, of which the curators of BioModels (EMBL-EBI, public domain) have seen that it does what the article says; it really runs, in the simulator libRoadRunner (Apache-2.0).

The instruments show how much there is of everything. Under the hands lie some of the rates and constants of this living thing, taken by chance: every move turns them a little further, up to some ten times
more or less than they were. How fast time runs is another matter in every one of them. Nothing is to be gained here.

    fetch.py brings the models, tries once whether they run, and writes down what can be turned in them and how long it takes until something happens.
"""
from __future__ import annotations

import functools
import gzip
import importlib.util
import io
import json
import multiprocessing as mp
import os
import signal
import tarfile
import time
import zlib

import numpy as np

from .records import place

MODELS = "https://ftp.ebi.ac.uk/pub/databases/biomodels/releases/latest/BioModels_Database-r31_pub-sbml_files.tar.bz2"
JOINTS, SHOWS = 6, 160                  # how many of its constants lie under the hands, and the most things that are shown
PATIENCE = 4000                         # steps the simulator may take in one moment; what needs more has broken down


def load(text: str):
    """A model as it runs, all its constants within reach."""
    import roadrunner
    roadrunner.Logger.setLevel(roadrunner.Logger.LOG_FATAL)
    alive = roadrunner.RoadRunner(roadrunner.RoadRunner.getParamPromotedSBML(text))
    alive.integrator.maximum_num_steps = PATIENCE
    return alive


def told(alive, shows: list) -> np.ndarray:
    """How much there is of everything. shows: places among the substances, and among the other quantities that change."""
    return np.concatenate([alive.model.getFloatingSpeciesConcentrations()[shows[0]], alive.model.getGlobalParameterValues()[shows[1]]]) if shows[1] else alive.model.getFloatingSpeciesConcentrations()[shows[0]]


# ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- done once by the program
def look(name: str, text: str) -> dict | None:
    """Whether it runs, what can be turned in it, what changes, and after which times something has happened."""
    dice, alive = np.random.default_rng(zlib.crc32(name.encode())), load(text)
    everything = lambda: np.concatenate([alive.model.getFloatingSpeciesConcentrations(), alive.model.getGlobalParameterValues()])
    usual, many, knobs = np.array(alive.model.getGlobalParameterValues()), len(alive.model.getFloatingSpeciesConcentrations()), []
    for i in np.flatnonzero(np.isfinite(usual) & (usual != 0)).tolist():
        try:
            alive.model.setGlobalParameterValues([i], [usual[i] * 1.5])
            if alive.model.getGlobalParameterValues()[i] == usual[i] * 1.5:
                knobs.append(i)
        except (RuntimeError, ValueError):
            pass
    marks, times, changes, took = np.concatenate([[0.], np.geomspace(1e-4, 1e7, 56)]), [], 0, []
    for turned in (False, True, True):                                                         # as it was written down, and as others might find it
        alive.resetToOrigin()
        if turned and knobs:
            some = dice.permutation(knobs)[:JOINTS].tolist()
            alive.model.setGlobalParameterValues(some, (usual[some] * 10 ** dice.uniform(-.5, .5, len(some))).tolist())
        seen = [everything()]
        for t, to in zip(marks, marks[1:]):
            began = time.perf_counter()
            try:
                alive.simulate(t, to, 2)
            except RuntimeError:
                break
            seen.append(everything())
            took.append(time.perf_counter() - began)
            if took[-1] > .1:                                                                  # what never comes to rest would take for ever from here on
                break
        seen = np.nan_to_num(np.array(seen))
        wide = seen.max(0) - seen.min(0)
        moves = wide > 1e-3 * np.abs(seen).max(0) + 1e-30                                      # half of the way from where it began to where it was farthest from there
        first = (np.abs(seen - seen[0]) > .5 * np.abs(seen - seen[0]).max(0)).argmax(0)
        times, changes = times + marks[first[moves & (first > 0)]].tolist(), changes | moves
    changes = np.flatnonzero(changes)
    knobs = [k for k in knobs if k + many not in changes]
    shows = [changes[changes < many][:SHOWS].tolist(), (changes[changes >= many] - many)[:SHOWS // 4].tolist()]
    if len(knobs) < 2 or len(shows[0]) + len(shows[1]) < 2 or not times or np.median(took) > .004:
        return None
    return {"knobs": knobs, "shows": shows, "times": np.quantile(times, np.linspace(.05, .95, 8)).tolist()}


def within(seconds: int, name: str, text: str) -> dict | None:
    """The same. If it takes longer, this process ends."""
    signal.alarm(seconds)
    try:
        return look(name, text)
    finally:
        signal.alarm(0)


def bring(folder: str, get, hands: int = 2) -> dict:
    """The models that run, each in a file of its own under `folder`/cell, and what is to be known of them."""
    book, texts = {}, {}
    try:
        with tarfile.open(fileobj=io.BytesIO(get(MODELS, 0, 16 * 10 ** 6)), mode="r|bz2") as f:    # those that the curators have tried come first
            for m in f:
                name = os.path.basename(m.name)
                if "/non_curated" in m.name:
                    break
                if m.isfile() and name.startswith("BIOMD") and name.endswith(".xml"):
                    texts[name[:-4]] = f.extractfile(m).read().decode("utf-8", "replace")
    except (tarfile.TarError, EOFError):
        pass
    with mp.get_context("spawn").Pool(hands, maxtasksperchild=40) as pool:                     # some never come to an end, and some take their helper with them
        asked = {k: pool.apply_async(within, (20, k, v)) for k, v in texts.items() if len(v) < 4 * 10 ** 6}
        for k, answer in asked.items():
            try:
                about = answer.get(timeout=30)
            except Exception:                                                                  # noqa: BLE001 - whatever is wrong with it, it is left out
                continue
            if about:
                with gzip.open(f"{folder}/cell/{k}.xml.gz", "wt", encoding="utf-8") as f:
                    f.write(texts[k])
                book[k] = about
        pool.terminate()
    return book


# ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- the worlds
@functools.lru_cache(1)
def _book(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def cells() -> dict:
    path = f"{place()}/cell/book.json"
    return {"cell": [f"cell/{k}" for k in sorted(_book(path))]} if place() and os.path.exists(path) and importlib.util.find_spec("roadrunner") else {}


class Cell:
    """One of them. The knobs stand where they were turned to."""

    def __init__(self, text: str, about: dict, seed: int):
        self.alive, self.about, self.dice, self.joints = load(text), about, np.random.default_rng(seed), min(JOINTS, len(about["knobs"]))
        self.usual = np.array(self.alive.model.getGlobalParameterValues())
        self.begin()

    def begin(self):
        d = self.dice
        self.alive.resetToOrigin()
        self.under = d.choice(self.about["knobs"], self.joints, replace=False).tolist()
        self.knob, self.reach, self.turn = d.uniform(-1, 1, self.joints), d.uniform(.2, 1.2, self.joints), d.uniform(.05, .5, self.joints)
        self.t, self.tick = 0., self.about["times"][d.integers(len(self.about["times"]))] * np.exp(d.uniform(-3, -1))
        self.last = self.look()

    def look(self) -> np.ndarray:
        return np.concatenate([told(self.alive, self.about["shows"]), self.knob])

    def step(self, move: np.ndarray) -> bool:
        """One tick; true if it broke down and another stands in its place."""
        self.knob = np.clip(self.knob + self.turn * np.nan_to_num(move), -1, 1)
        try:
            self.alive.model.setGlobalParameterValues(self.under, (self.usual[self.under] * 10 ** (self.knob * self.reach)).tolist())
            self.alive.simulate(self.t, self.t + self.tick, 2)
            self.t, self.last = self.t + self.tick, self.look()
            if np.isfinite(self.last).all():
                return False
        except RuntimeError:
            pass
        self.begin()
        return True


class Cells:
    players, turns, buttons = 1, False, 0

    def __init__(self, name: str, seeds: list, dice: np.random.Generator):
        name = name.partition("/")[2]
        with gzip.open(f"{place()}/cell/{name}.xml.gz", "rt", encoding="utf-8") as f:
            text = f.read()
        self.cells = [Cell(text, _book(f"{place()}/cell/book.json")[name], s) for s in seeds]
        self.joints = self.cells[0].joints

    def sight(self):
        return {"instruments": np.stack([c.last for c in self.cells]).astype(np.float32)}

    def start(self):
        z = np.zeros(len(self.cells), np.float32)
        return self.sight(), z, z.copy(), z.astype(bool), z.astype(bool), None

    def step(self, moves: np.ndarray):
        z = np.zeros(len(self.cells), np.float32)
        ended = np.array([c.step(m) for c, m in zip(self.cells, moves)])
        return self.sight(), z, z.copy(), ended, z.astype(bool), None

    def close(self):
        self.cells = []
