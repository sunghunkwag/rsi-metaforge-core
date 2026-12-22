"""RSI-9, a life: awake (rewrite a copy of yourself for the stream at hand), a record, asleep (rewrite yourself).

The learner does everything with one mechanism, prediction:

1.  it learns every stream on line, bit by bit;
2.  *awake*, it rewrites a copy of itself for the stream it is in. It has read its record (the lines
    that helped before) and it reads its own source; it **writes** lines likely to come next and
    **judges** them (a second copy of it has read lines that did not help; a line is preferred when
    the first copy finds it likely and the second does not). Its error on every bit is broadcast to
    the lines it prefers; each answers with its own opinions, bit by bit, and the ones that answer
    the error best (``Streams.resonance``) are tried in full. What saves more bits than it costs to
    name is kept;
3.  what it kept goes into the record;
4.  *asleep*, it rewrites itself in the same way: the lines of the day and newly written ones hear
    its error on fresh streams of all train kinds, the best are tried, and one is taken into the
    learner itself only if it also helps on kinds it is never awake in.

The learner that writes and judges is the learner that is being rewritten (arm ``self``), so a change
that makes it a better learner changes who proposes the next change.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

import numpy as np

from . import engine as E

WAKE_BYTES = 8192
DROPPED_SHARE = 5            # of the lines that did not help, one in five is read (they are ten times as many)


# ------------------------------------------------------------------ the record

@dataclass
class Record:
    """What a life has found out: lines that were kept and lines that did not help, oldest first."""
    kept: list = field(default_factory=list)
    dropped: list = field(default_factory=list)


# ------------------------------------------------------------------ who proposes

def random_line(rng, selector: bool) -> str:
    n = min(E.MAX_LINE, int(rng.geometric(0.18)))
    s = "".join(E.TOKENS[i] for i in rng.integers(0, len(E.TOKENS), n))
    return "!" + s if selector else s


class Improver:
    """Proposes lines. The modes differ only in where a proposal that is not random comes from:

    ``self``   the learner given as ``author`` reads the record and writes, and judges what it wrote
    ``hand``   hand-written variation: a line of the record or of the learner, crossed and mutated
    ``soup``   random programs only
    """

    def __init__(self, mode: str, author=None, random: float = 0.1, over: int = 2):
        assert mode in ("self", "hand", "soup") and (author is not None) == (mode == "self")
        self.mode, self.author, self.random, self.over = mode, author, random, over
        self._read = None

    # -- what it knows
    def study(self, record: Record) -> None:
        """Read what is new in the record. An author reads a record once and remembers it: every job
        starts from a copy of that state."""
        if self._read is None:
            self._read = (0, 0)
            self._a, self._b = E.Learner(self.author), E.Learner(self.author)
        k, d = self._read
        assert k <= len(record.kept) and d <= len(record.dropped)
        if len(record.kept) > k:
            self._a.read(text(record.kept[k:]))
        useless = record.dropped[d:][::DROPPED_SHARE]
        if useless:
            self._b.read(text(useless))
        self._read = (len(record.kept), len(record.dropped))

    def begin(self, record: Record, learner) -> None:
        """Before a job: know the record, and read the learner that is to be rewritten."""
        self.kept, self.own = record.kept, list(learner)
        if self.mode == "self":
            self.study(record)
            self.a, self.b = self._a.copy(), self._b.copy()
            self.a.read(text(self.own))

    def note(self, kept, promising, dropped) -> None:
        """During a job: what was just found out. (A line that would have helped but was not the best
        is told as well; it does not go into the record.)"""
        found = list(promising) + list(kept) * 2
        self.kept, self.own = self.kept + list(kept), self.own + found
        if self.mode == "self":
            if found:
                self.a.read(text(found))
            if dropped:
                self.b.read(text(dropped))

    # -- what it proposes
    def judge(self, line: str) -> float:
        """How much more likely the line is after the lines that helped than after those that did not (bits)."""
        t = text([line])
        return self.b.ask(t) - self.a.ask(t)

    def _write(self, rng, selector: bool, n: int) -> list:
        lines = self.a.write(n * self.over, int(rng.integers(1 << 62)), "!" if selector else "")
        lines = list(dict.fromkeys(lines))
        v = np.array([self.judge(x) for x in lines])
        return [lines[i] for i in np.argsort(-v, kind="stable")]

    def _vary(self, rng, selector: bool, n: int) -> list:
        everyone = self.kept[-400:] + self.own * 3
        pool = [x for x in everyone if x.startswith("!") == selector] or ["!" if selector else ""]
        out = []
        for _ in range(3 * n):
            c = pool[rng.integers(len(pool))].lstrip("!")
            if rng.random() < 0.35:
                d = everyone[rng.integers(len(everyone))].lstrip("!")
                c = c[:rng.integers(len(c) + 1)] + d[rng.integers(len(d) + 1):]
            for _ in range(1 + rng.poisson(0.5)):
                i, w, t = int(rng.integers(len(c) + 1)), rng.random(), E.TOKENS[rng.integers(len(E.TOKENS))]
                c = c[:i] + t + c[i:] if w < 0.4 else c[:i] + t + c[i + 1:] if w < 0.7 else c[:i] + c[i + 1:]
            out.append(("!" if selector else "") + c[:E.MAX_LINE])
        return out

    def propose(self, rng, n: int, new, selector: bool) -> list:
        """``n`` slots or selectors for which ``new(line)`` holds (it does not mean the same as a line
        seen before): a share of random programs, the rest by the improver's own way."""
        r = n if self.mode == "soup" else int(round(n * self.random))
        jobs = [(r, lambda: [random_line(rng, selector) for _ in range(2 * r + 2)])]
        if self.mode != "soup":
            source = self._write if self.mode == "self" else self._vary
            jobs.insert(0, (n - r, lambda: source(rng, selector, n)))
        out = []
        for quota, make in jobs:
            got = 0
            for _ in range(8):
                if got >= quota:
                    break
                for x in make():
                    if got >= quota:
                        break
                    if new(x):
                        out.append(x)
                        got += 1
        return out


def text(lines) -> bytes:
    return ("\n".join(lines) + "\n").encode()


def fresh(streams, learner):
    """A test whether a line is new: it does not do the same, on these streams, as a line seen before."""
    seen = {streams.meaning(x) for x in learner}

    def new(line) -> bool:
        m = streams.meaning(line)
        if m in seen:
            return False
        seen.add(m)
        return True
    return new


# ------------------------------------------------------------------ awake

@dataclass(frozen=True)
class Wake:
    work: float = 0.8e9      # computing for one stream (modelled nanoseconds, engine.Meter)
    heard: int = 60          # new slots a round whose answer to the error is heard
    waiting: int = 24        # slots heard and not tried that are heard again in the next round
    slots: int = 10          # of the slots heard, how many are tried in full
    selectors: int = 4       # new selectors a round (they have no opinions to hear and are tried at once)
    best: int = 2            # of a round, how many may be kept
    told: int = 5            # of a round, how many promising lines the improver is told about
    listen: int = 4096       # bytes of the stream on which answers are heard
    keep: float = 16.0       # bits a kept line must save: about what it costs to name one try and its place,
    price: float = 2.0       # and this for every instruction
    deaf: bool = False       # a control: no broadcast; the lines the improver prefers are tried in full at once


def wake(improver: Improver, record: Record, learner, stream, rng, cfg: Wake = Wake()):
    """Rewrite a copy of ``learner`` for ``stream`` (what has been seen of it). Returns the copy, the
    lines kept, the lines that did not help and the course: (computing, tries, code length) after
    every round."""
    start, end = E.METER.ns, E.METER.ns + cfg.work
    S, H = E.Streams([stream]), E.Streams([stream[:cfg.listen]])
    base = float(S.set(learner)[0])
    new = fresh(H, learner)
    improver.begin(record, learner)
    waiting: list = []
    kept_all, dropped_all, tries, course = [], [], 0, [(0, 0, round(base, 2))]
    while E.METER.ns < end:
        # the error is broadcast; the lines answer it
        answer = {}
        for x in waiting + improver.propose(rng, cfg.slots if cfg.deaf else cfg.heard, new, selector=False):
            if E.METER.ns >= end:
                break
            answer[x] = 1.0 if cfg.deaf else float(S.resonance(x, cfg.listen)[0])
        order = sorted(answer, key=lambda x: -answer[x])
        # the strongest are tried in full
        lines, gain = order[:cfg.slots] + improver.propose(rng, cfg.selectors, new, selector=True), []
        for x in lines:
            if E.METER.ns >= end:
                break
            gain.append(base - float(S.added(x)[0]))
        lines = lines[:len(gain)]
        gain = np.array(gain) - np.array([cfg.price * len(x) for x in lines])
        tries += len(lines)
        # the best are kept
        kept = []
        for i in np.argsort(-gain, kind="stable")[:cfg.best]:
            if gain[i] < -50:
                continue
            sort = E.split(learner)[lines[i].startswith("!")]
            freed = lambda at: 0.0 if at is None else cfg.price * len(sort[at])
            at, b = min(S.places(lines[i]), key=lambda o: float(o[1][0]) - freed(o[0]))
            if base - float(b[0]) + freed(at) - cfg.price * len(lines[i]) > cfg.keep:
                line = S.shorten(E.clean(lines[i]))
                learner = E.placed(learner, line, at)
                base = float(S.set(learner)[0])
                S.forget()
                kept.append(line)
        tried = set(lines)
        waiting = [x for x in order if x not in tried][:cfg.waiting]
        dropped = [x for x, g in zip(lines, gain) if g <= 0] + [x for x in order if x not in tried and answer[x] < 1.0]
        promising = [E.clean(lines[i]) for i in np.argsort(-gain, kind="stable")[:cfg.told] if gain[i] > 0][::-1]
        improver.note(kept, promising, dropped)
        kept_all += kept
        dropped_all += dropped
        course.append((round(E.METER.ns - start), tries, round(base, 2)))
    return learner, kept_all, dropped_all, course


# ------------------------------------------------------------------ asleep

@dataclass(frozen=True)
class Sleep:
    day: int = 60            # lines of the day that hear the error
    heard: int = 60          # newly written lines that hear it
    slots: int = 12          # of all these, how many are tried in full
    selectors: int = 6       # selectors tried in full (half of them of the day)
    best: int = 4            # how many of the tried lines are placed and put to the gate
    t: float = 1.0           # the gate's least t over kinds


def score(bits_, lengths, groups) -> np.ndarray:
    """The logarithm of the code length (bits a byte), averaged over a kind's streams: one number a kind."""
    v = np.log(bits_ / lengths + 0.02)
    return np.array([v[groups == g].mean() for g in range(int(groups.max()) + 1)])


def sleep(improver: Improver, record: Record, learner, day, batches, outer, rng, cfg: Sleep = Sleep()):
    """Rewrite ``learner`` itself. ``day``: the lines kept since the last sleep. ``batches(what, rng)``
    gives fresh streams: ``search`` (one of every train kind), ``place`` (shorter ones), ``meaning``
    (short ones), ``gate`` (several of every train kind and of every gate kind). ``outer`` draws the
    streams and nothing else, ``rng`` everything the improver draws, so that improvers that draw
    differently meet the same streams. Returns the learner, the lines taken in, the useless ones and
    a log of the gate."""
    A, new = batches("search", outer), fresh(batches("meaning", outer), learner)
    B, V = batches("place", outer), batches("gate", outer)
    base = score(A.set(learner), A.len, A.groups)
    improver.begin(record, learner)
    today = [x for x in dict.fromkeys(day) if new(x)]
    today = [today[i] for i in rng.permutation(len(today))]
    slots = [x for x in today if not x.startswith("!")][:cfg.day] + improver.propose(rng, cfg.heard, new, selector=False)
    half = cfg.selectors // 2
    sels = [x for x in today if x.startswith("!")][:half]
    sels += improver.propose(rng, cfg.selectors - len(sels), new, selector=True)
    answer = np.array([float((A.resonance(x, 4096) / A.base).mean()) for x in slots])
    lines = [slots[i] for i in np.argsort(-answer, kind="stable")[:cfg.slots]] + sels
    gain = np.array([(base - score(A.added(x), A.len, A.groups)).mean() for x in lines])
    B.set(learner)
    v0 = score(V.set(learner), V.len, V.groups)
    taken, log, train = [], [], V.train_kinds
    for i in np.argsort(-gain, kind="stable")[:cfg.best]:
        line, b0 = E.clean(lines[i]), score(B.base, B.len, B.groups)
        at, b = max(((p, float((b0 - score(x, B.len, B.groups)).mean())) for p, x in B.places(line)), key=lambda o: o[1])
        if b <= 0:
            continue
        trial = E.placed(learner, line, at)
        v1 = score(V.set(trial), V.len, V.groups)
        d = v0 - v1
        t = d.mean() / (d.std(ddof=1) / np.sqrt(len(d)) + 1e-12)
        ok = bool(d[:train].mean() > 0 and d[train:].mean() > 0 and t > cfg.t)
        log.append((line, at, round(float(d[:train].mean()), 6), round(float(d[train:].mean()), 6), round(float(t), 3), ok))
        if ok:
            learner, v0 = trial, v1
            B.set(learner)
            taken.append(line)
    return learner, taken, [x for x, g in zip(lines, gain) if g <= 0], log


# ------------------------------------------------------------------ a life

@dataclass(frozen=True)
class Life:
    days: int = 32
    streams: int = 8         # awake in this many streams a day
    youth: int = 8           # it sleeps after every day of its youth,
    rest: int = 4            # later after every fourth
    wake: Wake = Wake()
    sleep: Sleep = Sleep()


ARMS = ("self", "frozen", "hand", "soup")


def improver_of(arm: str, learner) -> Improver:
    """Who proposes in an arm: the learner of the day; the learner of birth, for ever; hand-written
    variation; random programs."""
    if arm == "self":
        return Improver("self", learner)
    if arm == "frozen":
        return Improver("self", E.BLANK)
    return Improver(arm)


def live(arm: str, seed: int, world, cfg: Life = Life(), log=print, after_day=None) -> dict:
    """One life from birth (``engine.BLANK``, an empty record). The streams and the batches of a day
    depend on the seed and the day only, so all arms of a seed live through the same world."""
    assert arm in ARMS
    learner, rec, author, imp = tuple(E.BLANK), Record(), None, None
    out = {"arm": arm, "seed": seed, "days": [{"day": 0, "learner": list(learner), "kept": 0, "dropped": 0, "work": 0.0, "cpu": 0.0}]}
    kinds, order, today = world.kinds("train"), [], []
    c0, w0 = time.process_time(), E.METER.ns
    for day in range(1, cfg.days + 1):
        outer, inner = np.random.default_rng([20261222, 9, seed, day]), np.random.default_rng([20261222, 10, seed, day])
        while len(order) < cfg.streams:
            order += [int(i) for i in outer.permutation(len(kinds))]
        if imp is None or (arm == "self" and learner != author):          # a new author has to read the record again
            imp, author = improver_of(arm, learner), learner
        wakes, taken, gate = [], [], []
        for _ in range(cfg.streams):
            k = kinds[order.pop(0)]
            x = world.stream(k, int(outer.integers(0, 3)), int(outer.integers(0, 8193)), WAKE_BYTES)
            _, kept, dropped, course = wake(imp, rec, learner, x, inner, cfg.wake)
            rec.kept += kept
            rec.dropped += dropped
            today += kept
            wakes.append((k, course[0][2], course[-1][2], course[-1][1], len(kept)))
        if day <= cfg.youth or day % cfg.rest == 0:
            learner, taken, dropped, gate = sleep(imp, rec, learner, today, world.batches, outer, inner, cfg.sleep)
            rec.kept += taken
            rec.dropped += dropped
            today = []
        out["days"].append({"day": day, "learner": list(learner), "kept": len(rec.kept), "dropped": len(rec.dropped), "wakes": wakes,
                            "taken": taken, "gate": gate, "work": E.METER.ns - w0, "cpu": time.process_time() - c0})
        g = 100 * np.mean([np.log(a / b) for _, a, b, _, _ in wakes])
        log(f"{arm:6s} seed {seed} day {day:02d}  awake {g:5.2f}%  taken {taken}  lines {len(learner)}  record {len(rec.kept)}/{len(rec.dropped)}  "
            f"work {(E.METER.ns - w0) / 1e9:.0f}  cpu {time.process_time() - c0:.0f} s")
        out["kept"], out["dropped"] = rec.kept, rec.dropped
        if after_day:
            after_day(out)
    return out


def state(life: dict, day: int):
    """The learner and the record of a life at the end of a day."""
    d = life["days"][day]
    return tuple(d["learner"]), Record(life["kept"][:d["kept"]], life["dropped"][:d["dropped"]])
