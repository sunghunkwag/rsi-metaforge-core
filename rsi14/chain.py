"""The chain: a mind explores, a mind is made out of what it found, and that mind explores next. The improver is the mind itself.

``explore``    a mind asks about quantities of the world of life for a number of units and leaves an archive
``examine``    units that a mind takes to find out each quantity of a panel (inf: not within the purse, or wrong)
``attempt``    one candidate: from a snapshot (mind, archive), an explorer spends some units, and a mind is made out of the snapshot's archive and what it brought back
"""
from __future__ import annotations

import copy
import gzip
import multiprocessing as mp
import os
import pickle
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from rsi11 import tongue as T
from rsi14 import learn, world
from rsi14.engine import NCLASS, NSTEP, PARTS, Mind, inquire, tree, tree_t
from rsi14.learn import Archive, learned, signature
from rsi14.memory import read

EXPLORE = dict(purse=4e5, noise=1.0, curious=0.2, parts=4, small=0.0, again=0.1, retry=1.0)      # units for one quantity; how much the order of acts is shaken; share of questions that are studied; how
                                                                  # often there is a pause, after which it uses what it found on the way; how much rather it asks about small quantities: a quantity of d
                                                                  # variables is taken with a weight of d ** -small, times ``again`` if it was found out before, times ``retry`` if that was only tried
CHEAP = 0.3                                                       # ``worth``


def widened(mind: Mind, known: dict) -> Mind:
    """The same mind, and the rules that are known but not in its library: they are studied, never used."""
    have = {signature(t) for t in mind.rules}
    new = [t for g, (t, _) in known.items() if g not in have and g not in getattr(mind, "retired", ())]
    if not new:
        return mind
    n, k, m = len(mind.rules), len(new), copy.copy(mind)
    never = lambda *shape: np.full(shape, -1e9)
    kinds = mind.by_kind[1:] if hasattr(mind, "by_kind") else np.stack([mind.rate[0]] * 2)
    m.rules = np.concatenate([mind.rules, np.array(new, tree_t)])
    m.acts = mind.acts + k
    rate = np.concatenate([mind.rate[:, :, :n], never(len(mind.rate), NCLASS, k), mind.rate[:, :, n:]], 2)
    more = np.concatenate([kinds[[0 if p == 0 else 1 for p in range(PARTS)] * k][:, :, :n], never(k * PARTS, NCLASS, k), kinds[[0 if p == 0 else 1 for p in range(PARTS)] * k][:, :, n:]], 2)
    m.rate = np.ascontiguousarray(np.concatenate([rate, more]))
    m.dear = np.ascontiguousarray(np.concatenate([mind.dear[:, :n], np.full((NCLASS, k), 4.0), mind.dear[:, n:]], 1))
    m.doing = np.ascontiguousarray(np.concatenate([mind.doing[:, :, :n], np.zeros((3, NCLASS, k, NSTEP)), mind.doing[:, :, n:]], 2))
    if hasattr(mind, "by_kind"):
        m.by_kind = np.concatenate([mind.by_kind[:, :, :n], never(3, NCLASS, k), mind.by_kind[:, :, n:]], 2)
    return m


def explore(mind: Mind, past: Archive, units: float, seed: int, pool=None, remember: bool = True, **settings) -> Archive:
    """What the mind finds in ``units``. ``past``: the archive so far; its rules are studied next to those that the mind has and those that are found on the way, and it says what was asked about before.
    ``remember``: is what is found out written down as forms, and known after the next pause?"""
    th = {**EXPLORE, **settings}
    pool = world.life() if pool is None else pool
    A, rng = Archive(), np.random.default_rng([77, seed])
    small = np.array([world.rows("curated")[int(k)]["d"] for k in pool], float) ** -th["small"]
    for p in range(int(th["parts"])):
        m = copy.copy(widened(mind, {**past.rules, **A.rules}))
        if remember and p:
            m.wholes = (mind.wholes[0], A.memory.packed())
        tried = [tuple(map(sum, zip(past.asked.get(int(k), (0, 0)), A.asked.get(int(k), (0, 0))))) for k in pool]
        weight = small * np.array([th["again"] if yes else th["retry"] if no else 1.0 for yes, no in tried])
        run = np.cumsum(weight / weight.sum())
        n, sigs, rows = len(m.rules), [signature(t) for t in m.rules], []
        known = [w["order"] if w else [] for w in m.wholes]
        while A.units < units * (p + 1) / th["parts"]:
            k = int(pool[min(len(pool) - 1, np.searchsorted(run, rng.random()))])
            shake = th["noise"] * rng.standard_normal((NCLASS, m.acts))
            m.curious = th["curious"]
            r = inquire(world.law("curated", k), m, min(th["purse"], units - A.units + 2000), int(rng.integers(1 << 40)), shake=shake, record=True, most=None if remember else {"wholes": 0})
            A.units += r["units"]
            A.quantities += 1
            A.found += r["right"] == 1
            had = A.asked.setdefault(k, [0, 0])
            had[r["right"] != 1] += 1
            for a in np.flatnonzero(r["origin"][:, :, :, 0].any((1, 2))):
                A.origin[sigs[a]] = A.origin.get(sigs[a], 0) + r["origin"][a]
            A.searches += r["done"][:, :, n:]
            A.menus += r["menus"]
            A.toll += r["toll"]
            for w in read(r["wholes"]):
                A.memory.add(*w)
            for f in r["recalled"].tolist():
                A.recalled[known[0][f] if f < len(known[0]) else known[1][f - len(known[0])]] += 1
            if n and len(r["study"]):
                rows.append(r["study"])
            if len(r["trial"]):
                A.trial.append(r["trial"])
                A.trial_from.append([(None, 0) if f < 0 else (sigs[int(f) // PARTS], int(f) % PARTS) for f in r["trial"][:, 7]])
            for z in r["items"]:
                A.tried_items += 1
                if z[24] and z[25] > 0:
                    A.relations[tuple(sorted(z[13:13 + int(z[12])].astype(int).tolist()))] += float(z[25])
            for t, d in zip(r["sent"], r["sent_d"]):
                A.forms[(T.habit(tree(t)), int(d))] += 1
            for t, left in zip(r["found"], r["left"]):
                if left <= 0:                                    # it held, and left no more than there was
                    g = signature(t)
                    A.rules[g] = (t.copy(), A.rules[g][1] + 1 if g in A.rules else 1)
        if rows:
            A.study.append((sigs, np.concatenate(rows)))
            A.studied += len(A.study[-1][1])
            A.rows = A.studied
    return A


# ---------------------------------------------------------------- exams

def examine(mind: Mind, pool: str, panel, purse: float, seed: int = 99) -> np.ndarray:
    """Rows: right (1, 0, -1), units, values asked, questions, nanoseconds of the mind, nanoseconds of the world."""
    out = []
    for k in panel:
        r = inquire(world.law(pool, int(k)), mind, purse, seed * 100003 + int(k))
        out.append((r["right"], r["units"], r["asked"], r["questions"], r["cpu"] - r["world"], r["world"]))
    return np.array(out, np.int64).reshape(-1, 6)


def took(exam: np.ndarray) -> np.ndarray:
    return np.where(exam[:, 0] == 1, exam[:, 1], np.inf).astype(float)


def worth(units: np.ndarray, purse: float) -> float:
    """What an improver wants a mind to be: the share of a panel that it finds out with the purse of the exams, and a little more for what took it less, up to ``CHEAP`` at a tenth of the purse."""
    return float(np.mean((units <= purse) + CHEAP * np.clip(np.log10(purse / np.minimum(units, purse)), 0, 1)))


# ---------------------------------------------------------------- many at a time

_G: dict = {}


def cores() -> int:
    return int(os.environ.get("RSI14_CORES", os.cpu_count() or 1))


def pmap(f, jobs: list) -> list:
    """In processes that begin with what this one knows (fork). If one of them dies, so does the run: it does not wait for ever."""
    if cores() == 1 or len(jobs) < 2:
        return [f(j) for j in jobs]
    with ProcessPoolExecutor(min(cores(), len(jobs)), mp_context=mp.get_context("fork")) as p:
        return list(p.map(f, jobs))


def _exam(job):
    return examine(_G["mind"], _G["pool"], job, _G["purse"], _G["seed"])


def exam(mind: Mind, pool: str, panel, purse: float, seed: int = 99) -> np.ndarray:
    _G.update(mind=mind, pool=pool, purse=purse, seed=seed)
    return np.concatenate(pmap(_exam, np.array_split(np.asarray(panel), min(len(panel), 8 * cores()))))


def _attempt(job):
    from rsi14 import improver as I
    who, seed, units, own = job
    me, c0, w0 = _G["improvers"][who], time.process_time(), time.time()
    settings = dict(me.settings) if own else I.draw(me.settings, seed)
    exploring, learning = I.use(settings)
    found = explore(me.mind, _G["archive"], units, seed, _G["life"], _G["remember"], **exploring)
    c1 = time.process_time()
    mind = learned(_G["archive"].plus(found), {learn.signature(t): (t, 1) for t in me.mind.rules}, remember=_G["remember"], **learning)      # a mind can have rules that the archive never saw (run.by_lot)
    c2 = time.process_time()
    e = examine(mind, "curated", _G["screen"], _G["purse"])      # the improver's own look at what it made
    c3 = time.process_time()
    out = dict(who=who, seed=seed, units=units, own=own, settings=settings, found=None, look=e, worth=worth(took(e), _G["purse"]), spent=int(found.units), looked=int(e[:, 1].sum()), quantities=found.quantities,
               answered=found.found, forms=len(found.memory), rules=len(mind.rules), joins=int((mind.rules["own"] == 2).sum()), concepts=len(mind.tongue.bodies))
    if _G["keep"] is not None:
        out["found"] = str(Path(_G["keep"]) / f"{seed}.pkl")
        with gzip.open(out["found"], "wb", compresslevel=1) as f:
            pickle.dump(found, f, protocol=5)
    if _G["judge"] is not None:                                  # the examiner's, which costs the improver nothing and tells it nothing
        out["judged"] = examine(mind, *_G["judge"])
    return {**out, "cpu": [round(c, 2) for c in (c1 - c0, c2 - c1, c3 - c2)], "wall": round(time.time() - w0, 2)}


def attempts(improvers: dict, archive: Archive, jobs: list, screen, purse: float, judge=None, life=None, remember: bool = True, keep=None) -> list:
    """Tries of improvers: ``jobs`` are (which improver, seed, units, with its settings as they are?). Every candidate starts from the same archive and is examined on the same panels.
    ``judge``: pool, panel and purse of the examiner. ``life``: the world that may be asked about. ``keep``: a folder in which what the tries found is put away for ``brought`` (a hundred archives do not fit
    into the memory of a runner); without it, it is lost."""
    _G.update(improvers=improvers, archive=archive, screen=np.asarray(screen), purse=purse, judge=judge, life=life, remember=remember, keep=keep)
    return pmap(_attempt, jobs)


def brought(r: dict) -> Archive:
    """What a try had found."""
    with gzip.open(r["found"], "rb") as f:
        return pickle.load(f)


def _second(job):
    from rsi14 import improver as I
    settings = job["settings"]
    return examine(learned(_G["archive"].plus(brought(job)), remember=_G["remember"], **I.use(settings)[1]), "curated", _G["screen"], _G["purse"])


def second_look(archive: Archive, tries: list, screen, purse: float, remember: bool = True) -> list:
    """The same minds on another panel."""
    _G.update(archive=archive, screen=np.asarray(screen), purse=purse, remember=remember)
    return pmap(_second, [{"settings": r["settings"], "found": r["found"]} for r in tries])
