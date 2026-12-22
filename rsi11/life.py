"""A life: the system inquires into the laws around it, and becomes better at it in two respects by its own work.

A *mind* is a tongue (what it says readily: ``tongue.py``) and a way (how it goes about a law: ``inquiry.py``). A day has three parts:

1. it inquires into the laws of its world, all of them with a small purse, then again those that it did not find with a purse four times as large, and
   so on until the day's units are spent. So what it saves on the laws that have become easy goes into those that are still hard;
2. it learns a new tongue from the sentences that held (never from a published formula, and never told whether a law is right by anything but asking);
3. it looks for a better way. It tries steps, each by itself, on laws that it did not find: those of its way and of its notes, blind changes of them, and
   chance ones, many on a few laws and those that found something on more. The steps that found most are put into its present way, one at a time, and one way is
   made of them all: first the step that finds most for its units, then the one that finds most for its units among the laws that are left, and so on. These
   ways are not judged by what they find today but by what they make of the system: with each of them it inquires into some laws, learns from the
   sentences that held, and is then tried on other laws, beside itself with its present way and the same chance to learn. The best is taken. A way that asks for
   things about which the tongue has no habits yet can only be found like this. The steps are noted for the next day.

What is done on a day is done with the mind of the day before: what was learnt is used to learn. The arms differ in what may change: ``self`` both,
``tongue`` or ``way`` one of the two; and ``once`` is not allowed to use what it learnt: it gets the units of the whole life of ``self`` in a single day, finds with the
mind of birth, looks for a way as ``self`` does on its first day, again and again from the start, and learns once from all of it.
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from multiprocessing import get_context

import numpy as np

from rsi11 import engine as E, inquiry as Q, laws as L, tongue as T


@dataclass
class Mind:
    tongue: T.Tongue = field(default_factory=T.birth)
    way: tuple = Q.BIRTH
    notes: tuple = ()                        # steps that found something, for the next day's trials


# ---------------------------------------------------------------- inquiries, many at a time

_CACHE = {}                                  # what a process worked out about the last few tongues it used, some 50 MB each


def _worked_out(serial) -> dict:
    if serial not in _CACHE:
        while len(_CACHE) >= 3:
            _CACHE.pop(next(iter(_CACHE)))
        _CACHE[serial] = {}
    return _CACHE[serial]


def _one(job):
    key, tongue, way, units, seed, *step = job
    law = L._all()[key]
    f, ranges = L.ask(law)
    q = Q.Inquiry(tongue, way, seed, _worked_out(tongue.serial))
    with np.errstate(all="ignore"):
        tree = q.law(f, ranges, units, *step)
        if tree is not None:                                     # it looks once more itself before it says that it knows
            X, y = q._table(q.all[("law",)], 64)
            v = np.full(1, np.nan) if X is None else E.value(tree, X)
            if X is None or not np.all(np.abs(v - y) <= 1e-6 * np.abs(y) + 1e-9 * np.abs(y).mean()):
                tree = None
    return key, tree, q.spent, q.asked, q.sentences


_POOL = None


def pool():
    global _POOL
    if _POOL is None:
        _POOL = get_context("fork").Pool(int(os.environ.get("RSI11_PROCESSES", os.cpu_count() or 1)))
    return _POOL


_SERIAL, _CPU = [0], [0.0]


def spent_cpu() -> float:
    """CPU seconds of this process and of the inquiries that were made in others."""
    return time.process_time() + _CPU[0]


def _many(jobs: list) -> list:
    R = pool().map(_timed, jobs, chunksize=max(1, min(16, len(jobs) // 64)))
    _CPU[0] += sum(r[1] for r in R)
    return [r[0] for r in R]


def _timed(job):
    c0 = time.process_time()
    return _one(job), time.process_time() - c0


def serial(tongue):
    """A number for the workers, under which they keep what they worked out about it."""
    if not hasattr(tongue, "serial"):
        _SERIAL[0] += 1
        tongue.serial = (os.getpid(), _SERIAL[0])


def inquire(mind: Mind, keys: list, units: int, seed: int) -> list:
    """One inquiry a law. The outcome follows from the arguments, not from the number of processes."""
    serial(mind.tongue)
    jobs = [(k, mind.tongue, mind.way, units, [seed, i]) for i, k in enumerate(keys)]
    return _many(jobs)


# ---------------------------------------------------------------- changing the way

MOST, NOTES, FUTURES = 8, 16, 10             # steps of a way, and of the notes; ways that are followed into the future a day
SIZES = (0, 1, 1, 1, 2, 2, 3, 4)
TRIES = (1, 2, 3, 5, 8, 12, 20)


def places(rng) -> tuple:
    return tuple(sorted(rng.choice(Q.PLACES, size=int(rng.integers(0, 3)), replace=False).tolist()))


def tidy(step: tuple) -> tuple:
    k, kind, inner, outer, b, s, n = step
    if k == 0:
        return (0, Q.HOLD, (), (), b, 0, 1)
    return (k, kind, inner if kind != Q.OPEN else (), outer if kind == Q.HOLD else (), b, s, n)


KINDS = (Q.HOLD, Q.HOLD, *Q.MOVES)


def a_step(rng) -> tuple:
    return tidy((int(rng.choice(SIZES)), str(rng.choice(KINDS)), places(rng), places(rng), int(rng.integers(6, 21)), int(rng.integers(0, 4)), int(rng.choice(TRIES))))


def changed(step: tuple, rng) -> tuple:
    """One or two blind changes of a step."""
    old = list(step)
    for _ in range(int(rng.integers(1, 3))):
        new, which = a_step(rng), int(rng.integers(7))
        old[which] = int(np.clip(old[4] + rng.integers(-4, 5), 6, 24)) if which == 4 else new[which]
    return tidy(tuple(old))


def worth(units: float, purse: int) -> float:
    """What it is worth to have found a law with so many units: most of it for having found it, and up to a fifth for having been quick."""
    return 0.8 + 0.2 * float(np.clip(np.log(purse / max(units, 1)) / np.log(purse / 2000), 0, 1)) if units <= purse else 0.0


@dataclass
class Setting:
    units: int = 100_000                     # purse of an inquiry when ways are compared; and of a day, for every law of the world
    steps: int = 240                         # steps tried a day
    sample: tuple = (16, 60)                 # laws that it did not find, on which all of them are tried; laws on which the best quarter is
    follow: tuple = (150, 200)               # laws from which it learns with each of the ways in question; laws on which it is then tried
    share: float = 0.8                       # part of the open laws that make up one life's world


def world_of(seed: int, share: float) -> list:
    keys = sorted(x.key for x in L.pool("open", "biology"))
    rng = np.random.default_rng([11, 1, seed])
    return [keys[i] for i in sorted(rng.permutation(len(keys))[:round(share * len(keys))])]


def explore(mind: Mind, world: list, total: int, seed: int):
    """What it finds with ``total`` units: {law: the sentences}, the units spent."""
    found, spent, todo, purse, r = {}, 0, list(world), 1024, 0
    while todo and total - spent > 256 * len(todo):
        each = (total - spent) // len(todo)
        each = each if each < 4 * purse else purse               # what is left would not do for another round: all of it now
        for key, tree, units, _, sentences in inquire(mind, todo, each, seed + r):
            spent += units
            if tree is not None:
                found[key] = sentences
        todo, purse, r = [k for k in todo if k not in found], 4 * purse, r + 1
    return found, spent


def live(seed: int, days: int, arm: str = "self", s: Setting = Setting(), say=print, budget=None, start: Mind | None = None) -> list:
    """The minds of a life, day 0 (birth) to the last, with what each day cost and brought. ``budget``: for ``once``, the units that a life
    of ``self`` spent on its laws and on its way."""
    world, rng = world_of(seed, s.share), np.random.default_rng([11, 2, seed])
    mind, kept = start or Mind(), {}
    out = [{"day": 0, "mind": mind, "laws": 0, "ways": 0, "found": 0, "known": 0}]
    if arm == "once":
        found, laws = explore(mind, world, budget[0], 1_000_000 * seed)
        tongue, unknown = T.learn([p for v in found.values() for p in v]), set(world) - set(found)
        ways, candidates, r = 0, [Q.BIRTH], 0
        while ways < budget[1]:                                  # every round is a first day; what one finds is of no use to the next
            w, _, c = better_way(mind, {}, unknown, world, s, rng, 1_000_000 * seed + 1000 * r + 500)
            candidates.append(w); ways += c; r += 1
        candidates = list(dict.fromkeys(candidates))
        value, c = tried([Mind(tongue, w) for w in candidates], [world[i] for i in rng.permutation(len(world))[:s.follow[1]]], s, 1_000_000 * seed + 999_500)
        way, ways = candidates[int(np.argmax(value))], ways + c
        out.append({"day": days, "mind": Mind(tongue, way), "laws": laws, "ways": ways, "found": len(found), "known": len(found)})
        say(f"  once seed {seed}: found {len(found)}/{len(world)}, way {way}, spent {laws:.2e} + {ways:.2e}")
        return out
    for day in range(1, days + 1):
        found, laws = explore(mind, world, s.units * len(world), 1_000_000 * seed + 1000 * day)
        kept.update(found)
        new, ways = Mind(mind.tongue, mind.way, mind.notes), 0
        if arm in ("self", "tongue"):
            new.tongue = T.learn([p for v in kept.values() for p in v])
        if arm in ("self", "way"):
            new.way, new.notes, ways = better_way(new, kept, set(world) - set(found), world, s, rng, 1_000_000 * seed + 1000 * day + 500)
        mind = new
        out.append({"day": day, "mind": mind, "laws": laws, "ways": ways, "found": len(found), "known": len(kept)})
        say(f"  {arm} seed {seed} day {day}: found {len(found)}/{len(world)}, knows {len(kept)}, concepts {len(mind.tongue.bodies)}, way {mind.way}, spent {laws:.2e} + {ways:.2e}")
    return out


def tried(minds: list, keys: list, s: Setting, seed: int):
    """What each mind finds is worth, on the same laws with the same chances, and the units it took."""
    for m in minds:
        serial(m.tongue)
    R = _many([(k, m.tongue, m.way, s.units, [seed, i]) for m in minds for i, k in enumerate(keys)])
    v = [worth(r[2] if r[1] is not None else float("inf"), s.units) for r in R]
    return [sum(v[i * len(keys):(i + 1) * len(keys)]) for i in range(len(minds))], sum(r[2] for r in R)


def _learnt(sentences: list):
    return T.learn(sentences)


def better_way(mind: Mind, kept: dict, unknown: set, world: list, s: Setting, rng, seed: int):
    """The way after trying steps, the notes, and the units it took. ``kept``: the sentences that it knows, by law; ``unknown``: the laws that it did
    not find when it last tried."""
    order, spent = [world[i] for i in rng.permutation(len(world))], 0
    hard = [k for k in order if k in unknown]
    few = hard[:s.sample[0]]
    more = hard[s.sample[0]:s.sample[0] + s.sample[1] // 2]
    more += [k for k in order if k not in unknown][:s.sample[1] - len(more)]
    rest = [k for k in order if k not in few and k not in more]
    first, last = rest[:s.follow[0]], rest[s.follow[0]:sum(s.follow)]
    serial(mind.tongue)
    def trial(steps: list, keys: list, part: int):
        """For every step and law: the units at which the law was found with this step alone (infinity: not), and those that were spent."""
        nonlocal spent
        R = _many([(k, mind.tongue, mind.way, s.units, [seed, part, i], st) for st in steps for i, k in enumerate(keys)])
        u = np.array([r[2] for r in R], dtype=float).reshape(len(steps), len(keys))
        spent += int(u.sum())
        return np.where(np.array([r[1] is not None for r in R]).reshape(u.shape), u, np.inf), u
    known = list(dict.fromkeys(mind.way + mind.notes))
    steps = list(dict.fromkeys(known + [changed(known[int(rng.integers(len(known)))], rng) for _ in range(s.steps // 2)] + [a_step(rng) for _ in range(s.steps // 2)]))
    f1, _ = trial(steps, few, 0)
    good = [int(i) for i in np.argsort(-np.isfinite(f1).sum(1), kind="stable")[:s.steps // 4] if np.isfinite(f1[i]).any()]
    good = sorted(set(good) | {i for i in range(len(steps)) if steps[i] in known})
    found, used = trial([steps[i] for i in good], more, 1)
    way, left = [], np.ones(found.shape[1], dtype=bool)
    while len(way) < MOST - 1 and left.any():
        new = np.isfinite(found[:, left]).sum(1)
        gain = np.where(new > 0, new / used[:, left].sum(1), 0)
        i = int(np.argmax(gain))
        if new[i] < (1 if way else 0) + 1:                       # one law more can be luck
            break
        way.append(steps[good[i]]); left &= ~np.isfinite(found[i])
    way = tuple(way) + (Q.BIRTH[0],)
    plain = np.isfinite(found[[j for j, i in enumerate(good) if steps[i][0] == 0]]).any(0)
    beyond = (np.isfinite(found) & ~plain).sum(1) + np.isfinite(f1[good]).sum(1)
    notes = tuple(steps[good[j]] for j in np.argsort(-beyond, kind="stable")[:NOTES] if beyond[j] > 0 and steps[good[j]][0])
    quick = () if any(st[0] == 0 for st in mind.way[:-1]) else ((0, Q.HOLD, (), (), 14, 0, 1),)
    ways = list(dict.fromkeys([mind.way, way] + [(*quick, *mind.way[:-1], st, mind.way[-1])[-MOST:] for st in notes[:FUTURES - 2]]))
    # what does each way make of the system?
    def go(minds: list, keys: list, part: int) -> list:
        nonlocal spent
        for m in minds:
            serial(m.tongue)
        R = _many([(k, m.tongue, m.way, s.units, [seed, part, i]) for m in minds for i, k in enumerate(keys)])
        spent += sum(r[2] for r in R)
        return [R[i * len(keys):(i + 1) * len(keys)] for i in range(len(minds))]
    old = [p for v in kept.values() for p in v]
    lived = go([Mind(mind.tongue, w) for w in ways], first, 2)
    futures = pool().map(_learnt, [old + [p for r in R if r[1] is not None for p in r[4]] for R in lived], chunksize=1)
    value = [sum(worth(r[2] if r[1] is not None else float("inf"), s.units) for r in R) for R in go([Mind(t, w) for t, w in zip(futures, ways)], last, 3)]
    best = int(np.argmax(value))
    return ways[best if value[best] > value[0] + 2 else 0], notes, spent


# ---------------------------------------------------------------- the examiner

def right(v: np.ndarray, y: np.ndarray) -> bool:
    """Is what is said the law? On every one of the rows kept back it has to give the value to one part in 100,000 (of the median value, where the
    value is smaller than that)."""
    size = np.abs(y)
    return bool(np.all(np.abs(v - y) <= 1e-5 * np.maximum(size, np.median(size))))


def examine(mind: Mind, keys: list, units: int, seed: int) -> list:
    """For every law: the units it took to find it (infinity if it was not found); an answer is checked on rows kept back."""
    out = []
    for key, tree, spent, asked, _ in inquire(mind, keys, units, seed):
        ok = False
        if tree is not None:
            X, y = L._all()[key].table()
            ok = right(E.value(tree, X[L.OBSERVED:]), y[L.OBSERVED:])
        out.append({"law": key, "units": float(spent) if ok else float("inf"), "asked": asked, "wrong": tree is not None and not ok,
                    "says": E.write(tree) if ok else None})
    return out
