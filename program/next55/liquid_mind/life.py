"""One mind in a few hundred bodies at once: the seats, the worlds they are in, the moments, and everything that has to be kept so that the life can go on exactly where it stopped.

In every round some of the packs move by one moment; worlds that are slow to compute move less often, so that nobody waits for them. Every pack writes stretches of T moments of its own. After a few
rounds, a chapter, the slow weights learn from the stretches that were finished and from older ones, while the next worlds are opened beside them.

Half of the bodies have goals of their own, latents just beyond what they can reach. Where a world takes several players, the mind plays itself, and now and then what it was some time ago.
Where the futures of one life have parted, what each hand has brought, copy against copy, becomes a habit of that visit (`habits.py`). Where a body with joints tries its hands out for real, its copies stay one instead, and
try them out twice as often from the one place where they stand.
"""
from __future__ import annotations

import contextlib
import json
import os
import pickle
import time

import numpy as np
import torch
import torch.nn.functional as F

from .ahead import AFTER_END, FADE, FRESH, GHOSTS, LOOK, NEARER, REACH, called_for, carried, changes, go, hands_do, held, how_good, still_to_show
from .course import settle
from .errands import Errands
from .crew import Crew, Gone, machine, tidy
from .grasp import LOUD, NAMES, PARTS, REST, ROWS, Eyes, Grasp, does, grasp_all, numbers, pack_whole, still_true
from .habits import PAID, Habit, Sheet, pressed, word, words
from .learn import WEIGHTS, Learner, fade_of, news_of
from .kinds import AT_FIRST, BY_HAND, Courses, Kinds
from .library import AGED, DOUBT, Library, lead
from .looks import Looks
from .memory import HALVES, PER_LEVEL, STATE, T, Memory, fold, glimpse, mended, pack, rows_of_buttons, rows_of_joints, sort_pressed, thin, unpack
from .mind import CODE, DEED, DEEP, EVER, GIVE, GIVEN, KEYS, KNOT, LAGS, LATE, LEVELS, LINKS, MINE, N, OFFER, PAIRS, PLASTIC, READ, SHEET_OF, SHEETS, SHOWS, SIDES, SIGHT, SIGN, SLOTS, TAU, VALUES, WAY, WAYS, WORDS, Mind
from .push import Pushers
from .scent import HOLDS, blank, smell
from .scouts import Scouts
from .forage import ENOUGH as TOLD, Nose
from .skills import Skills
from .ways import DIARY, Ways
from .notes import KINDS, Notes
from .places import Places
from .bodies import MET
from .practice import CAME
from .wires import MOST as WIDEST
from .worlds import EDGE, FINGERS, PIECE, TURNS, WHERE, WHOLE, WHOLES, Split, beyond, catalog, kind_of, usually

PIECES, SIGHTS = 24, 256                # new pieces a body reads in one moment, and the most a sight may have
LONGEST = 4096                          # moments after which a level ends its step, whatever it expects; and after which a visit ends
ROUNDS = 32                             # rounds of a chapter
STACK, PROPOSED = 8, 4                  # skills that may have called one another at the same time; and how many chance proposes before one is called
DEPTH = 1.5                             # inner steps a moment has time for, on average; thinking has a price that rises and falls until this comes out
FOREIGN = 3                             # so many of the ghosts that find goals carry a stretch of moves through that some body has made; the others hold on to something
COURSES, EVERY = 12, 8                  # bodies for which a whole course is settled at once, every so many rounds
ELDERS, SINCE = 4, 250                  # earlier selves that are kept, and how many updates lie between them
MOST = 30000                            # free fingers over all moments of a part of an update, for the sake of memory
SLOW = .25                              # seconds one moment of a pack may take
ALWAYS = 1000.                          # megabytes that those worlds that take much may have however little memory is free
MANY = 24                               # worlds that a family needs for a full share of the life
ALIKE = .25                             # hands whose worth by habit lies no farther apart than this, in spreads of what copies get, are chosen by what ghosts foresee
HEEDS, ENOUGH = .9, 16                  # the share of the packs that choose by what came of hands that were tried out for real; and how often they are tried out where that only teaches what a hand does
FLIGHTS, NEAR = 4, 128                  # packs that may be on a long way at one time, before anybody has a seat in them; and how many moments are no long way
AHEAD, STOCK = 2, 4                     # updates that lie before the pushers at any time; and for how many updates stretches just lived may wait
CHOICE = .9                             # in so many of the packs in which hands are tried out the mind itself chooses which kinds of them; in the others the rule written by hand stays, as a yardstick and as the way back
LIBRARY = .05                           # the share of its time in which the mind tries what it has learned elsewhere on what it has just lived
SOON, OF_ONE = LOOK // 2, 2              # copies that stay one try hands out after so many moments, and carry the best through as long; and so many of them have a turn at it: that costs what four cost that go separate ways
NEVER = 1 << 40                         # an age that no body comes to
SPELL = 60.                             # seconds a scout stays in one world
DRILL, SEEK = 50., 8.                   # seconds a body practises in one go; and seconds it may take to find out how a body is wired
MAPS = 32e6                             # bytes that all maps of scouts may take
GATHER, LEFT = 5., 64                   # seconds it may take to bring the futures of one life together again, and four times as many for all of them after a chapter; megabytes that may be lost over it
ASIDE = 60                              # chapters between two checkpoints that are laid aside


def called_by(told: np.ndarray) -> np.ndarray:
    """How far each of these joints should be turned after all that is known of it, (joints, 3) as in the table of what fingers have brought: the turn that promises most, weaker where it promises less."""
    v = np.asarray(VALUES, np.float32)
    worth = told[:, :1] * v + told[:, 1:2] * v * v + told[:, 2:3] * np.abs(v)
    return v[worth.argmax(1)] * np.sqrt(np.maximum(worth.max(1), 0))


def seldom(p: dict) -> int:
    """In so many moments of a pack hands are tried out once: the longer that took, the more seldom, for all the others wait. But as long as nothing can be said of the hand, one time comes after the other."""
    return (SOON if p["stays"] else LOOK) * (1 + (min(int(4 * p.get("late", 0.) / (LOOK * SLOW)), 7) if p["often"] >= PARTS else 0))


class Life:
    learners = Pushers
    seekers = 2                         # so many processes may find out at the same time how a body is wired
    parting = .25                       # so many of the packs whose copies could stay one go separate ways all the same
    tells = False                       # whether it is written down what every hand has brought that was tried out, and where it has led: nobody learns from it, but aside.py can read how well it was foreseen

    def __init__(self, seats: int = 224, seed: int = 0, room: float = 1.5e9, batch: int = 64, again: float = 3, workers: int = 4, device: str = "cpu", devices: list | None = None, leave: float = 2200, scouts: int = 0, drill: int = 0):
        """batch: stretches in one update; again: how often a stretch is learned from once more, on average, after it was new, or 0 for as often as the machine allows; device: where the mind lives;
        devices: where it learns, one process for each; leave: megabytes of memory that new worlds leave to others; scouts: processes that go ahead of it;
        drill: processes in which the bodies it has met practise."""
        torch.manual_seed(seed)
        self.cfg = {"seats": seats, "seed": seed, "room": room, "batch": batch, "again": again, "leave": leave, "scouts": scouts, "drill": drill}
        self.device = torch.device(device)
        self.mind = Mind().to(self.device)
        self.pushers = self.learners(self.mind, seed, devices=devices)
        self.memory = Memory(room)
        self.dice = np.random.default_rng([seed, 11])
        self.count = {"chapter": 0, "round": 0, "moments": 0, "visits": 0, "seconds": 0., "packs": 0, "price": .02, "elders": 0, "form": 12, "aside": 0}
        self.skills, self.library, self.ways, self.looks, self.elders, self.beside = Skills(), Library(), Ways(), Looks(), {}, {}    # beside: seat -> plastic connections from the library that are kept going beside those the body uses
        self.done = np.zeros((256, KNOT + 1), np.float32)                                      # stretches of moves that were lately made somewhere, and how long they took
        self.times = {}                                                                        # family -> [visits, moments, weighed by what they cost]; name -> visits
        self.known = {}                                                                        # name -> players; family -> seconds a step of one body takes, megabytes a world takes
        self.bold = {}                                                                         # family -> how far away a goal may lie there
        self.homes = {}                                                                        # family -> helpers that have its engine
        self.usual = {}                                                                        # name -> family, and what a step usually takes there, where nothing was ever gained otherwise; 0 for all others
        self.scouted = {}                                                                      # name -> what scouts have done there: family, whether they can go there at all, their map, how often they went, how often in a row in vain, and how many moments they have lived
        self.been = {}                                                                         # name -> family, whether the body had joints, pieces of its sight, fingers: worlds with one body in which it has been
        self.bodies = {}                                                                       # name -> what is kept of a body that has joints and nothing but readings: its hand, by what it is known, and how it has practised
        self.packs, self.fresh, self.workers = [], [], workers
        self.most = seats                                                                      # so many bodies may be about; there can be more seats than that, from another machine
        self._rooms()

    def put(self, x: np.ndarray) -> torch.Tensor:
        """To where the mind lives."""
        return torch.from_numpy(x).to(self.device)

    # -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- seats
    def _rooms(self):
        """What belongs to the running program and not to the life."""
        b = self.cfg["seats"]
        self.hands = self.workers + 1                                                          # one helper more, because now and then one of them is being emptied
        self.catalog, self.crew, self.coming, self.going, self.sealed = catalog(), Crew(self.hands, b, PIECES), [], [], None    # going: litters that are being gathered
        self.flying = []                                                                       # packs that still go a long way to where the mind has been before: they take no seats until they have come
        self.scouts, self.errands = Scouts(self.cfg.get("scouts", 0)), Errands()
        self.made, self.hush, self.taught_from = [], False, 0                                  # what the pushers have told since the last chapter; whether they get nothing more for now; and from how many stretches they have learned in this one
        self.now = self.crew.now
        self.homes = {f: list(dict.fromkeys(h % self.hands for h in v)) for f, v in self.homes.items()}    # another machine may have had more of them
        if not hasattr(self, "seat"):
            self.seat, self.paper = self._blank_seat(), self._blank_paper()
            self.state, self.places, self.lies = self.mind.start(b, self.device), Places(b, self.device), [Notes(b, self.device, *kind) for kind in KINDS]
        self.again, self.ended, self.signs_of = Learner(self.mind, self.cfg["seed"]), [], {}
        self.leave, self.brink = self.cfg["leave"], 1000.                                                # megabytes that new worlds leave free; and so few that something has to go at once
        self.ram, self.spare = machine()[1] - self.leave, 600.                                 # megabytes the worlds may take, and what a helper may hold beyond what its worlds need
        at = {"device": self.device}
        self.weigh = torch.tensor(WEIGHTS, **at)
        self.codes, self.signs, self.paid = torch.zeros(0, WORDS, **at), torch.zeros(0, SIGN, **at), torch.zeros(0, PAID, **at)
        self.feats, self.touched, self.does = torch.zeros(0, SIDES, LAGS, N, **at), torch.zeros(0, dtype=torch.bool, **at), torch.zeros(0, LAGS, MINE, **at)
        self.seen, self.x, self.y = torch.zeros(b, SIGHTS, SLOTS + GIVE, **at), torch.zeros(b, SIGHT, **at), torch.zeros(LEVELS, b, N, **at)
        self.own, self.eyes = torch.zeros(LEVELS, b, MINE, **at), Eyes(b, SIGHTS)              # what the eye by itself shows in the slots kept for the hand; and what is seen through the hand

    def _blank_seat(self) -> dict:
        b, f = self.cfg["seats"], np.float32
        whole = {"visit": -1, "k": 0, "age": 0, "t": 0, "sights": 1, "fingers": 0, "joints": 0, "base": 0, "part": 0, "twin": -1, "who": 0, "high": 0}
        return {**{k: np.full(b, v) for k, v in whole.items()}, "last": np.full((b, 1 + LATE), -1), "turn": np.full((b, TURNS), 4, np.uint8), "turned": np.full((b, LATE, TURNS), 4, np.uint8),
                "clock": np.zeros(b, f), "lives": np.zeros(b, f), "then": np.zeros(b, f), "dead": np.zeros(b, bool), "born": np.zeros(b, int),    # and at which age its present life began
                "masked": np.zeros(b, bool), "led": np.zeros(b, bool), "lent": np.zeros(b, bool), "flow": np.zeros((b, 2)), "square": np.zeros((b, 2)), "met": np.zeros((b, 2)), "lost": np.zeros((LEVELS, b), bool), "piece": np.zeros((b, SIGHTS, PIECE), np.uint8),
                "held": np.zeros((b, SIGHTS), bool), "where": np.zeros((b, SIGHTS, WHERE), f), "whole": np.zeros((b, WHOLES * WHOLE), f),    # pieces of the sight, and what all of it gave as a whole
                # skills that are under way, those within reach, and goals of its own
                "stack": np.zeros((b, STACK, KNOT), f), "left": np.zeros((b, STACK), f), "begun": np.zeros(b, bool), "offer": np.zeros((b, OFFER, KNOT), f), "offer_lasts": np.ones((b, OFFER), f),
                "offer_of": np.full((b, OFFER), -1), "run": np.zeros((LEVELS, b), f), "own": np.zeros(b, bool), "aim": np.zeros((b, N), f), "aim_left": np.zeros(b, f), "aimed": np.zeros(b, bool), "along": np.zeros(b, f), "bold": np.ones(b, f), **blank(b),
                "good": np.zeros(b, f),                                                        # how good it is to be where the chosen ghost has come to
                "firm": np.zeros(b, f),                                                        # for how many moments a hand that was tried out is still carried through
                "course": np.full((b, LOOK), -1), "beat": np.zeros(b, int),                    # of a hand that changes on the way: which finger it presses in every moment, and which of these moments is now
                # how long a moment lasted lately, and what was seen moving in the last one
                "pace": np.ones(b, f), "moved": np.zeros((b, SIGHT), f),
                # what chance favours, of the buttons and of the turns of every joint, and for how much longer
                "luck": np.zeros((b, FINGERS), f), "luck_left": np.zeros(b, f), "sway": np.zeros((b, TURNS, len(VALUES)), f), "sway_left": np.zeros((b, TURNS), f)}

    def _blank_paper(self) -> dict:
        """Where every body writes down the stretch it is in."""
        b, f = self.cfg["seats"], np.float32
        w = {k: np.zeros((T, b), v) for k, v in (("count", np.int64), ("round", np.int64), ("dt", f), ("gain", f), ("cost", f), ("raw", f), ("ended", bool), ("jump", bool), ("sure", bool), ("acts", bool), ("lent", bool), ("logp", f),
                                                 ("finger", np.int32))}
        w.update(index=np.zeros((T, b, PIECES), np.int16), piece=np.zeros((T, b, PIECES, PIECE), np.uint8), whole=np.zeros((T, b, WHOLES * WHOLE), f), err=np.zeros((T, b, LEVELS), f), tick=np.zeros((T, b, LEVELS), bool),
                 deep=np.zeros((T, b), np.uint8), keen=np.zeros((T, b), f), asked=np.zeros((T, b), bool), apt=np.zeros((T, b), f), brought=np.zeros((T, b), f), called=np.zeros((T, b), np.uint8), hit=np.zeros((T, b), bool), begun=np.zeros((T, b), bool), want=np.zeros((T, b, LEVELS, KNOT), f), aim=np.zeros((T, b, N), f),
                 turn=np.zeros((T, b, TURNS), np.uint8), drawn=np.zeros((T, b, TURNS), bool), free=np.zeros((T, b, FINGERS), bool), hand=np.zeros((T, b, FINGERS), np.int32))
        return w

    def free_seats(self) -> np.ndarray:
        free = np.flatnonzero(self.seat["visit"] < 0)
        return free[:max(0, self.most - len(self.seat["visit"]) + len(free))]

    # ------------------------------------------------------------------------------------------------------------------------------------------------------------------ coming and going
    def choose(self) -> tuple:
        """An unrelated world: a family with few bodies in it now and few moments so far, and in it a world seldom visited. A family of few worlds gets less: what one of its visits teaches the next is soon known by heart.
        The half of the families that takes more memory enters where there is room, and some room is always theirs alone, whatever the other half holds; else the mind would hardly ever live in robots, hands, societies and
        cells for as long as something else fills the machine. They enter by turns, what takes four times as much half as often, and none passes the one whose turn it is, or those that take most would never find room."""
        doors = {f: [n for n in names if self.times.get("! " + n, 0) < 3] for f, names in self.catalog.items()}    # helpers have died in the others time and again
        doors = {f: names for f, names in doors.items() if names}
        present = {f: sum(p["n"] for p in self.packs + self.coming + self.flying if p["family"] == f) for f in doors}
        takes, much, room = self.space(doors)
        total = sum(v[1] for f, v in self.times.items() if f in doors) + 1
        due = {f: (present[f] + 60 * self.times.get(f, (0, 0))[1] / total) / min(1., len(names) / MANY) ** .5 for f, names in doors.items()}
        first = min(much, key=lambda f: due[f] * takes[f] ** .5, default=None)
        family = min([f for f in doors if f not in much or f == first and takes[f] < room], key=lambda f: due[f] + self.dice.random())
        names = doors[family]
        return family, names[int(np.argmin([self.times.get(n, 0) + self.dice.random() * 1.5 for n in names]))]

    def space(self, doors) -> tuple:
        """What a pack of every family takes, which half of them takes more, and how much there is for these."""
        takes = {f: min(2 * self.known.get(f, (0, 0.))[1], .9 * ALWAYS) for f in doors}
        much = sorted(doors, key=takes.get)[(len(doors) + 1) // 2:]
        return takes, much, max(self.ram - self.crew.held.sum() - sum(p["ram"] for p in self.coming), ALWAYS - sum(p["ram"] for p in self.packs + self.coming + self.flying if p["family"] in much))

    def crossings(self) -> list:
        """Two worlds around one body: some pairs of those in which the mind has been, from families that have nothing in common, as far as one kind of hand reaches into both."""
        out, names = [], sorted(self.been)
        for _ in range(12 if len(names) > 1 else 0):
            one, other = (names[i] for i in self.dice.choice(len(names), 2, replace=False))
            (a, joints, sights, fingers), (b, joints_, sights_, fingers_) = self.been[one], self.been[other]
            if a != b and joints == joints_ and sights + sights_ <= SIGHTS and (not joints or fingers + fingers_ <= TURNS):
                out.append(f"both/{one}|{other}")
        return out

    def open(self, room: int) -> int:
        """Sends a helper to open a world, now and then one in which the mind goes back to where it has been farthest; how many bodies it will probably take."""
        busy, way, gone = {p["name"] for p in self.packs + self.coming + self.flying if p.get("back")}, None, {}
        family, name = self.choose()
        if len(self.flying) + sum(bool(p.get("back")) for p in self.coming) < FLIGHTS:
            way = self.ways.some(family, self.dice, busy)
        if way is not None:                                                                    # where something was gained all of them play, and try hands out for real; and half of them, each half the other's trial, go back within the visit
            name, plays = way["name"], bool(way["best"] > 0)
            returns = plays and bool(self.dice.random() < .5)
            way = {**way, "returns": returns}
            gone = {"chapter": self.count["chapter"], "name": name, "number": way["number"], "plays": plays, "returns": returns, "scout": way.get("scout", False), "hot": way["tries"] == 0, "over": way["over"], "best": way["best"], "long": len(way["ticks"])}
        players, (slow, ram) = way["players"] if way else self.known.get(name, 1), self.known.get(family, (.001, 30.))
        most = min(room, 32)
        if players > most:
            return 0
        worlds = int(np.clip(min(min(most, 24, max(.016 / slow, 2 * players)) // players, 120 / ram), min(2, most // players), 4))
        # a family stays with one helper, or with two if the first has too much to do: what its engine loads takes a lot of memory
        load = [sum(p["cost"] / p.get("stride", 1) for p in self.packs + self.coming + self.flying if p["hand"] == h) if h != self.sealed else 1e9 for h in range(self.hands)]
        homes, idle = self.homes.setdefault(family, []), int(np.argmin(np.array(load) + 1e-6 * np.array([sum(h in v for v in self.homes.values()) for h in range(self.hands)])))
        if not homes or (len(homes) < 2 and load[homes[0]] > 1.5 * load[idle] + .01):
            homes.append(idle)
        p = {"family": family, "name": name, "id": self.count["packs"], "hand": min(homes, key=lambda h: load[h]), "n": worlds * players, "cost": slow * worlds * players, "ram": ram * worlds,
             "back": way and way["number"], "gone": gone}
        self.count["packs"] += 1
        one = self.dice.random() < .5 or gone.get("plays")
        p["road"], litter = len(way["ticks"]) if way else 0, worlds if one and name not in self.ways.wild else 2    # one life with several futures; or two bodies that part once, among others
        p["seed"] = int(self.dice.integers(2 ** 31))
        p["term"], p["asked"] = self.crew.term[p["hand"]], self.crew.ask(p["hand"], "open", p["id"], name, worlds, litter if worlds > 1 else 0, p["seed"], most, SIGHTS, way,
                                                                       int(np.clip(.03 / max(p["cost"], 1e-6), 4, 64)), self.usual.get(name, (family, 0.))[1], True)
        self.coming.append(p)
        return p["n"] if p["road"] <= NEAR else 0                                              # whoever has a long way to go sits down later: the seats that are free now are for others

    def arrive(self, p: dict):
        s, b = self.seat, p["n"]
        at = p["at"] = self.free_seats()[:b]
        s["visit"][at] = np.arange(self.count["visits"], self.count["visits"] + b)
        self.count["visits"] += b
        for k in ("k", "age", "t", "clock", "lives", "dead", "flow", "square", "met", "held", "piece", "where", "whole", "high", "left", "stack", "begun", "born", "who", "aim", "aimed", "aim_left", "along", "usual", "trail", "scent", "foretold", "luck_left", "sway_left", "moved", "firm"):
            s[k][at] = 0
        for seat in at.tolist():
            self.beside.pop(seat, None)
        for k in ("sights", "fingers", "joints", "masked"):
            s[k][at] = p[k]
        s["last"][at], s["turn"][at], s["turned"][at], s["lost"][:, at], s["run"][:, at], s["course"][at] = -1, 4, 4, False, 0, -1
        s["where"][at, :p["sights"]] = p["where"]
        p["one"] = p["litter"] == p["worlds"]
        s["part"][at] = self.dice.integers(16, 40) + (0 if p["one"] else T * min(int(self.dice.geometric(.5)) - 1, 3))    # when those that were one go separate ways: within a stretch
        s["led"][at] = p.get("led", False)                                                     # here somebody else moves the hand, at least now and then, and the mind watches
        plays = p.get("gone", {}).get("plays", False)
        s["own"][at] = (self.dice.random(b) < .5) & ~s["led"][at] & (not plays)                # half of the bodies have goals of their own
        s["bold"][at], s["pace"][at] = self.bold.get(p["family"], 1.), 1
        players = np.arange(b) % p["players"]
        if p["players"] > 1 and self.elders and self.dice.random() < .5 and not plays:         # some of the players are what the mind was some time ago
            old = self.dice.permutation(p["players"])[:self.dice.integers(1, p["players"] // 2 + 1)]
            s["who"][at[np.isin(players, old)]] = self.dice.choice(sorted(self.elders))
        copies = np.flatnonzero(p["twin"] >= 0)                                                # of a litter: whom each of them follows until then; the first follows itself
        s["twin"][at], s["twin"][at[copies]] = -1, at[p["twin"][copies]]
        s["own"][at[copies]] = s["own"][at[p["twin"][copies]]]
        i = self.put(at)
        for k, v in self.mind.start(b, self.device).items():
            self.state[k][(slice(None), i) if k in PER_LEVEL else i] = v
        self.places.enter(i)
        for x in self.lies:
            x.enter(i)
        p["codes"], p["used"] = self.mind.newborn.detach().repeat(b * p["fingers"], LEVELS), torch.zeros(b * p["fingers"], device=self.device)
        p["feats"], p["touched"] = torch.zeros(b * p["fingers"], SIDES, LAGS, N, device=self.device), torch.zeros(b * p["fingers"], dtype=torch.bool, device=self.device)
        p["paid"] = torch.zeros(b * p["fingers"], PAID, device=self.device)                    # what the mind is told of what each of them has brought
        mark = self.dice.choice([-1., 1.], (b, p["fingers"], SIGN)).astype(np.float32)
        mark[copies] = mark[p["twin"][copies]]
        p["signs"] = self.put(mark).reshape(-1, SIGN)
        p["grasp"], p["sums"] = [None] * b, {g: Grasp(p["sights"], int(s["visit"][at[g]])) for g in np.unique(self._kin(p)[s["who"][at] == 0]).tolist()}    # by which code every body sees, and what each and its copies have seen their hand do
        p["habits"] = {g: Habit() for g in p["sums"] if not s["own"][at[g]]}                   # and what it has brought, where they play for points
        p["looks"], p["due"] = bool(p.get("looks") and not p["masked"] and not p.get("led") and not s["who"][at].any()), LOOK - 1    # whether hands are tried out for real, and when for the first time
        p["heeds"], p["often"] = bool(p["looks"] and p["habits"] and (self.dice.random() < HEEDS or plays)), 0    # whether what comes of it chooses the hand, and how often it was done
        p["kinds"] = self.kinds_for(p, self.dice.random() < CHOICE)
        p["sheets"] = self.sheets_for(p)                                                       # where hands are tried out what they bring is held by connections, and not by a habit
        self.stay(p)
        if p.get("reads") and p["splits"] and p["players"] == 1 and p["family"] != "crossed" and not p["masked"] and not p["led"]:
            it = self.bodies.setdefault(p["name"], {"family": p["family"], "joints": p["joints"], "spells": 0, "met": 0, "fits": True})
            it.update(reads=p["reads"], met=it["met"] + 1)
        p.update(t=0, last=self.count["round"], stride=1, steps=0, best=np.array([1e30, -1e30]), stale=0, windows=0, done=False, mark=(1.,), was=(1.,), rests=None, earned=(0., 1.), parted=0)
        self.remember(self.been, p)
        f, n = self.times.setdefault(p["family"], [0, 0.]), p["name"]
        f[0] += b
        self.times[n] = self.times.get(n, 0) + b
        self.crew.answer(self.crew.ask(p["hand"], "seat", p["id"], at))
        self.packs.append(p)

    @staticmethod
    def sheets_for(p: dict) -> dict:
        return {g: Sheet(p["fingers"], p["joints"]) for g in p["habits"]} if p["heeds"] and p["fingers"] <= FINGERS else {}

    def kinds_for(self, p: dict, may: bool) -> dict:
        """The mind may choose for itself what kinds of hands are tried out, where no hand has more fingers than it can hold and what may be pressed does not change from moment to moment."""
        return {g: (Kinds if p["joints"] else Courses)() for g in p["habits"]} if may and p["heeds"] and not p["masked"] and (p["joints"] or p["fingers"] > 1) and p["fingers"] <= FINGERS else {}

    def stay(self, p: dict):
        """Where all worlds of a pack hold copies of one body with joints, and it chooses for itself what it tries out, they stay one for as long as the visit lasts: all but some of them, for only where ways part is it seen what
        lasts."""
        p["stays"] = bool(p["kinds"] and p["sheets"] and p["joints"] and p["one"] and p["players"] == 1 and p["n"] > OF_ONE and p.setdefault("coin", self.dice.random()) >= self.parting)
        if p["stays"]:
            self.seat["part"][p["at"]] = NEVER
        elif (self.seat["part"][p["at"]] == NEVER).any():                                       # it had been thought that they would
            self.seat["part"][p["at"]] = self.dice.integers(16, 40)

    def go_apart(self, p: dict):
        """After all they go separate ways, a little later."""
        p["stays"], p["parted"], self.seat["part"][p["at"]] = False, int(self.seat["k"][p["at"][0]]), self.seat["age"][p["at"]] + self.dice.integers(1, 9)

    @staticmethod
    def _kin(p: dict) -> np.ndarray:
        """The same number for all copies of a body."""
        return np.where(p["twin"] >= 0, p["twin"], np.arange(p["n"]))

    @staticmethod
    def remember(been: dict, p: dict):
        if p["players"] == 1 and p["family"] != "crossed" and not p["masked"] and not p.get("led"):
            been[p["name"]] = p["family"], bool(p["joints"]), int(p["sights"]), int(p["fingers"])

    # -- bodies that are remembered
    def weighs(self) -> tuple:
        """What a gain and a cost are worth beside each other to a body that plays."""
        w = np.array(WEIGHTS)[0, :2] / self.mind.size[:2].cpu().numpy()
        return 1., float(w[1] / w[0])

    def laws(self) -> tuple:
        """By what laws hands that are held are tried out, in plain numbers (bodies.py: Still)."""
        return self.mind.sheet(), *(x.detach().double().cpu().numpy() for x in (self.mind.kind_worth, self.mind.kind_far))

    def errands_done(self):
        """What has been practised and found out beside the life since the last time, and what is to be done next. Nobody waits for any of it."""
        for (what, *about), told in self.errands.heard():
            if what == "practise":
                self._practised(self.bodies[about[0]], told)
                continue
            p = next((p for p in self.packs if p["id"] == about[0] and not p["done"] and p["term"] == self.crew.term[p["hand"]]), None)
            self.note(knows=isinstance(told, dict))
            if p is None or not p["stays"] or not p["looks"] or not isinstance(told, dict):
                continue
            kept = {f["body"]: {k: self.bodies[f["body"]][k] for k in ("hand", "body")} for f in told["found"]}
            before = next(iter(p["kinds"].values()), None), next(iter(p["sheets"].values()), None)    # what held hands have brought in this visit so far
            self.crew.answer(self.crew.ask(p["hand"], "guide", p["id"], kept, told["found"], self.weighs(), p["seed"], self.laws(), None if None in before else before))
            p["guide"] = told["found"][0]["body"]                                              # from now on it thinks and tries by itself, see Pack._think
        for p in self.packs:
            name = p["name"]
            if p["stays"] and p["looks"] and not p["road"] and "seed" in p and "sought" not in p and self.can(name) and not p["done"] and self.errands.about("find") < self.seekers:
                p["sought"] = True
                p.setdefault("lived", []).append((p["t"], MET / LOOK))                         # what others go through for it is as real as what comes of hands that are tried out
                self.errands.send(("find", p["id"]), SEEK, name, p["seed"], p["worlds"], {name: {k: self.bodies[name][k] for k in ("hand", "body", "known")}}, self.weighs(), SEEK)
        while self.errands.about("practise") < self.cfg.get("drill", 0) and machine()[1] > self.brink:
            name = self._who_practises()
            if name is None:
                break
            self.errands.send(("practise", name), DRILL, name, {k: v for k, v in self.bodies[name].items() if k in ("hand", "body", "known", "heavy") and v is not None}, DRILL, int(self.dice.integers(2 ** 31)), self.weighs())

    def can(self, name: str) -> bool:
        """Whether a body has learned something at home that is worth remembering: whether it brings clearly more there now than when it began."""
        b = self.bodies.get(name, {})
        return "hand" in b and b["rate"] > sum(b["first"])

    def _who_practises(self) -> str | None:
        """Whoever has practised least, as long as it still gets better; one that does not has to wait longer and longer."""
        busy = {key[1] for key in self.errands.out if key[0] == "practise"}
        can = [n for n, b in self.bodies.items() if b["fits"] and n not in busy]
        return min(can, key=lambda n: (self.bodies[n]["spells"] * 2 ** min(self.bodies[n].get("vain", 0), 6), -self.bodies[n]["met"])) if can else None

    def _practised(self, b: dict, told):
        """What a spell of practice has brought. Where a body cannot be practised at all it is left alone from then on."""
        if not isinstance(told, dict):
            b["fell"] = b.get("fell", 0) + 1
            b["fits"] = told is not None and b["fell"] < 3
            return
        came = told["brought"]
        rate, wide, most = float(np.mean(came[len(came) // 2:])), float(np.std(came)), b.get("most", -np.inf)
        b.update({k: told[k] for k in ("hand", "body", "known", "heavy")}, joints=len(told["hand"]["loud"]), reads=len(told["hand"]["mean"]) - CAME, spells=b["spells"] + 1, fell=0)
        b.update(rate=rate, most=max(rate, most), vain=0 if rate > most + .1 * wide else b.get("vain", 0) + 1, first=b.get("first", (float(np.mean(came[:max(2, len(came) // 10)])), wide)))
        self.note(practised=1., better=b["vain"] == 0)

    def move_on(self):
        """Bodies that are done go; others are sent to unrelated worlds. The doors open while the slow weights learn."""
        self.leave_worlds()
        for _ in range(2):                                                                     # what has to go now goes before anything new comes
            if self.relieve():
                self.leave_worlds()
        self.gather()
        self.catalog.update(beyond())
        self.catalog["crossed"] = self.crossings()
        if not self.catalog["crossed"]:
            del self.catalog["crossed"]
        room = len(self.free_seats()) - self.land()
        while room >= 4 and len(self.coming) < 60:
            room -= max(self.open(room), 1)
        self.send_scouts()

    def send_scouts(self):
        """Scouts feel their way ahead in the real worlds while the mind lives, see scouts.py; nobody waits for them. What they find is a way like any other."""
        for told in self.scouts.heard():
            name, s = told["name"], self.scouted[told["name"]]
            if not told["fits"] or "map" not in told:                                          # its engine cannot be split, or something breaks down there
                s.update(fits=False, map=None)
                if told["fits"]:
                    print("  no scout in", name, told.get("why", "it has died there"), flush=True)
                continue
            found = told["way"] is not None and self.ways.found(name, s["family"], told["way"])
            self.ways.trips = self.ways.trips[1 - DIARY:] + [{"name": name, "chapter": self.count["chapter"], "best": s["best"], "now": told["way"]["best"] if told["way"] else s["best"], "vain": s["vain"], "kin": s["kin"], "lived": told["lived"], "family": s["family"], "told": told["told"], "took": told["took"], "nose": s["nose"]}]
            s["past"] = (self._past(s) + [x[:3] for x in told["told"]])[-240:]
            s.update(map=told["map"], spells=s["spells"] + 1, vain=0 if found else s["vain"] + 1, lived=s["lived"] + told["lived"], last=self.count["chapter"])
            s["step"] = 0. if not found else float(np.log(told["way"]["best"] / s["best"])) if s["best"] > 0 else np.inf
            kept = sorted((s for s in self.scouted.values() if s["map"]), key=lambda s: -s["last"])
            for s, much in zip(kept, np.cumsum([len(s["map"]) for s in kept])):                # what nobody has used for long goes first
                s["map"] = s["map"] if much <= MAPS else None
            self.note(scouted=found)
            if found:
                print(f"  a scout has come to {told['way']['best']:.6g} in {name}, after {len(told['way']['ticks'])} moments", flush=True)
        while self.scouts.idle() and machine()[1] > self.brink:
            diary = [g for g in self.ways.trips if g.get("told")]
            nose = Nose(diary) if len(diary) >= TOLD and self.dice.random() < .5 else None     # half of them go, begin and leave by the law of their diary, the others by the rule written by hand: each other's trial
            name = self._where_to_scout(nose)
            if name is None:
                break
            family, usual = self.usual[name]
            way, s = self.ways.ways.get(name), self.scouted.setdefault(name, {"family": family, "fits": True, "map": None, "spells": 0, "vain": 0, "lived": 0, "last": 0})
            self.count["scouts"] = self.count.get("scouts", 0) + 1
            kin = self.ways.kin(name, family, self.dice) if self.dice.random() < .5 else None  # half of them try pieces of what has paid elsewhere: each other's trial
            s.update(best=way["best"] if way else 0., kin=kin is not None, nose=nose is not None)
            self.scouts.send(name, int(self.dice.integers(2 ** 31)), way and {k: way.get(k, 0.) for k in ("root", "seed", "players", "body", "log", "ticks", "sums", "best", "over", "usual")}, usual, s["map"], SPELL, kin, self._past(s), family, nose)

    @staticmethod
    def _past(s: dict) -> list:
        """All that scouts have begun in a world: how, for how long, and what it found. Of the goings before there was a diary it is only known how many they were, and how many of them in vain since the last find."""
        if "past" in s:
            return s["past"]
        step, many = s.get("step", 0.), s.get("spells", 0)
        return [x for i in range(many) for x in ((2, 16., min(max(step, .1), 3.) if i == many - 1 - s["vain"] else 0.), *((0, 4., 0.), (1, 4., 0.)) * 3)]

    def _where_to_scout(self, nose: Nose | None = None) -> str | None:
        """By turns: where something was gained, where the last spell has brought more, and where nothing ever was. Whoever was seldom sought in vain comes first; and in worlds that have never given anything one search
        goes through all of them before any is searched for twice as long, and then for four times as long."""
        some, out, blind = lambda n: self.scouted.get(n, {"fits": True, "spells": 0, "vain": 0}), {o[0] for o in self.scouts.out if o}, {}                                                    # noqa: E731
        for s in self.scouted.values():                                                        # a family of which two worlds could not be split, and none could
            blind.setdefault(s["family"], []).append(s["fits"])
        blind, turn = {f for f, fits in blind.items() if len(fits) > 1 and not any(fits)}, self.count.get("scouts", 0) % 3
        fit = [n for n, (f, _) in self.usual.items() if self.known.get(n, 1) == 1 and f not in blind and n not in out | self.ways.wild and some(n)["fits"] and self.times.get("! " + n, 0) < 3]
        gives = {n for n in fit if self.ways.ways.get(n, {"best": 0.})["best"] > 0}
        if nose is not None:
            return nose.where({n: (self._past(self.scouted.get(n, {})), n in gives, self.usual[n][0]) for n in fit}, self.dice)
        hot = [n for n in gives if some(n)["spells"] and not some(n)["vain"]]
        if turn == 1 and hot:                                                                  # and there first where it has brought most
            return max(sorted(hot), key=lambda n: some(n).get("step", 0.))
        here = set(fit) - gives if turn == 2 and set(fit) - gives else gives or set(fit)
        deep = lambda n: int(np.log2(some(n)["vain"] + 1))                                     # noqa: E731
        return min(sorted(here), key=lambda n: (deep(n), some(n)["spells"] if n in gives else some(n)["vain"] == 2 ** deep(n) - 1, self.dice.random()), default=None)

    def land(self) -> int:
        """Which of the packs that went a long way have come to where its end is near; for how many bodies seats are kept."""
        asked = {h: self.crew.ask(h, "came", [p["id"] for p in self.flying if p["hand"] == h]) for h in {p["hand"] for p in self.flying if p["term"] == self.crew.term[p["hand"]]}}
        told, still = {h: self.crew.answer(i) for h, i in asked.items()}, []
        for p in self.flying:
            there = p["term"] == self.crew.term[p["hand"]] and told.get(p["hand"], Gone) is not Gone
            came = told[p["hand"]].get(p["id"]) if there else None
            if came is None:                                                                   # it broke down on its way, or its helper has gone and taken it along
                print("  lost on its way:", p["name"], flush=True)
                if there:
                    self.crew.held[p["hand"]] = max(self.crew.held[p["hand"]] - p["ram"], 0)
                if there or self.crew.fatal.get(asked.get(p["hand"])) == p["id"]:
                    self.shun(p["name"])
                continue
            p["came"] = bool(came)
            still.append(p)
        self.flying = still
        return sum(p["n"] for p in self.flying if p["came"])

    def leave_worlds(self):
        gone = [p for p in self.packs if p["done"]]
        for p in gone:
            for looks in p.pop("tries", {}).values():
                self.looks.add(p["name"], p["family"], p["joints"], p["fingers"], self.count["chapter"], looks, self.dice)
        self.packs = [p for p in self.packs if not p["done"]]
        for p in gone:
            self.seat["visit"][p["at"]] = -1
        gone = [p for p in gone if not p.get("broken")]
        for p, i in [(p, self.crew.ask(p["hand"], "way", p["id"], p.get("mark", (0.,))[1:] or None)) for p in gone if not p.get("led")]:
            told = self.crew.answer(i)
            if isinstance(told, dict) and "way" in told and self.times.get("! " + p["name"], 0) < 3:
                if p["name"] not in self.usual and told["usual"] is not None:
                    best, old = told["way"]["best"] if told["way"] else 0., self.ways.ways.get(p["name"], {"best": 0.})["best"]
                    self.usual[p["name"]] = p["family"], told["usual"] if best <= 0 and old <= 0 else 0.
                    if self.usual[p["name"]][1] < 0:                                           # from now on it is measured otherwise
                        self.ways.ways.pop(p["name"], None)
                        continue
                self.note(**self.ways.meet(p["name"], p["family"], p.get("back"), told, bool(p.get("back"))))
                if p.get("gone"):
                    self.ways.come({**p["gone"], "stretches": p["windows"], "looks": bool(p.get("heeds")), "one": p["litter"] == p["worlds"], "worlds": p["worlds"], "returned": told.get("returned", 0)}, told["way"])
                    self.note(gone_on=self.ways.gone[-1]["farther"])    # how many of those that went a way have made it longer
        self._close(gone)

    def gather(self):
        """Where the futures of one life have come to a halt, all of them go on from where the best has come to: their worlds are brought there by its moves. How long that takes is known from the last time. Every
        helper has some time for it after a chapter, and whoever had to wait comes first."""
        moves = lambda p: p["road"] + p["steps"]                                                                                                                                               # noqa: E731
        long, spent = lambda p: .02 if p.get("splits") else moves(p) * p["pace"] if "pace" in p else p["took"] + moves(p) * p["cost"], np.zeros(self.hands)                                    # noqa: E731
        for p in sorted((p for p in self.packs if p["rests"] is not None), key=lambda p: (-p.get("waited", 0), long(p))):
            if long(p) >= GATHER:                                                              # they go on apart for good
                p["one"], p["rests"] = False, None
                continue
            goes = not spent[p["hand"]] or spent[p["hand"]] + long(p) < np.clip(.4 * self.lived, GATHER, 2 * GATHER)    # no world moves meanwhile
            self.note(gathers=goes)
            if not goes:                                                                       # another time
                p["rests"], p["waited"] = None, p.get("waited", 0) + 1
                continue
            spent[p["hand"]] += long(p)
            good = p["rests"] + 1e-6 * self.dice.random(p["worlds"])
            p["rests"], p["waited"] = int(good.argmax()), 0
            self.going.append((p, self.crew.ask(p["hand"], "gather", p["id"], p["rests"])))
            self.note(fates=good.max() - good.mean())

    def follow(self, p: dict):
        """Every body of a litter has from now on the past of the one that has come farthest: its state, what lies before its eye and under its hand. But of its fingers it knows what all of them have found out since
        they parted, and its connections are what all of them have learned: one body has tried several things at once."""
        s, n, at = self.seat, p["players"], p["at"]
        which = np.tile(np.arange(n), p["worlds"]) + p["rests"] * n
        of, i, j = at[which], self.put(at), self.put(at[which])
        for b, w, v in zip(at.tolist(), of.tolist(), s["visit"][at].tolist()):
            for k in range(p.get("parted", int(s["k"][b]) - 1), int(s["k"][b])) if b != w else ():    # what this one has lived since they parted leads nowhere
                if r := self.memory.visits.get(v, {}).get(k):
                    r["ends"] = True
        for k, v in s.items():
            if k not in ("visit", "base", "twin"):
                v[(slice(None), at) if k in ("lost", "run") else at] = v[(slice(None), of) if k in ("lost", "run") else of]
        learned = self.state["links"][i].unflatten(0, (p["worlds"], n)).mean(0)
        for k, v in self.state.items():
            v[(slice(None), i) if k in PER_LEVEL else i] = v[(slice(None), j) if k in PER_LEVEL else j]
        self.state["links"][i] = learned.repeat(p["worlds"], 1, 1)
        self.places.follow(i, j)
        for x in self.lies:
            x.follow(i, j)
        codes, used = (p[k].view(p["worlds"], n, p["fingers"], -1) for k in ("codes", "used"))
        most, known = used.sum(0), codes[p["rests"]].clone()
        known[..., :CODE] = torch.where(most > 0, (codes[..., :CODE] * used).sum(0) / most.clamp_min(1e-6), known[..., :CODE])
        self.note(shared=float((1 - used[p["rests"]] / most.clamp_min(1e-6))[most > 0].mean()) if (most > 0).any() else 0.)
        feats, touched = (p[k].unflatten(0, (p["worlds"], n, p["fingers"])) for k in ("feats", "touched"))
        used, most, one = used[..., None, None], most[..., None, None], feats[p["rests"]]
        feats = torch.cat([torch.where(most > 0, (feats[..., :2, :, :] * used).sum(0) / most.clamp_min(1e-6), one[:, :, :2]), one[:, :, 2:]], 2)    # the steps that the upper levels are in go on in the words in which they began
        p["feats"].unflatten(0, (p["worlds"], n, p["fingers"]))[:] = feats                     # where it lies: a second table would live on beside that of the chapter
        p["touched"] = touched.any(0).repeat(p["worlds"], 1, 1).flatten()
        p["codes"], p["used"] = known.repeat(p["worlds"], 1, 1, 1).flatten(0, 2), torch.zeros_like(p["used"])
        kept = {b: self.beside.get(w) for b, w in zip(at.tolist(), of.tolist())}
        self.beside = {**{b: x for b, x in self.beside.items() if b not in kept}, **{b: list(x) for b, x in kept.items() if x}}
        if p["mark"][0] != p["was"][0] and p["mark"][1] // n != p["rests"]:                    # where it was most surprised must lie on the way that all have come
            p["mark"] = p["was"]
        p["was"], p["earned"], s["part"][at], p["parted"] = p["mark"], (0., 1.), s["age"][at] + self.dice.integers(1, 9), int(s["k"][at[0]])

    def _close(self, packs: list):
        for p, i in [(p, self.crew.ask(p["hand"], "close", p["id"])) for p in packs]:
            self.crew.answer(i)
            self.crew.held[p["hand"]] = max(self.crew.held[p["hand"]] - p["ram"], 0)

    def relieve(self) -> bool:
        """What the worlds hold now. What some of them have loaded stays with their helper for good: the one with most of it takes no more worlds, and when its last one is closed another helper takes its place. Where memory
        is short, the worlds that hold most are left; gives back whether that was so."""
        if self.sealed is not None and not any(p["hand"] == self.sealed for p in self.packs + self.flying):
            self.crew.renew(self.sealed)
            self.sealed = None
        told = [self.crew.answer(i) for i in [self.crew.ask(h, "weigh") for h in range(self.hands)]]
        ram, held = zip(*[({}, 0.) if x is Gone else x for x in told])
        for p in self.packs:
            p["ram"] = max(ram[p["hand"]].get(p["id"], 0.), 1.) if ram[p["hand"]].get(p["id"], 0.) else p["ram"]
        self.crew.held[:], free = held, machine()[1]
        self.ram = self.crew.held.sum() + free - self.leave
        idle = self.crew.held - [sum(ram[h].values()) for h in range(self.hands)]
        if self.sealed is None and idle.max() > self.spare:
            self.sealed = int(np.argmax(idle))
            for homes in self.homes.values():
                homes[:] = [h for h in homes if h != self.sealed]
        short = free < self.brink
        lack = self.brink + ALWAYS - free if short else 0.                                     # and with them as many as it takes for others to have room
        for p in sorted((p for p in self.packs if not p["done"]), key=lambda p: -p["ram"]):
            if lack <= 0:
                break
            p["done"], lack = True, lack - p["ram"]
            print(f"  the worlds hold {self.crew.held.sum():.0f} MB, {free:.0f} are left; {p['name']} with {p['ram']:.0f} MB is left", flush=True)
        return short

    def flee(self):
        """In the middle of a chapter: before the machine ends the life, worlds go at once, those first in which nobody lives any more, then those that hold most."""
        free = machine()[1]
        lack = self.brink - free
        for p in [p for p in self.flying if p["term"] == self.crew.term[p["hand"]]]:           # first of all those in which nobody lives yet
            if lack <= 0:
                break
            print(f"  only {free:.0f} MB left; {p['name']} with {p['ram']:.0f} MB turns back on its way", flush=True)
            self.flying.remove(p)
            self._close([p])
            lack -= p["ram"]
        for p in sorted((p for p in self.packs if not p.get("broken")), key=lambda p: (not p["done"], -p["ram"])):
            if lack <= 0:
                break
            print(f"  only {free:.0f} MB left; {p['name']} with {p['ram']:.0f} MB goes at once", flush=True)
            p["done"], p["broken"], lack = True, True, lack - p["ram"]
            self._close([p])

    def count_heads(self):
        """Packs whose helper is not the one that opened them are lost."""
        for p in self.packs:
            if p["term"] != self.crew.term[p["hand"]] and not p.get("broken"):
                p["done"] = p["broken"] = True
        self.crews = [[p for p in self.packs if p["hand"] == h and not p["done"]] for h in range(self.hands)]

    def welcome(self):
        """Those that came through a door take their seats. Where a world turned out to have more players than thought, it is known next time."""
        surplus = []
        for p, i in self.going:
            told = self.crew.answer(i)
            came = isinstance(told, dict) and "way" in told
            if came:
                self.follow(p)
                if not p.get("splits"):
                    p["pace"] = told["spent"] / max(p["road"] + p["steps"], 1)
                if self.times.get("! " + p["name"], 0) < 3:
                    self.note(**self.ways.meet(p["name"], p["family"], None, told, bool(p.get("back"))))
            elif told is None:                                                                 # a world that takes another course each time: there they go on apart
                self.ways.wild.add(p["name"])
            elif i in self.crew.fatal or (told is not Gone and "broken" in told):
                self.shun(p["name"])
            p["one"], p["rests"] = came and told["left"] < LEFT, None                          # where every time costs memory that never comes back, this was the last
            self.note(gathered=came)
        self.going = []
        for p in [p for p in self.flying if p.get("came") and p["term"] == self.crew.term[p["hand"]]]:    # whoever has gone a long way sits down before those that have only just opened a door
            if p["n"] <= len(self.free_seats()):
                self.flying.remove(p)
                self.arrive(p)
        self.note(flying=len(self.flying))
        for p, told in [(p, self.crew.answer(p["asked"])) for p in self.coming]:
            if told is Gone or p["term"] != self.crew.term[p["hand"]]:                         # whoever opened it is no longer there
                print("  a helper has gone and taken with it", p["name"], flush=True)
                if p["asked"] in self.crew.fatal:                                              # and this is what it died over
                    self.shun(p["name"])
                continue
            self.crew.held[p["hand"]] += told.get("ram", 0.)
            if "broken" in told:
                self.shun(p["name"])
                continue
            if "players" in told:
                self.known[p["name"]] = told["players"]
            if told["n"] and p["road"] > NEAR:                                                 # its way is long: it takes its seats when it has come to where that ends
                self.flying.append({**p, **told, "came": not told["flies"]})
            elif told["n"] and told["n"] <= len(self.free_seats()):
                self.arrive({**p, **told})
            elif told["n"]:
                surplus.append(p)
            elif "why" in told or told["players"] > 32 or told["sights"] > SIGHTS or told["joints"] > TURNS:
                self.times[p["name"]] = 10 ** 6
                self.ways.ways.pop(p["name"], None)
                print("  passed over", p["name"], told, flush=True)
        self.coming = []
        self._close(surplus)

    # ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ one chapter
    def lay_out(self):
        """All fingers of all bodies in one table, pack after pack; and how often every pack moves."""
        start, mean = 0, np.mean([p["cost"] for p in self.packs])
        for p in self.packs:
            n = p["fingers"]
            self.seat["base"][p["at"]] = start + np.arange(p["n"]) * n
            p["rows"] = (start, start + n * p["n"])
            start = p["rows"][1]
            p["stride"] = int(np.clip(round((p["cost"] / mean) ** .5), 1, 8))
        self.codes, self.signs, self.touched, self.paid = (torch.cat([p[k] for p in self.packs]) for k in ("codes", "signs", "touched", "paid"))
        self.feats = torch.cat([p.pop("feats") for p in self.packs])                           # it is large: until the chapter is over there is only this one of it
        self.does = self.put(np.concatenate([does(c, p["fingers"], p["joints"]) for p in self.packs for c in p["grasp"]]))
        self.owner = np.concatenate([np.repeat(p["at"], p["fingers"]) for p in self.packs])    # whose finger every row is
        self.used = torch.cat([p["used"] for p in self.packs])                                 # and how often it was used, in copies of one body since they parted
        self.count_heads()
        self.quota = 1.1 * max(sum(p["cost"] / p["stride"] for p in packs) for packs in self.crews)
        self.size = self.put(1 / np.sqrt(np.maximum(self.seat["sights"], 1)).astype(np.float32)).unsqueeze(1)

    @torch.no_grad()
    def reread(self):
        """The weights have changed: everything held before the eye is read once more, by every mind that is present with its own eye."""
        s = self.seat
        self.seen.zero_()
        self.x.zero_()
        for p in self.packs:
            for b, code in zip(p["at"].tolist(), p["grasp"]):
                self._turn(b, code)
        for who in np.unique(s["who"][s["visit"] >= 0]).tolist():
            mind, at = self.elders[who]["mind"] if who else self.mind, np.flatnonzero((s["visit"] >= 0) & (s["who"] == who))
            b, c = np.nonzero(s["held"][at])
            i, seat = self.put(at[b]), self.put(at)
            if len(b):
                o = mind.look(self.put(s["piece"][at[b], c]), self.put(s["where"][at[b], c]))
                self.seen[i, self.put(c)] = o
                self.x.index_add_(0, i, mind.give(o))
            y = mind.latents(self.x[seat] * self.size[seat], self.put(s["moved"][at]))
            self.y[:, seat], self.own[:, seat] = self._through(y, at), y[..., :MINE]

    def _turn(self, b: int, code: dict | None):
        place = np.flatnonzero(self.seat["held"][b])
        self.eyes.turn(b, code, place, self.seat["piece"][b, place], int(self.seat["sights"][b]), self.seat["whole"][b])

    def _through(self, y, rows) -> torch.Tensor:
        """What the eye shows, together with what is seen through the hand: (L, rows, N)."""
        return Mind.through(y, self.put(self.eyes.shows[rows]), self.put(self.eyes.sure[rows]))

    def due(self) -> list:
        """Who moves in this round: whoever has waited longest for his turn, as many as fit into the time of a round."""
        now, plan = self.count["round"], []
        for packs in self.crews:
            load, take = 0., []
            for p in sorted((p for p in packs if not p["done"] and p["rests"] is None and now - p["last"] >= p["stride"]), key=lambda p: (p["last"] - now) / p["stride"]):
                if not take or load + p["cost"] <= self.quota:
                    take.append(p)
                    load += p["cost"]
            plan.append(take)
        return plan

    def live(self):
        """A chapter. Finished stretches go into memory."""
        self.mind.eval()
        self.lay_out()
        self.reread()
        for i in range(ROUNDS):
            self.count["round"] += 1
            self.moment()
            if not (self.hush and i >= ROUNDS // 2):
                self.feed()
            if i % 4 == 3 and machine()[1] < self.brink:
                if key := self.errands.drop("practise") or self.errands.drop("find"):
                    for p in self.packs:                                                           # another time somebody else may find out who this is
                        if key == ("find", p["id"]):
                            p.pop("sought")
                else:
                    self.flee()
                    self.count_heads()
            if i % 4 == 1:
                self.errands_done()
        for p in self.packs:
            p["codes"], p["used"], p["touched"], p["paid"] = (x[p["rows"][0]:p["rows"][1]].clone() for x in (self.codes, self.used, self.touched, self.paid))
            p["feats"] = self.feats[p["rows"][0]:p["rows"][1]]

    # ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ one moment
    @torch.no_grad()
    def moment(self):
        """Some of the bodies move, meet what comes, perceive it, and choose their next move. Everything below has one row for each of them."""
        s, now, w = self.seat, self.now, self.paper
        if any(p["term"] != self.crew.term[p["hand"]] for q in self.crews for p in q):         # a helper has gone while hands were tried out
            self.count_heads()
        now["finger"][:], now["turn"][:] = s["last"][:, 0], s["turn"]
        plan = self.due()
        for hand, spent in enumerate(self.crew.step([[p["id"] for p in q] for q in plan])):
            if isinstance(spent, int):
                self.broken(hand, spent)
                plan[hand] = []
            elif None in spent:                                                                # an engine has broken down in a process of its own; the other worlds of this helper go on
                for p in [p for p, x in zip(plan[hand], spent) if x is None]:
                    p["done"] = p["broken"] = True
                    self.shun(p["name"])
                    self._close([p])
                self.count_heads()
                plan[hand], self.crew.spent[hand] = [p for p, x in zip(plan[hand], spent) if x is not None], [x for x in spent if x is not None]
        packs = [p for q in plan for p in q]
        if not packs:
            return
        for q, spent in zip(plan, self.crew.spent):
            for p, x in zip(q, spent if isinstance(spent, list) else []):
                p["steps"], p["last"] = p["steps"] + 1, self.count["round"]
                if p["steps"] > 2:                                                             # the first steps of an engine say little
                    p["cost"] += max(1 / (p["steps"] - 2), .05) * (x - p["cost"])
                if p["steps"] > 8 and p["cost"] > SLOW and not p["done"]:                      # all the others would wait for it in every round
                    p["done"], self.times[p["name"]] = True, self.times.get(p["name"], 0) + 100
                    print(f"  {p['name']} takes {p['cost']:.2f} s for one moment; it is left", flush=True)
        rows = np.concatenate([p["at"] for p in packs])
        n, t = len(rows), s["t"][rows]
        led = rows[s["lent"][rows] & (s["age"][rows] > 0)]                                     # what a hand that was led has really done is known only now
        if len(led):
            joint, last = led[s["joints"][led] > 0], led[s["joints"][led] == 0]
            s["turn"][joint] = np.where(now["led"][joint] < 255, now["led"][joint], s["turn"][joint])
            s["last"][last, 0] = now["did"][last]
            led = led[s["t"][led] > 0]
            w["turn"][s["t"][led] - 1, led], w["finger"][s["t"][led] - 1, led] = s["turn"][led], s["last"][led, 0]
        alone, s["lent"][rows] = s["led"][rows] & ~s["lent"][rows] & (now["gain"][rows] > 0), now["lent"][rows]    # whose hand somebody else will move next
        self.note(alone=ROUNDS * alone.sum(), lent=s["lent"][rows].mean())                     # how often a hand that was let go has by itself brought to its end what was begun, in a chapter
        for p in packs:
            copies = p["at"][p["twin"] >= 0]
            s["part"][copies] += (s["lent"][copies] & (s["age"][copies] == s["part"][copies])).any()    # as long as somebody else moves a hand there is nothing to choose
            if p["t"] == 0:
                self.begin(p)
        # time, gain and cost, each measured against its own past
        dt, raw = now["dt"][rows], np.stack([now["gain"][rows], now["cost"][rows]], 1)
        flow = s["flow"][rows] * (FADE ** dt)[:, None] + raw
        met = s["met"][rows]
        met += (met > 0) | (flow != 0)
        square = s["square"][rows]
        square += (flow ** 2 - square) * np.where(met > 0, np.maximum(1 / np.maximum(met, 1), .002), 0)
        s["flow"][rows], s["met"][rows], s["square"][rows] = flow, met, square
        unit = np.sqrt(square) + 1e-8
        gain, cost = np.clip(np.where(met > 0, raw / unit, 0), -5, 5).astype(np.float32).T
        ended = now["ended"][rows]
        # the life that ended may not have ended in the last of these ticks: then this is already another one. And whoever was carried along a way in flight does not know what was done
        jump = s["dead"][rows] | ((ended | now["cut"][rows]) & (dt > 1)) | now["flew"][rows]
        dead = s["dead"][rows] = ended | now["cut"][rows]
        s["clock"][rows] += dt
        s["lives"][rows] += jump
        s["pace"][rows] += (dt - s["pace"][rows]) * np.maximum(1 / (s["age"][rows] + 1), 1 / 8) * ~now["flew"][rows]
        x = {"rows": rows, "dt": dt, "gain": gain, "cost": cost, "ended": ended, "jump": jump, "dead": dead, "count": now["count"][rows], "sure": ~jump & (s["age"][rows] > s["sights"][rows] // PIECES + 2)}
        self.looking = [p for p in packs if p.get("looks") and s["age"][p["at"][0]] >= p["due"] and (p["heeds"] or p["often"] < ENOUGH) and not (s["lent"] | now["flew"])[p["at"]].any()]
        # each mind that is present takes care of its bodies
        for who in np.unique(s["who"][rows]).tolist():
            i = np.flatnonzero(s["who"][rows] == who)
            told = self.meet(self.elders[who]["mind"] if who else self.mind, who == 0, {k: v[i] for k, v in x.items()})
            for k, v in {**told, **{k: x[k][i] for k in ("count", "dt", "gain", "cost", "ended", "jump", "sure")}, "raw": raw[i, 0], "lent": s["lent"][rows[i]], "index": now["index"][rows[i]], "piece": now["piece"][rows[i]],
                         "whole": now["whole"][rows[i]]}.items():
                w[k][t[i], rows[i]] = v
        w["round"][t, rows], s["whole"][rows] = self.count["round"], now["whole"][rows]
        m = np.flatnonzero(s["masked"][rows])
        if len(m):
            w["free"][t[m], rows[m]], w["hand"][t[m], rows[m]] = now["free"][rows[m]], now["hand"][rows[m]]
        s["age"][rows] += 1
        s["t"][rows] = (t + 1) % T
        self.count["moments"] += n - sum(p["n"] - 1 for p in packs if p["stays"])              # copies that stay one have lived it once
        for p in packs:
            if many := int(now["tried"][p["at"]].sum()):                                       # a body that is known has thought, and tried out some of its plans
                p.setdefault("lived", []).append((p["t"], many))
            if p.get("guide"):
                if not now["lent"][p["at"]].any():                                             # it was not the one that it was taken for
                    p["guide"] = None
                if many or not p["guide"]:
                    self.note(guided=p["guide"] is not None)
            p["t"] += 1
            if p["t"] == T:
                self.end(p)

    def meet(self, mind: Mind, present: bool, x: dict) -> dict:
        """What one mind makes of this moment, in all the bodies that are its own. An earlier self has no part in the field, in skills, thought and goals: it only plays."""
        s, now, dice, rows = self.seat, self.now, self.dice, x["rows"]
        n, all_, seat, age = len(rows), np.arange(len(rows)), self.put(rows), s["age"][rows]
        # copies of one body move as one until they part
        place = np.full(self.cfg["seats"], -1)
        place[rows] = all_
        twin = s["twin"][rows]
        like, apart = np.where((twin >= 0) & (age < s["part"][rows]), place[twin], all_), (twin >= 0) & (age == s["part"][rows])
        s["luck_left"][rows[apart]], s["sway_left"][rows[apart]], s["then"][rows[apart]] = 0, 0, s["lives"][rows[apart]]
        # since they have parted, in this stretch and in this life, what sets them apart was done by their hands
        kin, parted = (twin >= 0) & (place[twin] >= 0), (twin >= 0) & (age > s["part"][rows]) & (age - s["t"][rows] <= s["part"][rows]) & (s["lives"][rows] == s["then"][rows]) & x["sure"]
        kin, parted = self.put(np.where(kin, place[twin], all_)), self.put((kin & parted).astype(np.float32))
        for name in ("luck", "sway"):                                                          # only the first of them could go on as before
            s[name][rows[apart & (twin != rows)]] = dice.gumbel(size=((apart & (twin != rows)).sum(), *s[name].shape[1:]))
        chance = lambda *more: dice.gumbel(size=(n, *more)).astype(np.float32)[like]                                                                                                          # noqa: E731
        # what is new before the eye
        b, c = np.nonzero(np.arange(PIECES) < x["count"][:, None])
        spot, piece = now["index"][rows[b], c], now["piece"][rows[b], c]
        i, j = self.put(rows[b]), self.put(spot)
        o = mind.look(self.put(piece), self.put(s["where"][rows[b], spot]))
        old = mind.give(self.seen[i, j]) * self.put(s["held"][rows[b], spot].astype(np.float32)).unsqueeze(1)
        dx = torch.zeros(n, SIGHT, device=self.device).index_add(0, self.put(b), mind.give(o) - old)
        was = np.flatnonzero(s["held"][rows[b], spot])                                         # what has moved in the pieces that were read before
        stir = mind.give(mind.notice(self.put(piece[was]), self.put(s["piece"][rows[b[was]], spot[was]]), self.put(s["where"][rows[b[was]], spot[was]])))
        stir = torch.zeros(n, SIGHT, device=self.device).index_add(0, self.put(b[was]), stir)
        self.seen[i, j] = o
        sight = self.x[seat] + dx
        self.x[seat] = sight
        self.eyes.meet(rows[b], spot, piece, s["piece"][rows[b], spot], s["held"][rows[b], spot])
        self.eyes.sweep(rows, now["whole"][rows], s["whole"][rows])
        s["piece"][rows[b], spot], s["held"][rows[b], spot] = piece, True
        size = self.size[seat]
        own, y_last = mind.latents(sight * size, stir * size), self.y[:, seat]
        y = self._through(own, rows)
        self.y[:, seat], self.own[:, seat], s["moved"][rows] = y, own[..., :MINE], (stir * size).cpu().numpy()
        # the skills that are under way; what was called a moment ago begins now
        high, left, begun = s["high"][rows], s["left"][rows], s["begun"][rows]
        left -= x["dt"][:, None]
        left[all_, np.maximum(high - 1, 0)] += x["dt"] * begun                                 # only for the uppermost; the time of those that called it runs on
        on = (np.arange(STACK) < high[:, None]) & (left > 0) & ~x["jump"][:, None]             # what has come to its end goes, wherever it lies
        order, high, done = np.argsort(~on, 1, kind="stable"), on.sum(1), on.sum(1) < high
        left, s["stack"][rows[done]] = np.take_along_axis(left, order, 1), np.take_along_axis(s["stack"][rows[done]], order[done][..., None], 1)
        begun, s["begun"][rows] = begun & (high > 0), False                                    # and from the next moment on its time runs like that of any other
        want = np.zeros((LEVELS, n, KNOT), np.float32)
        for level, below in ((1, 1), (2, 2), (0, 3)):
            want[level] = s["stack"][rows, np.maximum(high - below, 0)] * (high >= below)[:, None]
        s["high"][rows], s["left"][rows] = high, left
        # what was just done
        dt, ended = self.put(x["dt"]), self.put(x["ended"])
        news = news_of(*(self.put(v) for v in (x["gain"], x["cost"], x["ended"], x["jump"], x["dt"], x["count"], s["clock"][rows])))
        joints = s["joints"][rows]
        button = np.flatnonzero(joints == 0)
        pressed = [rows_of_buttons(s["last"][rows[button]], np.zeros(len(button), int), button, s["base"][rows[button]])]
        for many in np.unique(joints[joints > 0]).tolist():
            k = np.flatnonzero((joints == many) & (age > 0))
            pressed.append(rows_of_joints(np.concatenate([s["turn"][rows[k], None, :many], s["turned"][rows[k]][:, :, :many]], 1).astype(int), np.zeros(len(k), int), k, s["base"][rows[k]]))
        pressed = sort_pressed(pressed, 1, self.device)
        self.used.index_add_(0, pressed["rows"], pressed["w"][:, 2])
        if apart.any():
            self.used[self.put(np.isin(self.owner, rows[apart]))] = 0
        state = {k: v[:, seat] if k in PER_LEVEL else v[seat] for k, v in self.state.items()}
        since = state["since"] + dt
        tick = (since + .5 >= mind.lasts(state["clock"])) | self.put(x["jump"] | (age == 0)) | (since > LONGEST) | self.put(s["lost"][:, rows])
        tick[0] = True
        pre, effect, deed = mind.ready(sight * size, dx * size, y, y_last, news, kin, parted)
        said, heard = self.places.read(seat, state["a_re"], state["a_im"], mind.late(state, dt))
        most = mind.ceiling(state["clock"])
        state, self.codes, o = mind.beat(state, self.codes, {**pressed, "owner": self.put(place[self.owner] % (n + 1)), "sign": self.signs[pressed["rows"]], "dt": dt, "y": y, "pre": pre, "effect": effect, "deed": deed, "tick": tick, "gain": self.put(x["gain"]),
                                                             "fade": fade_of(dt, ended), "sure": self.put(x["sure"].astype(np.float32)), "want": self.put(want),
                                                             "begun": self.put(begun.astype(np.float32)), "said": said, "jump": self.put(x["jump"]), "feats": self.feats, "touched": self.touched, "does": self.does, "lasts": self._lasts(rows),
                                                             "half": self.put(HALVES[s["t"][rows]])})
        mind.renew(self.feats, self.touched, tick, self.put(place[self.owner] % (n + 1)))
        self.note(**self.places.write(seat, heard, o["first"], self.put(x["sure"]), present))
        # what lies where it stands now, left by itself and by others: notes, and what was given there. Then it writes a note there and wherever it has just come through, and what it was given now goes the same way
        stands, sure, over = [i.at(seat, state["re"], state["im"]) for i in self.lies], self.put(x["sure"]), self.put(x["ended"] | x["jump"])
        lies = [i.read(at, present) for i, at in zip(self.lies, stands)]
        state["read"] = mind.listen(state["heed"], torch.cat(lies, -1))
        given = torch.stack([self.put(x["gain"]), self.put(x["cost"])], -1).clamp(-4, 4)
        sound = (o["note"].isfinite().all(-1) & state["heed"].isfinite().all(-1)).float()
        for i, at, what, weight in zip(self.lies, stands, (o["note"], given), (state["heed"][:, 2], torch.ones_like(dt))):
            i.write(seat, at, what.nan_to_num(), weight.nan_to_num() * sound * (sure | ended), sure, over, present)
        self.note(noted=lies[0].square().mean().sqrt(), given=lies[1].square().mean().sqrt(), heeds=state["heed"][:, 0].mean(), minds=state["heed"][:, 1].mean(), writes=state["heed"][:, 2].mean())
        for k, v in state.items():
            self.state[k][(slice(None), seat) if k in PER_LEVEL else seat] = v
        err = o["wrong"].mean(-1)
        s["lost"][:, rows] = (err > most).cpu().numpy() & x["sure"]
        told = {"err": (o["first"].square().mean(-1) / mind.spread[:, None]).cpu().numpy().T, "tick": tick.cpu().numpy().T}    # what slow weights and plastic connections alone did not foresee
        # what lies under the hands
        at, slot = np.nonzero(now["free"][rows])
        joint = joints[at] > 0
        free = {"at": self.put(at), "slot": self.put(slot), "button": self.put(np.flatnonzero(~joint)), "joint": self.put(np.flatnonzero(joint))}
        row, jat = self.put(s["base"][rows[at]] + now["hand"][rows[at], slot]), at[joint]
        free["late"] = still_to_show(pressed["w"], self._bring(mind, pressed["rows"]), pressed["body"], n) * self.put(~x["jump"]).view(-1, 1, 1)    # what was done in a former life shows nothing in this one
        acts = np.zeros(n, bool)
        acts[at] = True
        acts &= ~x["dead"] & ~s["lent"][rows]
        # goals of its own, and what the steps that end now have brought
        own, hit, aim = s["own"][rows], np.zeros(n, bool), None
        if present:
            aimed = own & s["aimed"][rows] & ~x["jump"]
            made = ((y[1] - y_last[1]) * self.put(s["aim"][rows])).sum(1).cpu().numpy() * aimed
            s["along"][rows] += made
            hit = aimed & (s["along"][rows] >= s["bold"][rows])
            s["aim_left"][rows] -= x["dt"]
            late = aimed & ~hit & (s["aim_left"][rows] <= 0)
            s["aimed"][rows] = np.where(own, aimed & ~hit & ~late, s["aimed"][rows])
            s["bold"][rows] = (s["bold"][rows] * np.where(hit, 1.25, np.where(late, .8, 1.))).clip(.5, 32)    # what is reached lies farther away the next time: a body gets there in half of its tries
            if (hit | late).any():
                self.note(bold=s["bold"][rows][hit | late].mean(), won=hit.sum() / (hit | late).sum())
            # those that play the game follow a scent
            shown = torch.cat([self.own[1, seat], y[1][:, MINE:], mind.bent(self.put(self.eyes.shows[rows]))], -1).cpu().numpy()
            change, trust = smell(s, rows, shown, self.eyes.sure[rows], x["gain"], x["cost"], x["jump"], x["sure"], float(mind.spread[1]))
            due = np.flatnonzero(~own & (s["aim_left"][rows] <= 0))
            s["aim"][rows[due]], s["aim_left"][rows[due]], s["aimed"][rows[due]] = change[due], HOLDS * s["pace"][rows[due]].clip(1, 16), trust[due] > .05
            if (~own).any():
                self.note(scent=trust[~own].mean(), foretold=(s["foretold"][rows, 4] * (s["foretold"][rows, 0] > 100))[~own].mean())
            self._steps(rows, x, o, tick.cpu().numpy(), since.cpu().numpy(), made.clip(-1, 1))
            lost = np.flatnonzero(own & ~s["aimed"][rows] & (age > 8) & acts)
            if len(lost):
                self._wish(mind, lost, rows, like, state, news, free, row, jat)
            told.update(hit=hit, brought=made, begun=begun, want=want.transpose(1, 0, 2), aim=s["aim"][rows] * s["aimed"][rows][:, None])
            aim = self.put(np.concatenate([told["aim"], s["aimed"][rows][:, None]], 1).astype(np.float32))
            if aimed.any():
                self.note(made=made[aimed].mean())
        # the next move: thought runs on for as long as that is worth its price
        h = mind.core(mind.context(state, news, aim))
        if present:
            told["deep"] = self._ponder(mind, h, seat, state, like)
        buttons, turns = mind.lean(mind.finger_core(h), self.codes[row, :CODE], self.signs[row], {**free, "paid": self.paid[row]})
        buttons, turns, spent = buttons.cpu().numpy(), turns.cpu().numpy(), x["dt"] * mind.quicken(state["q"][0].mean(1)).cpu().numpy()
        if present and len(i := np.flatnonzero(s["course"][rows, 0] >= 0)):                    # a hand that changes on the way comes to its next moment
            on, was = rows[i], s["course"][rows[i], s["beat"][rows[i]]]
            s["beat"][on] = np.minimum(s["beat"][on] + 1, LOOK - 1)
            to, firm = s["course"][on, s["beat"][on]], s["firm"][on] > 0                       # what was tried out is carried through; everything else as chance rests on a hand
            s["luck"][on[firm]] = np.where(np.arange(FINGERS) == to[firm, None], 1e3, 0)
            k = np.flatnonzero(~firm & (to != was))
            s["luck"][on[k], to[k]] = (buttons[i[k]] + s["luck"][on[k]]).max(1) - buttons[i[k], to[k]] + 1
        which, was = now["hand"][rows[jat], slot[joint]], [s["luck"][rows].copy()]
        was.append(s["sway"][rows[jat], which].copy())
        if present:                                                                            # what was tried out is carried through for just as many moments, in the life it was tried in
            firm, born = s["firm"][rows], rows[x["jump"]]
            s["born"][born] = s["age"][born]
            s["firm"][rows] = np.where(apart | x["jump"], 0, firm - 1).clip(0)
            over = rows[(firm > 0) & (s["firm"][rows] == 0)]
            s["luck_left"][over], s["sway_left"][over] = 0, 0
        (luck, new), (sway, moved) = self._luck("luck", (rows,), spent), self._luck("sway", (rows[jat], which), spent[jat])
        s["course"][rows[new | apart | x["jump"]]] = -1
        if present:
            keen, far = self._ghosts(mind, rows, acts, state, news, aim, free, row, was, (buttons, luck, new), (turns, sway, moved, jat, which), apart & (twin != rows))
            told["keen"] = keen[like]
        new[apart] = moved[apart[jat]] = True
        score, drawn = buttons + luck, np.repeat(new[:, None], TURNS, 1)
        pick = score.argmax(1)
        for i in np.flatnonzero(apart & acts & (joints == 0)):                                 # here their ways part: each does something that none of those before it does
            taken = pick[:i][apart[:i] & (twin[:i] == twin[i])]
            if pick[i] in taken and now["free"][rows[i]].sum() > len(np.unique(taken)):
                score[i, taken] = -np.inf
                pick[i] = score[i].argmax()
                s["luck"][rows[i], pick[i]] = (buttons[i] + luck[i]).max() - buttons[i, pick[i]] + 1
                s["course"][rows[i]] = -1
        firm = REACH * s["pace"][rows[apart]].clip(1, 16)                                      # and goes on with it for a while
        s["luck_left"][rows[apart]] = np.maximum(s["luck_left"][rows[apart]], firm)
        s["sway_left"][rows[apart]] = np.maximum(s["sway_left"][rows[apart]], firm[:, None])
        finger, likely, turn = np.where(acts & (joints == 0), now["hand"][rows, pick], -1), np.where(acts, buttons[all_, pick], 0), s["turn"][rows]
        if len(turns):
            drawn[jat, which] = moved
            chosen = (turns + sway).argmax(1)
            turn[jat, which] = chosen
            likely = np.where(joints > 0, np.bincount(jat, turns[np.arange(len(turns)), chosen], n), likely)
        finger, turn, likely, drawn = finger[like], turn[like], likely[like], drawn[like]
        if present:
            likely, told["called"], told["asked"], told["apt"] = self._call(mind, h, rows, like, acts & (done | tick[1].cpu().numpy()), chance, likely, state, news, aim, far)
        s["last"][rows] = np.concatenate([finger[:, None], s["last"][rows, :-1]], 1)
        s["turned"][rows] = np.concatenate([s["turn"][rows, None], s["turned"][rows, :-1]], 1)
        s["turn"][rows] = turn
        s["last"][rows[x["jump"]], 1:], s["turned"][rows[x["jump"]]] = -1, 4                   # what was done in a former life shows nothing in this one
        return {**told, "acts": acts, "finger": finger, "turn": turn, "drawn": drawn, "logp": likely}

    def note(self, **signs):
        """Vital signs of the living, summed up over a chapter."""
        for k, v in signs.items():
            a = self.signs_of.setdefault(k, [0., 0])
            a[0], a[1] = a[0] + float(v), a[1] + 1

    def _luck(self, name: str, place: tuple, spent) -> tuple:
        """Chance rests upon a hand for a while: what it favours now, it favours in the next moments too, mostly for one or two, sometimes for dozens, by a law that knows no scale; surprise cuts it short.
        So a body that does not know yet what it wants makes whole movements and no trembling, and sees what they do. One that knows what it wants is not held up by it. Gives back what chance favours, and
        where it was drawn just now: only there a move is a choice; the moves after it follow from it."""
        luck, rest = self.seat[name], self.seat[name + "_left"]
        left = rest[place] - spent
        drawn = left <= 0
        new = np.flatnonzero(drawn)
        luck[tuple(i[new] for i in place)] = self.dice.gumbel(size=(len(new), luck.shape[-1]))
        left[new] = self._while(len(new))
        rest[place] = left
        return luck[place], drawn

    def _while(self, n: int) -> np.ndarray:
        return np.minimum(np.floor(1 / (1 - self.dice.random(n))), T)

    def _ghosts(self, mind: Mind, rows, acts, state: dict, news, aim, free: dict, row, was: list, press: tuple, turn: tuple, tries) -> np.ndarray:
        """Chance is drawn several times over, and what rests upon the hand is that whose ghost runs ahead to the best place. The first ghost moves as chance has it now, the second goes on as before, the next
        ones turn some joints another way, and the others do something else altogether; the last, where there is a goal, does what the goal calls for by what is known of every finger. What was chosen is carried through for a while: whole movements and no trembling; only when it turns out to lead somewhere
        worse than most is something else chosen before its time. Changes luck and sway, here and at the seats. Gives back how much better a chosen place is than where the others came to, and how good it is.
        Whoever has a habit goes by that, and by what the ghosts foresee only among hands that it holds for alike; the last three ghosts do what it calls for, half of that, and nothing. tries: who has just gone a way of its
        own to try what the others do not, and does not ask for habits."""
        s, n, (buttons, luck, new), (turns, sway, moved, jat, which) = self.seat, len(rows), press, turn
        lucks, sways = (self.dice.gumbel(size=(GHOSTS, *x.shape)).astype(np.float32) for x in (luck, sway))
        other = np.ones((GHOSTS, len(jat)), bool)
        other[2:5] = self.dice.random((3, len(jat))) < .25
        other[0], other[1] = moved, False
        lucks[0], lucks[1], sways[0] = luck, was[0], sway
        some, all_ = np.argsort(-(buttons + self.dice.gumbel(size=buttons.shape)), 1), np.arange(n)
        for k in range(2, min(GHOSTS, FINGERS)):                                               # no two of them press the same, as long as there is something else to press
            pick = some[:, k - 2]
            lucks[k, all_, pick] = np.where(buttons[all_, pick] > -1e6, (buttons + lucks[k]).max(1) - buttons[all_, pick] + 1, lucks[k, all_, pick])
        sways[1:] = np.where(other[1:, :, None], sways[1:], was[1])
        calls = (torch.cat([self.codes[row, CODE - DEED:CODE], self._work(mind, free, row)], 1) * called_for(mind, aim, self._ticks(rows), self._lasts(rows))[free["at"]]).sum(1).cpu().numpy()
        at, b, j = (free[k].cpu().numpy() for k in ("at", "button", "joint"))
        most, to = np.zeros(n, np.float32), np.full_like(buttons, -np.inf)
        np.maximum.at(most, at, np.abs(calls))
        to[at[b], free["slot"].cpu().numpy()[b]] = calls[b]
        led = most > 1e-6                                                                      # there is a goal, and some finger is known to do something about it
        i, pick = np.flatnonzero(led & np.isfinite(to).any(1)), to.argmax(1)
        lucks[-1, i, pick[i]] = (buttons + lucks[-1])[i].max(1) - buttons[i, pick[i]] + 1
        k = np.flatnonzero(led[jat])                                                           # every joint is turned the more the more that helps
        turned = np.rint((calls[j[k]] / most[jat[k]] + 1) / 2 * (len(VALUES) - 1)).astype(int)
        sways[-1, k, turned] = (turns + sways[-1])[k].max(1) - turns[k, turned] + 1
        told, used = self.paid[row, :3].cpu().numpy(), np.zeros(n, bool)                       # what every finger has brought, as far as that is believed: its turn, the square of it, and pressing hard
        used[at[np.abs(told).max(1) > 1e-6]] = True
        used &= ~tries
        i, slots = np.flatnonzero(used & np.isfinite(to).any(1)), free["slot"].cpu().numpy()
        if len(i):                                                                             # the finger that has paid most, and the next one
            pays = np.full_like(buttons, -np.inf)
            pays[at[b], slots[b]] = told[b, 0]
            order = np.argsort(-pays[i], 1)
            for ghost, pick in ((-1, order[:, 0]), (-2, np.where(np.isfinite(pays[i, order[:, 1]]), order[:, 1], order[:, 0]))):
                lucks[ghost, i, pick] = (buttons + lucks[ghost])[i].max(1) - buttons[i, pick] + 1
        k = np.flatnonzero(used[jat])
        if len(k):
            pays, best = called_by(told[j[k]]), np.zeros(n, np.float32)
            np.maximum.at(best, jat[k], np.abs(pays))
            for ghost, much in ((-1, 1.), (-2, .5), (-3, 0.)):
                turned = np.rint((much * pays / np.maximum(best[jat[k]], 1e-9) + 1) / 2 * (len(VALUES) - 1)).astype(int)
                sways[ghost, k, turned] = (turns + sways[ghost])[k].max(1) - turns[k, turned] + 1
        picks, turned = (buttons + lucks).argmax(-1), (turns + sways).argmax(-1)
        press, asked = self._kinds(mind, rows, (buttons, lucks, picks), turns, sways, turned, other, jat, which)
        course, i = press.copy(), np.flatnonzero((s["course"][rows, 0] >= 0) & ~asked)         # who is on the way goes on with what is left of it; every other hand is held on to
        course[:, i] = picks[:, i, None]
        course[1, i] = s["course"][rows[i, None], np.minimum(s["beat"][rows[i], None] + np.arange(LOOK), LOOK - 1)]
        does, far = held(mind, self._hands(mind, rows, free, row, jat, picks, turned), self._ticks(rows), self._lasts(rows), late=free["late"])
        how = torch.zeros(GHOSTS, len(row), device=self.device)                             # how far every finger is turned by each of the hands, or whether it is pressed
        how[:, free["button"]] = (free["slot"][free["button"]] == self.put(picks)[:, free["at"][free["button"]]]).float()
        how[:, free["joint"]] = self.put(np.asarray(VALUES, np.float32)[turned])
        i = np.flatnonzero((course[0, :, 0] >= 0) & acts)
        if len(i):                                                                             # and those that change on the way press each of them for a part of the time
            of = torch.full((n,), -1, dtype=torch.long, device=self.device).index_put((self.put(i),), torch.arange(len(i), device=self.device))[free["at"]]
            k = torch.nonzero(of >= 0).squeeze(-1)
            when = self.put(course[:, i])[:, of[k]] == free["slot"][k].view(1, -1, 1)           # (GHOSTS, their fingers, LOOK)
            how[:, k], more = when.float().mean(-1), self.put(i)
            does[:, more] = carried(mind, when[..., :REACH], of[k], len(i), mind.feel(self.codes[row[k], :CODE], self.signs[row[k]]), self._work(mind, free, row)[k], self._ticks(rows)[more], self._lasts(rows)[more],
                                    free["late"][more])[0]
        hums = self.put(self._hums(rows, jat, which, turned, course))
        good, done, more = self._ahead(mind, rows, state, news, aim, does, far, known=(self.paid[row], how, free["at"], hums))
        hope, mean, wide, good = good, good.mean(0), good.std(0), good + more                  # a habit knows by itself what is told of the fingers, and a skill is foreseen without it
        if used.any():
            each = self.paid[row]
            paid = torch.zeros(GHOSTS, n, device=self.device).index_add(1, free["at"], how * each[:, 0] + how.square() * each[:, 1] + how.abs() * each[:, 2])
            paid = (paid + hums * torch.zeros(n, device=self.device).index_put((free["at"],), each[:, 6])).cpu().numpy()
            good = np.where(used, paid + ALIKE * (hope - mean) / (wide + .05), good)
            self.note(habits=used[acts].mean() if acts.any() else 0., pays=(paid.max(0) - paid.mean(0))[used].mean())
        mean, wide = good.mean(0), good.std(0)
        real, tried, (to, i, ghost, whose) = self._try_out(mind, rows, acts, picks, turned, other, jat, which, press)
        hope[to, i], done[to, i] = hope[ghost, whose], done[ghost, whose]                      # a hand that another copy has tried, as long as they are one
        if tried.any():
            first = (s["twin"][rows] < 0) | (s["twin"][rows] == rows) | (s["age"][rows] >= s["part"][rows])
            self.note(foresaw=np.mean([np.corrcoef(good[:, i], real[:, i])[0, 1] if good[:, i].std() > 1e-6 else 0. for i in np.flatnonzero(tried & first)] or [0.]), brings=((real.max(0) - real.mean(0)) / (real.std(0) + 1e-6))[tried].mean())
            good = np.where(tried, real, good)
        if tried.any():
            mean, wide = good.mean(0), good.std(0)
            s["firm"][rows[tried]] = np.where(np.isin(rows[tried], [b for p in self.looking if p["stays"] for b in p["at"]]), SOON, LOOK)
        due = (new | (good[1] < mean - wide / 2)) & (s["firm"][rows] <= 0) | tried
        best = np.where(due, np.where(asked & (good[1] >= good.max(0)), 1, good.argmax(0)), 1) * acts
        pressing = asked & (press[0, :, 0] >= 0)
        taken = ((best != 0) | tried | asked) & (due | ~pressing) & acts                       # where nothing is due, a body goes on with what is left of its course
        i, j = np.flatnonzero(taken), np.flatnonzero(taken[jat])
        on, of = i[tried[i]], j[tried[jat[j]]]                                                 # what was tried out is lived, and nothing that rested there before or that the body would rather do meanwhile comes in between
        lucks[best[on], on] = np.where(np.arange(FINGERS) == picks[best[on], on, None], 1e3, 0)
        sways[best[jat[of]], of] = np.where(np.arange(len(VALUES)) == turned[best[jat[of]], of, None], 1e3, 0)
        for_ = np.where(tried, np.inf, np.where(due, 2 * self._while(n), s["luck_left"][rows])).astype(np.float32)
        luck[i] = s["luck"][rows[i]] = lucks[best[i], i]
        k = i[(best[i] != 1) | asked[i]]
        s["course"][rows[k]], s["beat"][rows[k]] = np.where(pressing[k, None], press[best[k], k], -1), 0
        chosen = (press[best, all_] != s["last"][rows, :1]).any(1)                             # to go on is no choice; to begin a course is one, at its first moment
        s["luck_left"][rows[i]], new[i] = for_[i], np.where(pressing[i], chosen[i], np.where(best[i] != 0, best[i] > 1, new[i]))
        sway[j] = s["sway"][rows[jat[j]], which[j]] = sways[best[jat[j]], j]
        s["sway_left"][rows[jat[j]], which[j]], moved[j] = for_[jat[j]] + 1, other[best[jat[j]], j]
        keen, aimed = (good.max(0) - mean) / (wide + .05) / 2 * acts, np.flatnonzero(acts & s["own"][rows] & s["aimed"][rows])
        if (led & acts).any():
            self.note(led_on=(good[-1] >= good.max(0))[led & acts].mean(), led_to=((done[-1] - done.mean(0)) / REACH)[led & acts].mean())
        self.note(ran=(best > 1).sum() / max(acts.sum(), 1), keen=keen.sum() / max(acts.sum(), 1), nearer=(done[best, all_] - done.mean(0))[aimed].mean() / REACH if len(aimed) else 0.)
        s["good"][rows] = (hope - NEARER * done)[best, all_]                                   # what is done of a goal counts from no particular place
        return keen, hope[best, all_]

    def _kinds(self, mind: Mind, rows, press: tuple, turns, sways, turned, other, jat, which) -> tuple:
        """What hands the bodies are about to try out, where that is for the mind to choose (kinds.py): it goes in the place of the ghosts' own, changes sways, turned and other, or lucks and picks. Gives back which finger they
        press in each of the coming moments, (GHOSTS, rows, LOOK), or -1 where a hand holds on to one; and for whom hands were chosen so, (rows,)."""
        s, law, place, (buttons, lucks, picks) = self.seat, None, np.full(self.cfg["seats"], -1), press
        courses, asked = np.full((GHOSTS, len(rows), LOOK), -1), np.zeros(len(rows), bool)

        def by(each, slope):                                                                   # Mind.worth_trying
            each, slope = each.detach().cpu().numpy(), slope.detach().cpu().numpy()

            def worth(kinds, far):
                x = np.log(np.clip(far, 0, 2) + .02) / 2
                return each[kinds] + x * slope[0] + x * x * slope[1] / 2
            return worth
        turning, pressing = by(mind.kind_worth, mind.kind_far), by(mind.kind_pays, mind.kind_apart)
        place[rows] = np.arange(len(rows))
        since = s["age"] - s["part"]
        self.looking = [p for p in self.looking if (place[p["at"]] >= 0).all() and not ((s["twin"][p["at"]] >= 0) & (since[p["at"]] >= 0) & (since[p["at"]] < REACH)).any()]    # who has just gone a way of its own goes on with it
        for p in self.looking:
            p.pop("picked", None)
            if not p["kinds"] or not p["sheets"]:
                continue
            law, at, kin, joints, n = law or mind.sheet(), p["at"], self._kin(p), p["joints"], len(p["at"])
            asked[place[at[np.isin(kin, list(p["kinds"]))]]] = True
            if not joints:
                i, f, picked = place[at], p["fingers"], np.full((GHOSTS, n), -1)
                leans, now, one = buttons[i, :f], s["last"][at, 0], (s["twin"][at] >= 0) & (s["age"][at] < s["part"][at])
                now, hands = np.where(now < 0, leans.argmax(1), now), np.repeat(picks[:, i, None], LOOK, 2)    # who goes for goals of its own holds on to what its ghosts do
                for g, held in p["kinds"].items():
                    c = np.flatnonzero(kin == g)
                    every, may = zip(*(held.hands(self.dice, now[b], picks[0, i[b]], leans[b], law, p["sheets"][g]) for b in c))
                    picked[:, c] = held.pick(self.dice, pressing, np.stack(every), may[0], GHOSTS, one[c]).T
                    for b, x in zip(c, every):
                        hands[:, b] = x[picked[:, b]]
                ghost, first = np.arange(GHOSTS)[:, None], hands[:, :, 0]
                lucks[ghost, i, first] = (buttons + lucks)[:, i].max(2) - buttons[i, first] + 1
                picks[:, i], courses[:, i], p["picked"] = first, hands, picked
                continue
            k, of = np.flatnonzero(np.isin(jat, place[at[np.isin(kin, list(p["kinds"]))]])), np.full(len(rows), -1)    # who goes for goals of its own keeps its ghosts
            of[place[at]] = np.arange(n)
            b, j = of[jat[k]], which[k]
            leans, chance, now, one = np.zeros((n, joints, len(VALUES))), s["turn"][at, :joints].astype(int), s["turn"][at, :joints].astype(int), (s["twin"][at] >= 0) & (s["age"][at] < s["part"][at])
            leans[b, j], chance[b, j] = turns[k], turned[0, k]
            hands, picked = np.repeat(now[None], GHOSTS, 0), np.full((GHOSTS, n), -1)
            for g, held in p["kinds"].items():
                i = np.flatnonzero(kin == g)
                every, may = zip(*(held.hands(self.dice, now[c], chance[c], leans[c], law, p["sheets"][g]) for c in i))
                picked[:, i] = held.pick(self.dice, turning, np.stack(every), may[0], GHOSTS, one[i]).T
                for c, x in zip(i, every):
                    hands[:, c] = x[picked[:, c]]
            to, ghost, p["picked"] = hands[:, b, j], np.arange(GHOSTS)[:, None], picked
            sways[ghost, k, to] = (turns + sways)[:, k].max(2) - turns[k, to] + 1
            turned[:, k], other[:, k] = to, to != now[b, j]
        return courses, asked

    def _hums(self, rows, jat, which, turned, press) -> np.ndarray:
        """What the sheets tell of several hands of these bodies beside what they tell of their fingers one by one, (GHOSTS, rows): see habits.py. press, (GHOSTS, rows, LOOK), are those that change on the way; -1: held on to."""
        out, place, law = np.zeros((GHOSTS, len(rows)), np.float32), np.full(self.cfg["seats"], -1), None
        place[rows] = np.arange(len(rows))
        for p in self.packs:
            if not ((p["joints"] or p["kinds"]) and p["sheets"] and any(x.looks for x in p["sheets"].values()) and (place[p["at"]] >= 0).any()):
                continue
            if law is None:
                law, hands = self.mind.sheet(), np.zeros((GHOSTS, len(rows), int(which.max()) + 1 if len(jat) else 0))
                hands[:, jat, which] = np.asarray(VALUES)[turned]
            kin = self._kin(p)
            for g, sheet in p["sheets"].items():
                i = place[p["at"][kin == g]]
                i = i[i >= 0]
                if not p["joints"]:
                    i = i[press[0, i, 0] >= 0]
                if sheet.looks and len(i):
                    out[:, i] = sheet.hums(law, hands[:, i, :p["joints"]] if p["joints"] else pressed(press[:, i], p["fingers"]))
        return out

    def _try_out(self, mind: Mind, rows, acts, picks, turned, other, jat, which, press) -> tuple:
        """Where a world can be split the hands of all ghosts are lived for a while, each by a copy of the whole world that nobody watches. What comes of it is no foresight: it is what comes. It teaches the law of the hand,
        and in some of the packs it chooses the hand and goes into the habit of the body as well. As long as copies are one the best that any of them has tried is there for all: it takes the place of the worst of their own, in picks,
        turned, other and press. Gives back how good it was, (GHOSTS, rows), and for whom that counts, is known and sets the hands apart; and what took whose place: (ghost, row, ghost it was, row it was of)."""
        s, n, real, tried, asked, moved = self.seat, len(rows), np.zeros(picks.shape, np.float32), np.zeros(len(rows), bool), {}, []
        place = np.full(self.cfg["seats"], -1)
        place[rows] = np.arange(n)
        for p in self.looking:
            at = p["at"]
            if joints := p["joints"]:
                hands, k = np.repeat(s["turn"][at, :joints][None], GHOSTS, 0), np.flatnonzero(np.isin(jat, place[at]))
                hands[:, np.searchsorted(at, rows[jat[k]]) if (np.diff(at) > 0).all() else [int(np.flatnonzero(at == b)[0]) for b in rows[jat[k]]], which[k]] = turned[:, k]
            elif press[0, place[at[0]], 0] >= 0:
                hands = press[:, place[at]]                                                    # a copy: what is carried through may change yet
            else:
                hands = self.now["hand"][at, picks[:, place[at]]]
            asked.setdefault(p["hand"], {})[p["id"]] = p, hands
        for i, plan in [(self.crew.ask(h, "futures", {j: ((x.astype(np.float32) - 4) / 4 if p["joints"] else x, LOOK, self.tells, OF_ONE if p["stays"] else None) for j, (p, x) in plan.items()}), plan) for h, plan in asked.items()]:
            told = self.crew.answer(i)
            for j, (p, _) in plan.items():
                if told is Gone and j == self.crew.fatal.get(i):
                    self.shun(p["name"])
                p["looks"] = told is not Gone and j in told                                    # where no answer came, none is asked for again
            for j, (gain, cost, over, done, ticks, ends, seen, late) in [(j, told[j]) for j, (p, _) in plan.items() if p["looks"]]:
                (p, hands), kin = plan[j], self._kin(plan[j][0])
                at, i = p["at"], place[p["at"]]
                raw, unit, most = np.stack([gain, cost], -1), np.sqrt(s["square"][at]) + 1e-8, np.zeros((len(at), 2))
                np.maximum.at(most, kin, np.abs(raw).max((0, 1)))                              # as long as a body has met nothing, its copies measure what comes by the most that any of them was brought
                brought = np.clip(raw / np.where(s["met"][at] > 0, unit, most[kin] + 1e-8), -5, 5)
                gone = np.cumsum(over, 1) - over > 0
                own = s["own"][at]
                each = (brought * (np.array(WEIGHTS)[own.astype(int), :2] / mind.size[:2].cpu().numpy())).sum(-1) * (FADE ** (np.cumsum(ticks) - ticks))[:, None]
                worth, until = (each * np.where(gone, AFTER_END, 1)).sum(1), (each * ~gone).sum(1)
                fine = done.all(0)
                tried[i], real[:, i], p["late"] = p["heeds"] & fine & ~own & acts[i] & (worth.std(0) > 1e-6), worth, late
                one = (s["twin"][at] >= 0) & (s["age"][at] < s["part"][at])                    # they are still one: what any of them has tried counts for all
                for g in np.unique(kin[one]):
                    c = np.flatnonzero(one & (kin == g))
                    if len(c) < 2 or not p["heeds"] or own[c[0]] or not acts[i[c]].all() or not fine[c[0]]:
                        continue
                    came = np.where(done[:, c], worth[:, c], -np.inf)                          # time may have been up before all of them had lived to the end
                    (ghost, whose), to = np.unravel_index(came.argmax(), came.shape), came[:, 0].argmin()
                    tried[i[c]], real[:, i[c]] = came[done[:, c]].std() > 1e-6, np.where(np.arange(GHOSTS) == to, came[ghost, whose], came[:, 0])[:, None]
                    picks[to, i[c]], press[to, i[c]] = picks[ghost, i[c[whose]]], press[ghost, i[c[whose]]]
                    moved += [(to, b, ghost, i[c[whose]]) for b in i[c]]
                    if p["joints"]:
                        k = np.flatnonzero(np.isin(jat, i[c]))
                        other[to, k], turned[to, k] = True, hands[ghost, c[whose], which[k]]
                if seen is not None:
                    self._taught(p, hands, over, done, seen, float(ticks.mean()), acts[i] & ~s["dead"][at])
                p["often"] += 1
                p["due"], p["looks"] = s["age"][at[0]] + seldom(p), p["heeds"] or seen is not None    # sights that are too large were not brought along, and teach nothing
                law, held, hums = self.mind.sheet(), (hands - 4.) / 4 if p["joints"] else pressed(hands, p["fingers"]) if hands.ndim == 3 else hands, np.zeros(worth.shape, np.float16)
                for g, habit in p["habits"].items() if p["heeds"] else ():
                    who, sheet, kinds = np.flatnonzero((kin == g) & fine & ~own), p["sheets"].get(g), np.tile(AT_FIRST, (len(at), 1))
                    if sheet is None:
                        for b in who:
                            habit.tried(words(held[:, b].astype(np.float32)) if p["joints"] else word(hands[:, b]), worth[:, b], p["joints"])
                    else:
                        hums[:, kin == g], kinds = sheet.hums(law, held[:, kin == g]), p["picked"].T if "picked" in p else np.tile(BY_HAND if sheet.told[1] > 0 else AT_FIRST, (len(at), 1))    # what it told of them before it heard what came
                        sheet.heard(law, [(held[:, b], worth[:, b]) for b in who], int(s["age"][at[kin == g][0]]))
                    if g in p["kinds"] and "picked" in p and len(who):
                        p["kinds"][g].heard(hands[:, who].swapaxes(0, 1).astype(int), worth[:, who].T)
                    for b in who:
                        p.setdefault("tries", {}).setdefault(g, []).append({"age": s["age"][at[b]], "copy": b, "ticks": ticks.mean(), "hands": hands[:, b], "worth": worth[:, b],
                                                                            "until": until[:, b], "over": over.any(1)[:, b], "kinds": kinds[b], "place": self.y[:2, int(at[b])].cpu().numpy().astype(np.float16)})
                    if (account := self._account(p, g, sheet or habit)) is not None:
                        p.setdefault("accounts", {}).setdefault(g, []).append((p["t"], account))
                p["asked"] = p["t"]
                p.setdefault("lived", []).append((p["t"], int((done[:, :OF_ONE] if p["stays"] else done).sum())))    # of copies that stay one only those that had their turn
                if self.tells or p["heeds"]:                                                   # and from then on whoever remembers it learns what to make of hands that were tried out
                    p.setdefault("tried", []).append((p["t"], hands.astype(np.uint8 if hands.ndim == 3 else np.int32), worth.astype(np.float32), until.astype(np.float32), np.full(len(at), ticks.mean()), fine & ~s["dead"][at], ends, hums))
        return real, tried, np.array(moved, int).reshape(-1, 4).T

    def _taught(self, p: dict, hands: np.ndarray, over: np.ndarray, done: np.ndarray, seen: np.ndarray, ticks: float, who: np.ndarray):
        """All that was seen while hands were tried out tells what a hand does, and not what the body has lived itself: over, seen, (GHOSTS, moments, bodies, ..), hands, done, (GHOSTS, bodies, ..), as Pack.futures gives
        them back; who: whose hands count."""
        s, joints, kin, (copies, long), (rows, whole) = self.seat, p["joints"], self._kin(p), over.shape[:2], seen
        for g, sums in p["sums"].items():
            i = np.flatnonzero((kin == g) & who)
            if not len(i):
                continue
            b = p["at"][i]
            before = np.concatenate([s["turn"][b, None, :joints], s["turned"][b, :, :joints]], 1) if joints else s["last"][b]    # the newest comes first
            coming = hands[:, i] if not joints and hands.ndim == 3 else np.repeat(hands[:, i, None], long, 2)
            seq = np.concatenate([np.repeat(before[None, :, ::-1], copies, 0), coming], 2).astype(np.int64)    # (GHOSTS, bodies, LAGS + long, ..)
            last = np.stack([seq[:, :, LAGS - n:LAGS + long - n] for n in range(LAGS)], 3)
            ok = done[:, i, None] & (over[:, :, i].cumsum(1) == 0).swapaxes(1, 2) & (np.arange(long) >= LAGS - (s["age"][b] - s["born"][b])[:, None])    # no life may have ended or begun in the moments from which something could still show
            shows = np.concatenate([rows[:, :, i].astype(np.float32), whole[:, :, i].reshape(copies, 2 + long, len(i), REST, ROWS) * LOUD], 3).swapaxes(1, 2)
            sums.tried(shows, last, ok, joints, ticks)

    def _ticks(self, rows) -> torch.Tensor:
        """How long a moment lasts for these bodies, as it was lately."""
        return self.put(self.seat["pace"][rows].clip(1, 16))

    def _lasts(self, rows) -> torch.Tensor:
        """How much of what their hands do to what is seen through them is left in every trace: (rows, len(TAU), MINE)."""
        return self.put(self.eyes.lasts[rows])

    def _hands(self, mind: Mind, rows, free: dict, row, jat, picks, turned) -> torch.Tensor:
        """What several hands of every body do in one moment, (K, n, HEARD + LAGS * SHOWS). picks: (K, n), which place under the hand is pressed; turned: (K, joints), how far every joint is turned."""
        one = torch.zeros(len(picks), len(row), device=self.device)
        one[:, free["button"]] = (free["slot"][free["button"]] == self.put(picks)[:, free["at"][free["button"]]]).float()
        two = one.clone()
        if len(jat):
            v, scale = mind.values[self.put(turned)], self.put(1 / np.sqrt(self.seat["joints"][rows[jat]]).astype(np.float32))
            one[:, free["joint"]], two[:, free["joint"]] = v * scale, v * v * scale
        return hands_do(one, two, free["at"], len(rows), mind.feel(self.codes[row, :CODE], self.signs[row]), self._work(mind, free, row))

    def _work(self, mind: Mind, free: dict, row) -> torch.Tensor:
        """What the fingers under the hands have been found to bring about, (rows, LAGS * SHOWS): reckoned once in a moment."""
        if "work" not in free:
            free["work"] = self._bring(mind, row).flatten(1)
        return free["work"]

    def _bring(self, mind: Mind, row) -> torch.Tensor:
        return torch.cat([mind.work(self.feats[row, :2]), self.does[row]], -1)

    def _look(self, seat, present: bool = True):
        """What lies where states of these bodies stand, real ones or those of ghosts and thoughts: see notes.py."""
        return lambda re, im: torch.cat([x.read(x.at(seat, re, im), present) for x in self.lies], -1)

    @torch.no_grad()
    def _ahead(self, mind: Mind, rows, state: dict, news, aim, does, far, known: tuple | None = None) -> tuple:
        """How good it is to be where ghosts come to, and how much of a goal is done there. known: for hands that are held, what is known of the fingers from hands that were tried out, how far each of them is turned, and whose
        finger it is; how much better or worse that makes it comes last."""
        (re, im, way), more = go(mind, state, does, far), 0.
        good, done = how_good(mind, state, re, im, way, news, aim, self.weigh[self.put(self.seat["own"][rows].astype(int))] / mind.size,
                              self._look(self.put(rows), mind is self.mind))
        if known is not None:                                                                  # what is gained on the way is told by that as well
            gain, cost, _ = way[0].split((mind.scale.n, mind.scale.n, 1), -1)
            plain = (torch.stack([mind.scale.value(gain), mind.scale.value(cost)], -1) * (self.weigh[self.put(self.seat["own"][rows].astype(int))] / mind.size)[:, :2]).sum(-1)
            more = (mind.reckons(plain * LOOK / REACH, *known) * REACH / LOOK - plain).cpu().numpy()    # it has learned to tell what comes of a hand that is held for as long as hands are tried out
        return (good + FRESH * self.places.fresh(self.put(rows), re.transpose(0, 1), im.transpose(0, 1))).cpu().numpy(), done.cpu().numpy(), more

    def _steps(self, rows, x: dict, o: dict, tick, since, made):
        """What came of the steps that the upper levels have just ended: stretches of moves that brought more than was hoped for may become skills."""
        run = self.seat["run"][:, rows] + o["moved"].cpu().numpy() * ~x["jump"] + made
        did = o["did"].cpu().numpy()
        for level in (1, 2):
            i = np.flatnonzero(tick[level] & (since[level] >= 2) & ~x["jump"])
            i = i if len(i) <= 12 else self.dice.choice(i, 12, replace=False)
            self.skills.meet(did[level, i], since[level, i], run[level, i])
            if level == 1 and len(i):
                k = self.dice.integers(len(self.done), size=len(i))
                self.done[k, :KNOT], self.done[k, KNOT] = did[1, i], since[1, i]
        run[tick] = 0
        self.seat["run"][:, rows] = run

    def _wish(self, mind: Mind, lost, rows, like, state: dict, news, free: dict, row, jat):
        """New goals. Ghosts run ahead for twice as long as usual; some hold on to something, and some carry a stretch of moves through. What one of them has brought about and the others have not may be a goal: of
        the larger ones that which seems to lie just beyond reach."""
        s, m, i = self.seat, len(lost), self.put(lost)
        picks = np.where(self.now["free"][rows], self.dice.gumbel(size=(GHOSTS, len(rows), FINGERS)), -np.inf).argmax(-1)
        does, far = held(mind, self._hands(mind, rows, free, row, jat, picks, self.dice.integers(len(VALUES), size=(GHOSTS, len(jat))))[:, i], self._ticks(rows)[i], self._lasts(rows)[i], 2 * REACH, free["late"][i])
        does[-FOREIGN:] = F.pad(self.put(self.done[self.dice.integers(len(self.done), size=(FOREIGN, m)), :KNOT]), (0, WAY))
        part = {k: v[:, i] if k in PER_LEVEL else v[i] for k, v in state.items()}
        aims, large = changes(go(mind, part, does, far)[0])
        many = {k: v.unsqueeze(0).expand(GHOSTS, *v.shape) for k, v in part.items()}
        reach = mind.scale.value(mind.values_of(mind.core(mind.context(many, news[i].expand(GHOSTS, -1, -1), F.pad(aims, (0, 1), value=1.)))))[..., 3]
        best = ((reach - .35).abs() + .05 * torch.rand(GHOSTS, m, device=self.device) + 9 * (large < large.median(0).values)).argmin(0)
        r, all_ = rows[lost], torch.arange(m, device=self.device)
        s["aim"][r], s["aim_left"][r], s["along"][r], s["aimed"][r] = aims[best, all_].cpu().numpy(), 3 * far[0].cpu().numpy() * s["bold"][r], 0, (large[best, all_] > 1e-3 * mind.spread[1]).cpu().numpy()
        for k in ("aim", "aim_left", "along", "aimed"):
            s[k][rows] = s[k][rows[like]]
        self.note(wishes=m, reach=reach.mean(), large=(large[best, all_] / mind.spread[1]).mean())

    def _ponder(self, mind: Mind, h, seat, state: dict, like) -> np.ndarray:
        """Thought runs on in every body for as long as it expects to get further than its price; surprise makes it cheaper. Changes h, and gives back how many inner steps were made."""
        n = len(h)
        deep, on = np.zeros(n, np.uint8), torch.arange(n, device=self.device)
        curious = self.put((self.dice.random(n) < 1 / 8)[like])
        price = self.count["price"] / mind.quicken(state["q"][0].mean(1))
        stand, above = [state["re"][:2].clone(), state["im"][:2].clone()], mind.above(state["re"], state["im"], state["want"])
        for _ in range(DEEP):
            on = on[(mind.further(h[on]) > price[on]) | curious[on]]
            if not len(on):
                break
            ground = (above[:, on], state["read"][on], state["heed"][on], state["links"][on])
            h[on], (stand[0][:, on], stand[1][:, on]) = mind.think(h[on], (stand[0][:, on], stand[1][:, on]), ground, mind, self._look(seat[on]))
            deep[on.cpu().numpy()] += 1
        self.count["price"] = float(np.clip(self.count["price"] * np.exp(.03 * (deep.mean() - DEPTH)), 1e-6, 10))
        self.note(depth=deep.mean(), price=self.count["price"])
        return deep

    def _call(self, mind: Mind, h, rows, like, may, chance, likely, state: dict, news, aim, far) -> tuple:
        """Skills are called like fingers: one of those within reach, or the stretch of moves that thought has in mind. One is called where a step of the second level has just begun or a skill has come to its end,
        and then carried through. Chance proposes a few, thought always what it has in mind, and that one is called whose ghost has fared best, if that is better than where the hand is going already (far). Now and
        then, for bodies with a goal, a whole course is settled, and its steps are called."""
        s, n, all_ = self.seat, len(rows), np.arange(len(rows))
        mine, lasts = mind.asks(h)
        codes = np.concatenate([s["offer"][rows], mine.cpu().numpy()[:, None]], 1)
        spans = np.concatenate([s["offer_lasts"][rows], lasts.cpu().numpy()[:, None]], 1)
        lp = mind.calls(h, self.put(codes), self.put(spans)).cpu().numpy()
        some, apt, called = np.stack([(lp + chance(OFFER + 2)).argmax(1) for _ in range(PROPOSED)] + [np.full(n, OFFER + 1)]), np.zeros(n, np.float32), np.zeros(n, int)
        i = np.flatnonzero(may)
        if len(i):
            at = self.put(i)
            there = {k: v[:, at] if k in PER_LEVEL else v[at] for k, v in state.items()}
            good, *_ = self._ahead(mind, rows[i], there, news[at], aim[at], self.put(codes[i]).transpose(0, 1), self.put(np.maximum(spans[i], 1).astype(np.float32)).T)
            good = np.take_along_axis(np.concatenate([far[None, i], good]), some[:, i], 0)
            called[i] = np.take_along_axis(some[:, i], good.argmax(0)[None], 0)[0]
            apt[i] = (good.max(0) - good.mean(0)) / (good.std(0) + .05) / 2
            called, apt = called[like], apt[like]
        likely = likely + np.where(may, lp[all_, called], 0)
        i = np.flatnonzero(called)
        self._push(rows[i], codes[i, called[i] - 1], spans[i, called[i] - 1])
        k = i[called[i] <= OFFER]
        of = s["offer_of"][rows[k], called[k] - 1]
        np.add.at(self.skills.called, of[of >= 0], 1)
        self.note(dreamed=(called[k] == OFFER).mean() if len(k) else 0., asked=may.mean(), calls=len(k) / n, own=(len(i) - len(k)) / n, high=s["high"][rows].mean())
        if self.count["round"] % EVERY == 0:
            i = np.flatnonzero(may & s["own"][rows] & s["aimed"][rows] & (s["high"][rows] == 0) & ((s["twin"][rows] < 0) | (s["age"][rows] >= s["part"][rows])) & (s["age"][rows] > 16))
            if len(i):
                i = np.sort(self.dice.choice(i, min(COURSES, len(i)), replace=False))
                likely[i] -= lp[all_[i], called[i]]
                called[i] = np.where(self._settle(mind, rows[i], self.put(i), state, codes[i], spans[i]), OFFER + 2, 0)
                likely[i] += np.where(called[i] > 0, 0, lp[all_[i], 0])
        return likely, called, may & (called <= OFFER + 1), apt

    def _push(self, seats, codes, spans):
        """Skills that have been called, one for each of these bodies, above those that called them."""
        s = self.seat
        high = np.minimum(s["high"][seats], STACK - 1)
        s["stack"][seats, high], s["left"][seats, high], s["high"][seats], s["begun"][seats] = codes, spans, high + 1, True

    def _settle(self, mind: Mind, seats, i, state: dict, codes, spans) -> np.ndarray:
        """Whole courses to the goals of these bodies. Where one has settled, its steps lie ready one above the other, the first on top."""
        s, k = self.seat, self.dice.integers(len(self.done), size=(len(seats), 6))
        codes, spans = np.concatenate([codes, self.done[k, :KNOT]], 1), np.concatenate([spans, np.maximum(self.done[k, KNOT], 1)], 1)
        lived = []
        for b in seats.tolist():
            ks = self.memory.visits.get(int(s["visit"][b]), {})
            ks = [ks[j]["state"] for j in list(ks)[-8:]] or [None]
            lived.append(np.stack([np.stack([v["re"][1:3], v["im"][1:3]]) if v else np.stack([self.state["re"][1:3, b].cpu().numpy(), self.state["im"][1:3, b].cpu().numpy()]) for v in (ks * 8)[:8]], 2).astype(np.float32))
        above = mind.above(state["re"], state["im"], state["want"])[2]
        code, lasts, loose = settle(self.again.still, state["re"][1:3, i], state["im"][1:3, i], above[i], state["read"][i], state["links"][i], self.put(s["aim"][seats]), self.put((s["bold"][seats] - s["along"][seats]).clip(.2, 2)), self.put(codes), self.put(spans),
                                    self.put(np.stack(lived, 2)))
        holds = (loose < 1).cpu().numpy()
        self.note(settled=holds.mean(), loose=loose.median())
        total = lasts.cumsum(1)
        for step in range(code.shape[1] - 1, -1, -1):
            self._push(seats[holds], code[holds, step].cpu().numpy(), total[holds, step].cpu().numpy())
        return holds

    def broken(self, hand: int, culprit: int):
        """An engine has taken its helper with it. The bodies there are gone; the world that did it is avoided."""
        for p in self.crews[hand]:
            p["done"] = p["broken"] = True
            if p["id"] == culprit:
                self.shun(p["name"])
        for p in [p for p in self.flying if p["hand"] == hand]:                                # those on their way there are gone as well
            self.flying.remove(p)
            if p["id"] == culprit:
                self.shun(p["name"])
        self.crews[hand] = []

    def shun(self, name: str):
        """It may have been an accident; the third time it is none."""
        often = self.times["! " + name] = self.times.get("! " + name, 0) + 1
        self.times[name] = 10 ** 6 if often > 2 else self.times.get(name, 0) + 30
        if often > 2:
            self.ways.ways.pop(name, None)
            self.been.pop(name, None)
        print("  a helper broke down in", name, flush=True)

    # ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- one stretch
    def begin(self, p: dict):
        """A new stretch begins: what every body of this pack holds before the eye, the state it is in, and the skills that lie within its reach."""
        s, at, seat, (a, z) = self.seat, p["at"], self.put(p["at"]), p["rows"]
        self._grasp(p)
        offer = self.skills.offer(p["n"], self.dice)
        s["offer_of"][at], (s["offer"][at], s["offer_lasts"][at]) = offer, self.skills.take(offer)
        self._dream(p)
        one = at[(s["twin"][at] >= 0) & (s["age"][at] < s["part"][at])]
        for name in ("offer_of", "offer", "offer_lasts"):
            s[name][one] = s[name][s["twin"][one]]
        p["first"] = {"state": {k: (v[:, seat] if k in PER_LEVEL else v[seat]).cpu().numpy().astype(np.float16) for k, v in self.state.items()}, "codes": self.codes[a:z].cpu().numpy().astype(np.float16), "paid": self.paid[a:z].cpu().numpy().astype(np.float16),
                      "feats": [thin(*(x[i:i + p["fingers"]].cpu().numpy() for x in (self.feats, self.touched))) for i in range(a, z, p["fingers"])],
                      "keys": [s["piece"][b][s["held"][b]] for b in at], **{k: s[k][at].copy() for k in ("last", "turn", "turned", "age", "clock", "lives", "held", "offer", "offer_lasts", "moved", "whole")}}

    def _grasp(self, p: dict):
        """What the hand has done in this visit up to now tells anew which numbers answer to it, and from now on the bodies of this pack see by that. The world has not moved: so what a body holds itself to be, where its
        steps began, and what its fingers have been found to bring about, is told in the new words as well; and what is seen through the hand is counted from what it was on average."""
        s, at, seat, before = self.seat, p["at"], self.put(p["at"]), self.eyes.sure[p["at"]]
        new, p["looked"] = {g: x.learn() for g, x in p["sums"].items()}, {g: x.looks for g, x in p["sums"].items()}
        p["grasp"] = [new.get(g) for g in self._kin(p).tolist()]
        for b, code in zip(at.tolist(), p["grasp"]):
            self._turn(b, code)
        was = self.y[:, seat]
        self.y[:, seat] = now = self._through(torch.cat([self.own[:, seat], was[..., MINE:]], -1), at)
        for k in ("re", "a_re"):
            self.state[k][:, seat] += (now - was).unflatten(-1, (SLOTS, PAIRS))
        s["usual"][at, N:] = 0
        for i, left in enumerate(still_true(self.eyes.sure[at], before)):
            if left < 1:
                self.feats[p["rows"][0] + i * p["fingers"]:p["rows"][0] + (i + 1) * p["fingers"], :, :, :MINE] *= float(left)
        self.does[p["rows"][0]:p["rows"][1]] = self.put(np.concatenate([does(c, p["fingers"], p["joints"]) for c in p["grasp"]]))
        self.note(sees=np.mean([c is not None for c in p["grasp"]]), **({"trusts": self.eyes.sure[at].sum() / (self.eyes.sure[at] > 0).sum()} if any(p["grasp"]) else {}))

    def _dream(self, p: dict):
        """Between two stretches a body dreams of a world that does not exist: half of its slots and half of the threads of its plastic sheets are those of a body in an unrelated world. Ghosts carry skills of
        both through it, and blends of one's with the other's. What gets farthest there lies within reach from now on, to be tried in the real world."""
        s, awake = self.seat, lambda at: at[(self.seat["who"][at] == 0) & (self.seat["age"][at] > 0)]                                                                                       # noqa: E731
        at, foreign = awake(p["at"]), awake(np.concatenate([q["at"] for q in self.packs if q["family"] != p["family"]] + [np.zeros(0, int)]))
        if not len(at) or not len(foreign):
            return
        n, other = len(at), self.dice.choice(foreign, len(at))
        half, thin = (self.put(np.argsort(self.dice.random((n, many)), 1) < many // 2) for many in (SLOTS, KEYS))
        state, here, there = {}, self.put(at), self.put(other)
        for k, v in self.state.items():
            x, y = (v[:, i] if k in PER_LEVEL else v[i] for i in (here, there))
            state[k] = torch.where(half.view(1, n, SLOTS, *[1] * (x.ndim - 3)), x, y) if k in ("re", "im", "q") else torch.where(self.mind.crossed(half, thin), x, y) if k == "links" else x
        codes, spans, of = (np.stack([s[k][i, j] for i in (at, other) for j in (0, 1)]) for k in ("offer", "offer_lasts", "offer_of"))
        both = np.stack([codes[i] + codes[j] for i in (0, 1) for j in (2, 3)])
        known = np.concatenate([of >= 0, np.stack([(of[i] >= 0) & (of[j] >= 0) for i in (0, 1) for j in (2, 3)])])
        codes, spans = np.concatenate([codes, both / (np.sqrt(np.square(both).mean(-1, keepdims=True)) + 1e-6)]), np.concatenate([spans, np.stack([(spans[i] + spans[j]) / 2 for i in (0, 1) for j in (2, 3)])])
        nought = torch.zeros(n, device=self.device)
        news = news_of(nought, nought, nought, nought, self._ticks(at), nought + 4, self.put(s["clock"][at]))
        good, *_ = self._ahead(self.mind, at, state, news, self.put(np.concatenate([s["aim"][at], s["aimed"][at][:, None]], 1).astype(np.float32)), self.put(codes), self.put(np.maximum(spans, 1).astype(np.float32)))
        best, i = np.where(known, good, -np.inf).argmax(0), np.flatnonzero(known.any(0))
        s["offer"][at[i], -1], s["offer_lasts"][at[i], -1], s["offer_of"][at[i], -1] = codes[best[i], i], spans[best[i], i], np.concatenate([of, np.full_like(of, -1)])[best[i], i]
        self.note(blends=(best >= len(of)).mean())

    def end(self, p: dict):
        """What happened goes into memory, one stretch for every body."""
        s, w, f, n, joints = self.seat, self.paper, p.pop("first"), p["fingers"], p["joints"]
        mine, kin, since, lives, tried, accounts, _ = np.flatnonzero(s["who"][p["at"]] == 0), self._kin(p), {}, {}, p.pop("tried", []), p.pop("accounts", {}), p.pop("lived", None)
        for i in mine.tolist():
            b = p["at"][i]
            if not w["sure"][:, b].any():                                                      # whoever was carried along a way in flight has nothing to remember of it
                continue
            pt, c = np.nonzero(np.arange(PIECES) < w["count"][:, b, None])
            r = {"visit": int(s["visit"][b]), "k": int(s["k"][b]), "chapter": self.count["chapter"], "name": p["name"], "sights": int(s["sights"][b]), "where": p["where"], "fingers": n, "joints": joints,
                 "key_i": np.flatnonzero(f["held"][i]).astype(np.int16), "key_b": pack(f["keys"][i]), "pt": pt.astype(np.int16), "pi": w["index"][pt, b, c], "pb": pack(w["piece"][pt, b, c]),
                 "clock0": float(f["clock"][i]), "lives0": float(f["lives"][i]), "tick": w["tick"][:, b].copy(), "turn": w["turn"][:, b, :joints].copy() if joints else w["finger"][:, b].copy(),
                 "drawn": np.packbits(w["drawn"][:, b, :joints or 1]),
                 "before": None if f["age"][i] == 0 else np.concatenate([f["turn"][i, None, :joints], f["turned"][i, :, :joints]]) if joints else f["last"][i].copy(), "free_t": None, "codes": f["codes"][i * n:i * n + n].copy(),
                 "feats": f["feats"][i], "signs": p["signs"][i * n:i * n + n].cpu().numpy().astype(np.int8), "state": {k: (f["state"][k][:, i] if k in PER_LEVEL else f["state"][k][i]).copy() for k in STATE},
                 "own": bool(s["own"][b]), "led": w["lent"][:, b].copy(), "want": fold(w["want"][:, b]), "aim": fold(w["aim"][:, b]), "offer": f["offer"][i].astype(np.float16), "offer_lasts": f["offer_lasts"][i].astype(np.float16), "moved": f["moved"][i].astype(np.float16), "grasp": p["grasp"][i]}
            r.update({k: w[k][:, b].copy() for k in ("round", "dt", "gain", "cost", "ended", "jump", "sure", "count", "logp", "acts", "err", "deep", "keen", "called", "asked", "apt", "hit", "brought", "begun")})
            if "whole" in f:                                                                   # a stretch that had begun before this was kept goes without
                r["whole"] = pack_whole(np.concatenate([(f["whole"][i] if f["age"][i] else w["whole"][0, b])[None], w["whole"][:, b]]))
            if looks := p.get("looked", {}).get(int(kin[i])):                                  # so often had hands been tried out for the code by which it saw
                r["looks"] = looks
            told = accounts.get(int(kin[i]), [])
            if told or n <= FINGERS and f["paid"][i * n:i * n + n].any():                                       # what was known by then of what every finger brings: when the stretch began, and after every time that hands were tried out in it
                r["paid"], r["paid_t"] = np.stack([f["paid"][i * n:i * n + n]] + [x.astype(np.float16) for _, x in told]), np.array([t for t, _ in told], np.int16)
            if any(fine[i] for *_, fine, _, _ in tried) and not (r["own"] and not self.tells):    # what several hands have really brought from the same place
                looks = [(t, hands[:, i], worth[:, i], until[:, i], ticks[i], hums[:, i]) for t, hands, worth, until, ticks, fine, _, hums in tried if fine[i]]
                r["tried"] = {k: np.array(x, kind) for k, x, kind in zip(("t", "hands", "worth", "until", "ticks", "hums"), zip(*looks), (np.uint8, None, *[np.float16] * 4))}
                if "paid" in r and p["heeds"]:                                                 # and how often that had been done before
                    r["tried"]["before"] = np.rint(np.expm1(3. * r["paid"][np.searchsorted(r["paid_t"], r["tried"]["t"]), 0, 8].astype(float))).astype(np.int32)
                ends = [ends for *_, fine, ends, _ in tried if fine[i] and ends is not None]      # and where each of them has led, as far as that is not the same
            if r.get("tried") and ends:
                index = np.stack([x["index"][i] for x in ends])
                r["tried"].update(index=index, whole=np.stack([x["whole"][:, i] for x in ends]), **{k: pack(np.concatenate([x[k][:, i, x["index"][i] >= 0].swapaxes(0, 1).reshape(-1, PIECE) for x in ends])) for k in ("was", "end")})
            if s["masked"][b]:
                ft, fs = np.nonzero(w["free"][:, b])
                r["free_t"], r["free_s"], r["free_f"] = ft.astype(np.int16), fs.astype(np.uint8), w["hand"][ft, b, fs]
            if not all(np.isfinite(x).all() for x in (*r["state"].values(), *(r[k] for k in ("logp", "err", "keen", "apt")))):    # nobody could ever learn from it
                continue
            first, u, again = s["twin"][b], int(s["part"][b] - s["age"][b] + T), False         # the moment of this stretch at which the copies of one body parted
            if first >= 0 and u >= 0:
                if not all(np.array_equal(w[k][:u + 1, b], w[k][:u + 1, first]) for k in ("count", "index", "piece", "dt", "gain", "cost", "ended")):
                    p["one"] = False                                                           # a world that does not keep them alike
                elif u < T - 1:
                    r["fork"] = (int(s["visit"][first]), r["k"], u)
                elif b != first:                                                               # what they lived as one is remembered once, or once for each of them that has tried out hands of its own
                    again = p["stays"] and "tried" in r and (kin[:i] == kin[i]).sum() < OF_ONE
                    if not again:
                        continue
            if not again:
                self.ended.append((int(b), p["family"], r))
                p["sums"][int(kin[i])].once(r, f["keys"][i], w["piece"][pt, b, c], since)
            self.fresh.append((r["visit"], r["k"]))
            self.memory.add(r, self.dice)
            if "fork" in r:
                lives.setdefault(int(kin[i]), []).append((r, f["keys"][i], w["piece"][pt, b, c]))
        for g, some in lives.items():
            p["sums"][g].parted(*zip(*some))
        self._used(p, p.pop("asked", -T))
        self._fates(p)
        if p["rests"] is not None and p.get("gone", {}).get("returns"):                        # the life in which they were led is held on to for as long as one of them still lives it
            over = self.now["past"][p["at"]].reshape(p["worlds"], -1).all(1)
            p["rests"] = np.where(over & ~over.all(), p["rests"].min() - 1, p["rests"])
        s["k"][p["at"]] += 1
        self.times[p["family"]][1] += T * p["n"] * p["stride"]
        p["t"], at = 0, p["at"][mine]
        if p.get("back") is not None and s["lent"][at].any():                                  # these are still led to where one has been before; for them the visit begins when their hands are let go
            p["best"], p["stale"], p["windows"], p["mark"], p["was"] = np.array([1e30, -1e30]), 0, 0, (1.,), (1.,)
            return
        # where nothing more is learned, the pack gets ready to leave: neither foresight nor gain has been better than ever before for a while
        sure = w["sure"][:, at]
        err, gain = (w["err"][:, at, :2].mean(-1) * sure).sum() / max(sure.sum(), 1), w["raw"][:, at].sum() / w["dt"][:, at].sum()
        better = err < .95 * p["best"][0] or gain > p["best"][1] + .1 * abs(p["best"][1]) + 1e-6
        p["best"] = np.array([min(p["best"][0], err), max(p["best"][1], gain)])
        p["stale"], p["windows"] = 0 if better else p["stale"] + 1, p["windows"] + 1
        if len(at):                                                                            # where the uppermost level was most surprised, once the place was known
            age = s["age"][at] - T + np.arange(T)[:, None]
            top = w["err"][:, at, -1] * sure * (age >= T // 2)
            t, i = np.unravel_index(int(top.argmax()), top.shape)
            if top[t, i] > p.get("mark", (1.,))[0]:
                p["mark"] = (float(top[t, i]), int(mine[i]), int(age[t, i]))
        if (s["part"][p["at"]] >= s["age"][p["at"]]).all():                                    # all of them are still one
            p["was"] = p.get("mark", (1.,))
        here = np.array([p["cost"] / p["n"], p["ram"] / p["worlds"]])
        self.known[p["family"]] = tuple((.7 * np.array(self.known.get(p["family"], here)) + .3 * here).tolist())
        p["done"] = p["windows"] >= 2 and (p["stale"] >= 3 or p["windows"] * T >= LONGEST)
        if p["done"] and s["own"][at].any():
            bold = np.log(s["bold"][at[s["own"][at]]]).mean()
            self.bold[p["family"]] = float(np.exp(.5 * np.log(self.bold.get(p["family"], 1.)) + .5 * bold))
        if p["done"]:                                                                          # what the visit has changed in the body that foresaw best goes into the library
            wrong = np.where(sure.any(0), (w["err"][:, at, :2].mean(-1) * sure).sum(0) / np.maximum(sure.sum(0), 1), np.inf)
            wrong[~np.isin(at, [q for q, _, _ in self.ended])] = np.inf                        # of copies that are one only the first has something to tell
            b = at[int(wrong.argmin())]
            if wrong.min() < np.inf:
                self.library.enter(self.state["links"][b].cpu().numpy(), next(r for q, _, r in reversed(self.ended) if q == b), p["family"], self.pushers.steps)

    def _used(self, p: dict, looked: int):
        """Where copies have gone separate ways in this stretch, it shows which hands pay. looked: when hands were last tried out in it."""
        if p["stays"] and not (p["looks"] and p["one"]):
            self.go_apart(p)
        if not p["looks"]:                                                                     # nothing is tried out any more, or this world cannot be split after all: what was found out until then stays
            p["sheets"] = {g: sheet for g, sheet in p["sheets"].items() if sheet.looks}
        s, w, kin, joints = self.seat, self.paper, self._kin(p), p["joints"]
        for g, habit in p["habits"].items():
            if g in p["sheets"]:                                                               # it learns from what is tried out for real
                continue
            at = p["at"][kin == g]
            u = int(s["part"][at[-1]] - s["age"][at[-1]]) + T                                  # the moment at which they parted
            if len(at) < 2 or not 0 <= u < T - 1:
                continue
            hands = words((w["turn"][u:-1, at, :joints].astype(np.float32) - 4) / 4) if joints else word(w["finger"][u:-1, at])
            habit.learn(hands, w["gain"][u + 1:, at] * WEIGHTS[0][0] + w["cost"][u + 1:, at] * WEIGHTS[0][1], joints, looked + LOOK <= u)
            self._account(p, g, habit)

    def _account(self, p: dict, g: int, held: Habit | Sheet) -> np.ndarray | None:
        """What a sheet or a habit holds of every finger is told to the mind, for one body and all its copies. On a board there are thousands of fingers, and nobody tries them out: of those nothing is kept in memory."""
        told, n = held.account(self.mind.sheet()) if isinstance(held, Sheet) else held.account(p["fingers"], p["joints"]), p["fingers"]
        for i in np.flatnonzero(self._kin(p) == g).tolist():
            self.paid[p["rows"][0] + i * n:p["rows"][0] + i * n + n] = self.put(told)
        return told if n <= FINGERS else None

    def _fates(self, p: dict):
        """Where the futures of one life have parted, they come to a halt at the end of a stretch: how good has it been in each of them since then, and how good is it to be where it has come to?"""
        s, w, at = self.seat, self.paper, p["at"]
        u = int(s["part"][at[0]] - s["age"][at[0]]) + T                                        # the moment at which they parted
        if not p["one"] or u >= T - 1:
            return
        weigh, (earned, left) = np.array(WEIGHTS)[s["own"][at].astype(int)] / self.mind.size.cpu().numpy(), p["earned"]
        brought = w["gain"][:, at] * weigh[:, 0] + w["cost"][:, at] * weigh[:, 1] + w["brought"][:, at] * weigh[:, 3]
        for t in range(max(u + 1, 0), T):
            earned, left = earned + left * brought[t], left * FADE ** w["dt"][t, at] * np.where(w["ended"][t, at], AFTER_END, 1)
        p["earned"], p["rests"] = (earned, left), ((earned + left * s["good"][at]) * (s["who"][at] == 0)).reshape(p["worlds"], -1).sum(1)

    # --------------------------------------------------------------------------------------------------------------------------------------------------------------- what was learned before
    def look_up(self):
        """Where the present is foreseen badly, what was learned in other worlds is tried on the moments just lived. Every sheet goes on from what does best for it; others that fit are kept going beside it."""
        ended, self.ended, began = [(b, f, r) for b, f, r in self.ended if self.seat["visit"][b] == r["visit"]], [], time.perf_counter()
        self.count["loan"] = min(self.count.get("loan", 0.) + LIBRARY * getattr(self, "lived", 0.), 4 * self.count.get("look", 1.))    # seconds that may go into it; and what it takes for one body
        wrong = lambda r: float((r["err"][:, :2].mean(1) * r["sure"]).sum() / max(r["sure"].sum(), 1))                                                                                       # noqa: E731
        ended = {b: (b, f, r) for b, f, r in ended}                                            # the last stretch of every body
        turn = self.dice.random() < .5                                                         # those with others going on beside them, and those who foresee worst, take turns
        ended = sorted(ended.values(), key=lambda e: ((e[0] in self.beside) != turn, -wrong(e[2])))[:max(0, int(self.count["loan"] / self.count.get("look", 1.)))]
        ended = [e for e in ended if e[0] in self.beside or wrong(e[2]) > .3]
        for b in [b for b in self.beside if self.seat["visit"][b] < 0]:
            self.beside.pop(b)
        if not ended or not self.library.entries:
            return
        self._renew_entries()
        links, ids = [], []
        for b, _, r in ended:
            also = self.beside.pop(b, [])
            picks = [i for i in self.library.some(self.dice) if i not in [a[0] for a in also]]
            rows = [r["state"]["links"]] + [a[1] for a in also] + [x.cpu().numpy() for i in picks for x in [self.mind.lent(self.put(self.library.entries[i]["links"].astype(np.float32))).detach()]]
            ids.append(([None] + [a[0] for a in also] + picks + [None] * 20)[:16])
            links.append((rows + [rows[0]] * 20)[:16])
        links = self.put(np.stack(links, 1).astype(np.float32))                                # (tries, bodies, ..)
        err, last = self.again.relive([r for _, _, r in ended], links, self.count["chapter"])
        parts = [torch.tensor([i for i, s in enumerate(SHEET_OF) if s == q]) for q in range(SHEETS)]
        for j, (b, family, _) in enumerate(ended):
            all_ = 0.
            for i in {i for i in ids[j] if i in self.library.entries}:
                self.library.entries[i]["tried"] += 1
            for q in range(SHEETS):
                e, sure = lead(err[:, :, j, q].numpy().astype(np.float64))
                all_, best = all_ + e, int(e.argmin())
                if sure[best] > DOUBT:
                    self.state["links"][b].index_copy_(0, parts[q].to(self.device), last[best, j, parts[q]].to(self.device))
                    self.library.helped(ids[j][best], family, q)
                self.note(adopted=sure[best] > DOUBT, fits=e[best], **({"saves": 1 - e[best]} if sure[best] > DOUBT else {}))
            keep = [k for k in np.argsort(all_, kind="stable").tolist() if ids[j][k] is not None and all_[k] < 1.05 * all_.min()][:2]
            if keep:
                self.beside[b] = [(ids[j][k], last[k, j].numpy().copy()) for k in keep]
            self.note(tried=1)
        spent = time.perf_counter() - began
        self.count["loan"], self.count["look"] = self.count["loan"] - spent, .8 * self.count.get("look", spent / len(ended)) + .2 * spent / len(ended)

    def _renew_entries(self):
        """The slow weights have moved on: the entries that wait longest are learned again from their fragments, from birth or from what they were, whichever then foresees better."""
        now, old = self.pushers.steps, sorted(self.library.entries.items(), key=lambda e: e[1]["made"])[:4]
        old = [e for _, e in old if now - e["made"] > AGED]
        if old:
            links = torch.stack([self.mind.born.detach().expand(len(old), -1, -1), self.put(np.stack([e["links"] for e in old]).astype(np.float32))])
            err, last = self.again.relive([e["fragment"] for e in old], links, self.count["chapter"])
            again = err.sum(0).nan_to_num(torch.inf).argmin(0).numpy()[:, SHEET_OF][..., None]    # for every sheet
            for j, e in enumerate(old):
                e["links"], e["made"] = np.where(again[j], last[1, j], last[0, j]).astype(np.float16), now
            self.note(renewed=len(old))

    def grow_older(self):
        """Now and then the mind is remembered as it is, to be played against later."""
        steps = self.pushers.steps
        if steps - max([e["made"] for e in self.elders.values()], default=-SINCE) >= SINCE:
            self.count["elders"] += 1
            self.elders[self.count["elders"]] = {"made": steps, "mind": self._elder({k: v.cpu().numpy().astype(np.float16) if v.is_floating_point() else v.cpu().numpy().copy() for k, v in self.mind.state_dict().items()})}
            free = [k for k in sorted(self.elders)[:-1] if not (self.seat["who"][self.seat["visit"] >= 0] == k).any()]
            if len(self.elders) > ELDERS and free:                                             # so that some are young and some are old
                made = {k: self.elders[k]["made"] for k in self.elders}
                near = {k: min((steps - made[j]) / (steps - made[k]) if made[j] > made[k] else 1 for j in made if j != k) for k in free}
                self.elders.pop(max(near, key=lambda k: near[k] if k != min(made) else 0))

    def _elder(self, weights: dict) -> Mind:
        mind = Mind()
        mind.load_state_dict({k: torch.from_numpy(v.astype(np.float32) if v.dtype == np.float16 else v) for k, v in weights.items()}, strict=False)     # what it did not have yet does nothing
        return mind.to(self.device).eval().requires_grad_(False)

    # ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- going on
    def learn(self) -> bool:
        """Hands the pushers one update: some stretches just lived and, for each, a few older ones. Whether there was enough to learn from."""
        hands, part, again = self.pushers.hands, self.cfg["batch"] // self.pushers.hands, self.cfg["again"]
        fresh = [self.memory.visits[v][k] for v, k in self.fresh[-STOCK * self.cfg["batch"]:] if k in self.memory.visits.get(v, {})]    # what had to wait too long is learned from as an older one, if chance wills it
        new = max(1, int(part / (1 + again) if again else np.clip(len(fresh) / (3 * hands), part / 5, part / 2)))    # what lies ready serves for three updates; what is gone through more than five times teaches nothing any more
        self.fresh = [(r["visit"], r["k"]) for r in fresh]
        if len(fresh) < new * hands:
            return False
        order = sorted(range(len(fresh)), key=lambda i: (fresh[i]["round"][0], fresh[i]["visit"]))     # those that lived side by side come together
        parts, taught, used = [], self.library.taught(), set()
        for g in self.dice.permutation(len(order) // new)[:hands].tolist():
            batch = [fresh[i] for i in order[g * new:(g + 1) * new]]
            used.update(order[g * new:(g + 1) * new])
            batch += self.memory.draw(part - new, self.dice, MOST * max(1, part // 16) - sum(map(self.memory.hands, batch)), begun=batch)
            parts.append((batch, [(b, glimpse(o)) for b, r in enumerate(batch) for o in self.memory.others(r, 2, self.dice)], self.count["chapter"], taught, self.looks.some(self.dice)))
        self.pushers.submit(parts)
        self.fresh = [key for i, key in enumerate(self.fresh) if i not in used]
        self.taught_from += part * hands
        return True

    def feed(self):
        """The pushers never wait for the mind, nor the mind for them: as soon as less than two updates lie before them they get another one."""
        self.made += self.pushers.collect(late=AHEAD)
        while self.pushers.open < AHEAD and self.learn():
            pass

    def go_on(self, last: bool = False) -> tuple:
        """One chapter: live it, while the slow weights learn from what was lived before; move on; take the weights as they are by now. last: everything is kept after it, and nothing should still be open then."""
        began, self.hush = time.perf_counter(), last
        for _ in range(20):
            if not self.packs:                                                                 # at the very beginning, or when all worlds were lost at once
                self.move_on()
                self.welcome()
        if not self.packs:
            raise RuntimeError("no world opens its door here")
        self.signs_of, self.taught_from, before = {}, 0, self.count["moments"]
        self.live()
        self.look_up()
        a = time.perf_counter()
        self.lived = a - began
        self.move_on()
        while self.cfg["again"] and self.learn():                                              # so often and no less, however long it takes; meanwhile the helpers bring together what has parted and open the next worlds
            self.made += self.pushers.collect(self.crew.nudge, AHEAD - 1)
        signs, self.made = self.made + self.pushers.collect(self.crew.nudge, 0 if self.cfg["again"] else AHEAD), []
        self.pushers.take(self.mind)                                                           # an update may be under way: then some of them are one step farther than others
        self.places.fade()
        for x in self.lies:
            x.fade()
        self.grow_older()
        self.skills.fade()
        b = time.perf_counter()
        self.welcome()
        tidy()
        c = time.perf_counter()
        self.count["chapter"] += 1
        self.count["seconds"] += c - began
        self.count["passes"] = .9 * self.count.get("passes", 2.) + .1 * self.taught_from * T / max(self.count["moments"] - before, 1)    # how often a moment is learned from
        return signs, {"live": a - began, "learn": b - a, "doors": c - b}

    # ------------------------------------------------------------------------------------------------------------------------------------------------------------------- saving, resuming
    def keep(self, path: str):
        """Everything, so that the same life goes on: weights, optimizer, chances, states, codes, clocks, memories, and the place in every world. Now and then what was kept before is laid aside: should
        something in the mind run away, it can go back to where all was well; and a mind that is out of its senses is not kept at all."""
        live = self.put(np.flatnonzero(self.seat["visit"] >= 0))
        if len(live) and not all(float(self.state[k][:, live].abs().max()) < 1e3 for k in ("re", "im")):
            raise RuntimeError("the state of the mind has run away: what was kept before stays as it is")
        self.made += self.pushers.collect()
        aside = os.path.exists(path) and self.count["chapter"] - self.count.get("aside", -SINCE) >= ASIDE
        if aside:
            self.count["aside"] = self.count["chapter"]
        home = lambda x: {k: v.cpu() if isinstance(v, torch.Tensor) else v for k, v in x.items()}                                                                                            # noqa: E731
        kept = {"cfg": self.cfg, "slow": self.pushers.keep(), "chance": (torch.get_rng_state(), self.dice.bit_generator.state, torch.cuda.get_rng_state(self.device) if self.device.type == "cuda" else None),
                "count": self.count, "times": self.times, "known": self.known, "bold": self.bold, "homes": self.homes, "seat": self.seat, "state": home(self.state), "paper": self.paper,
                "fresh": self.fresh, "memory": self.memory, "skills": self.skills, "done": self.done, "library": self.library, "ways": self.ways, "looks": self.looks, "been": self.been, "usual": self.usual, "bodies": self.bodies, "scouted": self.scouted, "beside": self.beside, "places": self.places.keep(), "notes": self.lies[0].keep(), "given": self.lies[1].keep(),
                "elders": {k: (e["made"], {n: v.cpu().numpy() for n, v in e["mind"].state_dict().items()}) for k, e in self.elders.items()}}
        kept["packs"] = [({**home(p), "feats": p["feats"][p["touched"]].cpu()}, self.crew.answer(i)) for p, i in [(p, self.crew.ask(p["hand"], "keep", p["id"])) for p in self.packs]]
        kept["packs"] = [(p, place) for p, place in kept["packs"] if place is not Gone and "rest" in place]     # what a helper has taken with it cannot be kept
        with open(path + ".new", "wb") as f:
            pickle.dump(kept, f, 5)
        if aside:
            with contextlib.suppress(OSError):                                                 # not every disk can give a file two names
                os.link(path, path + ".aside")
                os.replace(path + ".aside", path + ".old")
        os.replace(path + ".new", path)
        with open(path + ".json", "w") as f:                                                   # so that the newest of several can be found without opening them
            json.dump({**{k: self.count[k] for k in ("chapter", "moments", "visits", "seconds")}, "updates": self.pushers.steps, "families": len({p["family"] for p in self.packs}), "bodies": sum(p["n"] for p in self.packs)}, f)

    @staticmethod
    def _carry(kept: dict) -> list:
        """What a checkpoint of an earlier program lacks is added, so that the same life goes on in the grown one. Gives back what was added."""
        grown, memory = [], kept["memory"]
        if "bodies" not in kept:                                                               # from before bodies were remembered: all in which it has been may practise from now on
            kept["bodies"] = {n: {"family": f, "joints": fingers, "reads": 0, "spells": 0, "met": kept["times"].get(n, 0), "fits": True} for n, (f, joints, sights, fingers) in kept.get("been", {}).items()
                              if joints and sights <= WIDEST // EDGE and kind_of(n) is Split}
        kept.setdefault("bold", {})                                                            # from before a goal could lie farther away than ghosts run
        kept.setdefault("looks", Looks())                                                      # and from before it was kept what hands had brought that were tried out
        kept["scouted"] = {n: s for n, s in kept.get("scouted", {}).items() if s["fits"]}      # and from before there were scouts; where none could go this program or this machine may let them
        if "usual" not in kept:                                                                # and from before gains were measured against what is usual
            kept["usual"], ways = {}, kept["ways"].ways
            for name, w in list(ways.items()):
                rate = usually(w["sums"], w["ticks"]) if w["best"] <= 0 and len(w["sums"]) > 32 else 0.
                kept["usual"][name] = w["family"], rate
                if rate < 0:
                    del ways[name]
            grown.append(f"what is usual in {sum(rate < 0 for _, rate in kept['usual'].values())} worlds that only take")
        kept["seat"].pop("brisk", None)                                                        # half of the packs had quick hands for a while
        kept["state"] = {k: torch.as_tensor(v) for k, v in mended(kept["state"]).items() if k in STATE}    # what the program has ceased to keep is gone
        for p, _ in kept["packs"]:
            p["tried"] = [x for x in p.get("tried", ()) if len(x) > 6]                         # hands that were tried out before it was seen where they lead
            p.setdefault("used", torch.zeros(len(p["codes"])))
            if "first" in p:
                p["first"]["state"] = mended(p["first"]["state"])
        for seat in [kept["seat"]] + [p["first"] for p, _ in kept["packs"] if "first" in p]:   # and one when a finger heard of what came for two moments more, and a joint for none
            if "last3" in seat:
                seat["last"] = np.pad(seat.pop("last3"), ((0, 0), (0, LATE - 2)), constant_values=-1)
        for key in [k for k in memory.order if not memory.visits[k[0]][k[1]]["sure"].any()]:   # and one when stretches were kept in which nobody knew what was done
            memory.order.remove(key)
            memory._drop(key)
        for p, _ in kept["packs"]:
            if "one" not in p:                                                                 # from before one life could have several futures: twins pointed at each other
                p.update(one=False, rests=None, was=(1.,), twin=np.where(p["twin"] < 0, -1, np.minimum(p["twin"], np.arange(p["n"]))))
                kept["seat"]["twin"][p["at"]] = np.where(p["twin"] < 0, -1, p["at"][p["twin"]])
        if kept["count"]["form"] < 5:                                                          # what a connection had learned was gone after some dozen moments: the last number of its state acts as well now, and lasts
            kept["count"]["form"], last = 5, slice(-WAYS * KEYS, None)                         # and the sheet of hope has other keys, so that what lay between the old ones and its ways out means nothing
            for w, rate in [(kept["slow"]["weight"], -3.), (kept["slow"]["first"], 0.), (kept["slow"]["second"], 0.)] + [(w, None) for _, w in kept["elders"].values()]:
                w["law_in.weight"][:, PLASTIC - 1] = w["born"][:, -1] = w["born"][last] = 0
                w["law_out.weight"][[PLASTIC - 1, -1]] = w["law_out.bias"][PLASTIC - 1] = 0
                if rate is not None:
                    w["law_out.bias"][-1] = rate
                if "law_own" in w:
                    w["law_own"][:, PLASTIC - 1] = w["law_own"][..., PLASTIC - 1] = w["law_own"][..., -1] = 0
            entries = list(kept["library"].entries.values())
            for s in [kept["state"]] + [p["first"]["state"] for p, _ in kept["packs"] if "first" in p] + [r["state"] for ks in memory.visits.values() for r in ks.values()] + [e["fragment"]["state"] for e in entries] + entries:
                if "links" in s:
                    s["links"] = s["links"] * 1
                    s["links"][..., -1] = s["links"][..., last, :] = 0
            for e in entries:                                                                  # and each of them is learned again soon
                e.update(made=-10 ** 9, helped={k: v for k, v in e["helped"].items() if k[1] < SHEETS - 1})
            kept["beside"] = {}
            grown.append("a part of every plastic connection that lasts; hope that ghosts can ask")
        if kept["count"]["form"] < 6:                                                          # what the world gave at a place, and took, is read there as well, after everything else
            kept["count"]["form"] = 6
            for w in [kept["slow"][k] for k in ("weight", "first", "second")] + [w for _, w in kept["elders"].values()]:
                for k in ("core_in.weight", "recall.weight"):
                    if k in w:
                        w[k] = np.pad(w[k], ((0, 0), (0, 2 * GIVEN)))
            kept["state"]["read"] = F.pad(kept["state"]["read"], (0, 2 * GIVEN))
            for s in [p["first"]["state"] for p, _ in kept["packs"] if "first" in p] + [r["state"] for ks in kept["memory"].visits.values() for r in ks.values()] + [e["fragment"]["state"] for e in kept["library"].entries.values()]:
                if "read" in s and s["read"].shape[-1] < READ:                                 # an entry of the library may share its fragment with memory
                    s["read"] = np.pad(s["read"], [(0, 0)] * (s["read"].ndim - 1) + [(0, 2 * GIVEN)])
            grown.append("what was given at the places")
        if kept["count"]["form"] < 7:                                                          # what a finger brings about has a part of its code for itself, and moves leave a trace of it
            kept["count"]["form"], old = 7, CODE - DEED
            records = [r for ks in memory.visits.values() for r in ks.values()] + [e["fragment"] for e in kept["library"].entries.values()] + [p["first"] for p, _ in kept["packs"] if "first" in p]
            for x in [p for p, _ in kept["packs"]] + records:
                if x["codes"].shape[1] < WORDS:                                                # an entry of the library may share its fragment with memory; and there was a time when all levels had the same words
                    v = np.asarray(x["codes"])
                    v = np.pad((np.tile(v, LEVELS) if v.shape[1] == old else v).reshape(-1, LEVELS, old), ((0, 0), (0, 0), (0, DEED))).reshape(-1, WORDS)
                    x["codes"] = torch.from_numpy(v) if isinstance(x["codes"], torch.Tensor) else v
            for x in records:
                x["state"] = mended(x["state"])
            for w in [kept["slow"][k] for k in ("weight", "first", "second")] + [w for _, w in kept["elders"].values()]:
                w["newborn"] = np.pad(w["newborn"], (0, DEED))
                for k in ("touch.layers.0.weight", "hand_in.weight", "finger_code.weight"):     # it lies between what was there of the code before and the mark
                    w[k] = np.concatenate([w[k][:, :old], np.zeros((len(w[k]), DEED), w[k].dtype), w[k][:, old:]], 1)
            grown.append("what a finger brings about")
        if kept["count"]["form"] < 8:                                                          # a key that is always there leads to every number of every latent, and has a law of its own that begins as that of its level
            kept["count"]["form"], more = 8, ((0, EVER), (0, 0))
            for w, still in [(kept["slow"][k], k == "first") for k in ("weight", "first", "second")] + [(w, False) for _, w in kept["elders"].values()]:
                w["born"], w["law_own"] = np.pad(w["born"], more), np.concatenate([w["law_own"], w["law_own"][:LEVELS] * (not still)])
            kept["state"]["links"] = F.pad(kept["state"]["links"], (0, 0, 0, EVER))
            entries = list(kept["library"].entries.values())
            for s in [p["first"]["state"] for p, _ in kept["packs"] if "first" in p] + [r["state"] for ks in memory.visits.values() for r in ks.values()] + [e["fragment"]["state"] for e in entries] + entries:
                if "links" in s and s["links"].shape[-2] < LINKS:                              # an entry of the library may share its fragment with memory
                    s["links"] = np.pad(s["links"], [(0, 0)] * (s["links"].ndim - 2) + [*more])
            for e in entries:                                                                  # and each of them is learned again soon
                e["made"] = -10 ** 9
            kept["beside"] = {}
            grown.append("connections from a key that is always there")
        if kept["count"]["form"] < 9:                                                          # what hands do is learned from all that was lived, and not only where copies of one body parted: how far that is to be trusted begins anew
            kept["count"]["form"] = 9
            for k in ("weight", "first", "second"):
                kept["slow"][k]["doubt"] = np.zeros_like(kept["slow"][k]["doubt"])
        if kept["count"]["form"] < 10:                                                         # every finger is found to bring something about number by number; what that means to the upper levels has yet to be learned
            kept["count"]["form"], start = 10, Mind.led().numpy().reshape(LEVELS, len(TAU), DEED + SHOWS, N)[:, :, :DEED + N]
            for w, still in [(kept["slow"][k], k in ("first", "second")) for k in ("weight", "mean", "first", "second") if k in kept["slow"]] + [(w, False) for _, w in kept["elders"].values()]:
                if "lead" in w:
                    old, new = w["lead"].reshape(LEVELS, len(TAU), DEED, N), start * (not still)
                    new[:, :, :DEED] = old
                    w["lead"] = new.reshape(LEVELS, -1, N).astype(np.float32)
            grown.append("what every finger is found to bring about")
        if kept["count"]["form"] < 11:                                                         # the sight is seen through the hand as well; those that were the mind before have not learned what to make of it, and go on without
            kept["count"]["form"] = 11
            for w, still in [(kept["slow"][k], k in ("first", "second")) for k in ("weight", "mean", "first", "second") if k in kept["slow"]] + [(w, True) for _, w in kept["elders"].values()]:
                Life.led_on(w, still)
            for k in {"usual", "trail", "scent"} & set(kept["seat"]):
                kept["seat"][k] = np.pad(kept["seat"][k], ((0, 0), (0, MINE)))
            visits, who = kept["seat"]["visit"], kept["seat"]["who"]
            first = {r["visit"]: r["fork"][0] for ks in memory.visits.values() for r in ks.values() if "fork" in r}
            first.update({int(v): int(visits[p["at"][g]]) for p, _ in kept["packs"] for v, g in zip(visits[p["at"]], Life._kin(p))})
            litters, sums, here = {}, {}, set(first.get(v, v) for v in visits.tolist())
            for v, ks in memory.visits.items():
                litters.setdefault(first.get(v, v), []).extend(ks.values())
            for v, rs in litters.items():
                all_ = grasp_all(rs, unpack)
                if v in here:                                                                  # only of those that are still here it is asked for again
                    sums[v] = all_
            for p, _ in kept["packs"]:                                                         # the stretch that they are in began without a code, and ends without one
                p["grasp"], p["sums"] = [None] * p["n"], {g: sums.get(int(visits[p["at"][g]])) or Grasp(p["sights"], int(visits[p["at"][g]])) for g in np.unique(Life._kin(p)[who[p["at"]] == 0]).tolist()}
            grown.append("what is seen through the hand")
        if kept["count"]["form"] < 12:                                                         # a sight as a whole was told in other numbers, that nobody read any more
            kept["count"]["form"] = 12
            for x in (kept["seat"], kept["paper"], *(p for p, _ in kept["packs"]), *(p["first"] for p, _ in kept["packs"] if "first" in p), *(r for ks in memory.visits.values() for r in ks.values())):
                for k in ("glance", "scene", "scenes", "slid", "dyes", "paints", "blank"):
                    x.pop(k, None)
        kept["seat"].setdefault("firm", np.zeros(len(kept["seat"]["visit"]), np.float32))      # and one when no hand was tried out for real
        kept["seat"].setdefault("born", np.zeros(len(kept["seat"]["visit"]), int))
        kept["seat"].pop("habit", None)                                                        # what a habit holds of the fingers is told finger by finger
        for p, _ in kept["packs"]:
            p.setdefault("habits", {g: Habit() for g in p["sums"] if not kept["seat"]["own"][p["at"][g]]})
            p.setdefault("heeds", bool(p.get("looks")))
            p.setdefault("often", PARTS if p["heeds"] else ENOUGH)
            p.setdefault("stays", False)                                                       # the copies of visits that had begun before this go separate ways
            p.setdefault("due", 0)
            p.setdefault("kinds", {})
            p.setdefault("sheets", {})                                                         # and one when a habit had learned from hands that were tried out: until its visit ends a body keeps it
            p["tried"] = [x if len(x) > 7 else (*x, np.zeros(x[2].shape, np.float16)) for x in p.get("tried", [])]
            many = len(p["codes"])
            p.setdefault("paid", torch.zeros(many, PAID))                                      # and one when the mind was not told what its fingers had brought when hands were tried out
            for habit in p["habits"].values():
                habit.__dict__.update({k: v for k, v in Habit().__dict__.items() if k not in habit.__dict__})
            p.setdefault("feats", torch.zeros(0, SIDES, LAGS, N))                              # those of which anything is known, one after another
            p.setdefault("touched", torch.zeros(many, dtype=torch.bool))
            if "first" in p:
                p["first"].setdefault("feats", [None] * p["n"])
                p["first"].setdefault("paid", np.zeros((many, PAID), np.float16))
        for w in [kept["slow"][k] for k in ("weight", "first", "second")] + [w for _, w in kept["elders"].values()]:
            if "rest" in w:                                                                    # for a while the drive of a level went quiet where it was surprised: of that only stays how strong it is
                w["drive"] = w.pop("rest")[0]
        memory.used = sum(memory.size(r) for ks in memory.visits.values() for r in ks.values())    # what has grown takes more room
        return grown

    @staticmethod
    def led_on(rows: dict, still: bool = False):
        """Slow weights from before the sight was seen through the hand: the straight way gets its new rows as they begin, or, still, as nothing."""
        if "lead" in rows and rows["lead"].shape[1] < WAY:
            new = Mind.led().numpy().reshape(LEVELS, len(TAU), DEED + SHOWS, N) * (not still)
            new[:, :, :DEED + N] = rows["lead"].reshape(LEVELS, len(TAU), DEED + N, N)
            rows["lead"] = new.reshape(LEVELS, WAY, N).astype(np.float32)

    @staticmethod
    def _widen(kept: dict, seats: int):
        """More seats than there were; the new ones are empty."""
        more = seats - kept["cfg"]["seats"]
        if more <= 0:
            return
        kept["cfg"]["seats"] = seats
        for k, v in kept["state"].items():
            at = 1 if k in PER_LEVEL else 0
            kept["state"][k] = torch.cat([v, torch.zeros(*v.shape[:at], more, *v.shape[at + 1:], dtype=v.dtype)], at)
        for part, per in (("seat", ("lost", "run")), ("paper", None)):
            for k, v in kept[part].items():
                at = 1 if per is None or k in per else 0
                kept[part][k] = np.concatenate([v, np.zeros((*v.shape[:at], more, *v.shape[at + 1:]), v.dtype)], at)
        kept["seat"]["visit"][-more:] = -1

    @classmethod
    def take_up(cls, path: str, workers: int = 4, device: str = "cpu", devices: list | None = None, **change) -> "Life":
        """change: what is different on this machine (seats, room, batch, again, leave, scouts, drill)."""
        with open(path, "rb") as f:
            kept = pickle.load(f)                                                              # noqa: S301 - our own checkpoint
        self = cls.__new__(cls)
        self.device = torch.device(device)
        grown = cls._carry(kept)
        wished = change.pop("seats", 0) or 0
        cls._widen(kept, wished)
        kept["cfg"].update({"drill": 0, **{k: v for k, v in change.items() if v is not None}})    # bodies practise only where that is asked for: never in what is lived as a guest
        kept["memory"].room = kept["cfg"]["room"]
        kept["memory"].shrink(np.random.default_rng(0))                                        # another machine may have had room for more
        tidy()
        kept["count"].pop("again", None)                                                       # there was a time when the mind and its learners waited for each other
        for k in ("cfg", "count", "times", "known", "bold", "homes", "seat", "state", "paper", "fresh", "memory", "skills", "done", "library", "ways", "looks", "been", "usual", "scouted", "beside", "bodies"):
            setattr(self, k, kept[k])
        self.most = wished or self.cfg["seats"]
        self.seat, self.paper, self.state = {**self._blank_seat(), **self.seat}, {**self._blank_paper(), **self.paper}, {k: v.to(self.device) for k, v in self.state.items()}
        self.elders = {k: {"made": made, "mind": self._elder(w)} for k, (made, w) in kept["elders"].items()}
        self.places = Places.take_up(kept.get("places"), self.cfg["seats"], self.device)
        self.lies = [Notes.take_up(kept.get(name), self.cfg["seats"], self.device, *kind) for name, kind in zip(("notes", "given"), KINDS)]
        self.workers, self.mind, self.dice = workers, Mind().to(self.device), np.random.default_rng()
        self.pushers = self.learners(self.mind, self.cfg["seed"], devices=devices)
        self.new = self.pushers.take_up(kept["slow"])
        self.pushers.take(self.mind)
        self.state.update({k: v for k, v in self.mind.start(self.cfg["seats"], self.device).items() if k not in self.state})    # what the program has learned to keep since then
        for p, _ in kept["packs"]:
            p["feats"] = torch.zeros(len(p["touched"]), SIDES, LAGS, N).index_put((p["touched"],), p["feats"])
            p.update({k: p[k].to(self.device) for k in ("codes", "signs", "used", "feats", "touched", "paid")})
            if "first" in p:
                born = self.mind.start(p["n"], self.device)
                p["first"]["state"].update({k: born[k].cpu().numpy().astype(np.float16) for k in STATE if k not in p["first"]["state"]})
                p["first"] = {**{k: self.seat[k][p["at"]] for k in ("offer", "offer_lasts", "moved", "turned")}, **p["first"]}
        if self.new or grown:
            print("the program has grown since:", ", ".join(self.new + grown), flush=True)
        self.packs = [p for p, _ in kept["packs"]]
        self._rooms()
        asked = []
        for p, place in kept["packs"]:
            p["hand"] %= self.hands
            if "guide" not in p:                                                               # whoever was finding out who it is has not come along
                p.pop("sought", None)
            p["term"] = self.crew.term[p["hand"]]                                              # that of the helper which is asked: should it die over one of them, the others it has taken up are lost as well
            asked.append(self.crew.ask(p["hand"], "take", p["id"], place))
            self.crew.ask(p["hand"], "seat", p["id"], p["at"])
        for p, i in zip(self.packs, asked):
            told = self.crew.answer(i)
            if told is Gone or not told["n"]:                                                  # its bodies have to go on elsewhere
                print("  could not go back to", p["name"], told, flush=True)
                p["done"] = p["broken"] = True
            else:
                p["splits"], p["looks"] = told["splits"], bool(p.get("looks") and told["looks"])
        self.seat["visit"][np.setdiff1d(np.arange(self.cfg["seats"]), np.concatenate([p["at"] for p in self.packs] + [np.zeros(0, int)]))] = -1
        torch.set_rng_state(kept["chance"][0])
        self.dice.bit_generator.state = kept["chance"][1]
        if self.device.type == "cuda" and len(kept["chance"]) > 2 and kept["chance"][2] is not None:
            torch.cuda.set_rng_state(kept["chance"][2], self.device)
        return self

    def finish(self):
        self.scouts.end()
        self.errands.end()
        self.pushers.end()
        self.crew.end()
