"""RSI-9, a life: awake (rewrite a copy of yourself for the stream at hand), a record, asleep (rewrite yourself).

1.  The learner learns every stream on line, bit by bit: it predicts.
2.  *Awake*, it rewrites a copy of itself for the stream it is in. It has read its record (the lines that
    helped before) and it reads its own source; it **writes** lines likely to come next and **judges** them (a
    second copy of it has read lines that did not help; a line is preferred when the first copy finds it
    likely and the second does not). The new lines and the learner's own then meet in the **council**
    (``Streams.council``): each holds a vector, its opinion on every bit of the stream; they exchange only
    inner products of these vectors and settle at once who joins and who leaves. The team is tried, and
    taken if it saves more bits than it costs to name the new lines.
3.  What came and stayed goes into the record.
4.  *Asleep*, it rewrites itself in the same way: the lines of the day and newly written ones meet its own in
    a council over fresh streams of all train kinds, and a new team is taken only if it also helps on kinds the
    learner is never awake in.

The learner that writes and judges is the learner that is being rewritten (arm ``self``), so a change that
makes it a better learner changes who proposes the next change.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

import numpy as np

from . import engine as E

WAKE_BYTES = 8192
REMEMBERED = 3000            # so many of the last lines of a record, of each sort, a new author reads


# ------------------------------------------------------------------ the record

@dataclass
class Record:
    """What a life has found out: lines that were kept and, of the many more that did not help, about as
    many, oldest first."""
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
        """Read what is new in the record (of a long record, its last part). An author reads a record once
        and remembers it: every job starts from a copy of that state."""
        if self._read is None:
            self._read = tuple(max(0, len(x) - REMEMBERED) for x in (record.kept, record.dropped))
            self._a, self._b = (E.Learner(self.author, capacity=1 << 20) for _ in range(2))
        k, d = self._read
        assert k <= len(record.kept) and d <= len(record.dropped)
        if len(record.kept) > k:
            self._a.read(text(record.kept[k:]))
        if len(record.dropped) > d:
            self._b.read(text(record.dropped[d:]))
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


def few(lines: list, n: int) -> list:
    """At most ``n`` of the lines, evenly spaced."""
    return lines if len(lines) <= n else [lines[i * len(lines) // n] for i in range(n)]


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
    heard: int = 60          # new slots a round whose opinions are heard
    waiting: int = 60        # slots heard before that are still in the council
    brief: int = 40          # how many newcomers, the most promising, hear each other as well
    moves: int = 6           # of a round, how many may join
    selectors: int = 2       # new selectors a round (they have no opinions to give and are tried one by one)
    told: int = 5            # of a round, how many promising lines the improver is told about
    listen: int = 4096       # bytes of the stream on which opinions are given
    know: int = 1024         # bytes on which a new line is compared in meaning with all before it
    keep: float = 16.0       # bits a new line must save: about what it costs to name one try and its place,
    price: float = 2.0       # and this for every instruction
    council: bool = True     # False, a control: the lines the improver prefers are tried in full, one by one,
    slots: int = 10          # so many slots and so many selectors a round, and the best of them put
    single: int = 4          # in every place in turn
    best: int = 2


class _Waking:
    """A copy that is being rewritten, the stream it is in, and what was found out so far."""

    def __init__(self, improver, learner, stream, rng, cfg, end):
        self.improver, self.learner, self.rng, self.cfg, self.end = improver, tuple(learner), rng, cfg, end
        self.S, self.H = E.Streams([stream]), E.Streams([stream[:cfg.listen]])
        self.base = float(self.S.set(learner)[0])
        self.new = fresh(E.Streams([stream[:cfg.know]]), learner)
        self.share = len(stream) / min(len(stream), cfg.listen)
        self.newcomers: dict = {}                                 # line -> its opinions on what is listened to
        self.tries = 0

    def cost(self, line) -> float:
        return self.cfg.price * len(line)

    def over(self) -> bool:
        return E.METER.ns >= self.end

    def take(self, learner, trial=None) -> None:
        self.learner = learner
        self.S.adopt(trial) if trial else self.S.set(learner)
        self.base = float(self.S.base[0])

    def by_council(self):
        """One round: newly written lines give their opinions; they and the learner's own agree on a team."""
        cfg, S = self.cfg, self.S
        written = []
        for x in self.improver.propose(self.rng, cfg.heard, self.new, selector=False):
            if self.over():
                break
            self.newcomers[x] = self.H.slot(x)
            written.append(x)
        own, names = E.split(self.learner)[0], list(self.newcomers)
        moves, alone = S.council([S.opinions(p, cfg.listen) for p in own] + [self.newcomers[x] for x in names],
                                 [self.cost(p) for p in own] + [cfg.keep + self.cost(x) for x in names],
                                 len(own), cfg.listen, [self.share], cfg.moves, cfg.brief)
        saves = dict(zip(names, alone))
        # the team they agree on, and the one of half the way, are tried
        best = (0.0, None, None)
        for m in sorted({len(moves), (len(moves) + 1) // 2} - {0}, reverse=True):
            team, came, gone = moved(self.learner, names, moves[:m])
            trial = S.trial(team)
            self.tries += 1
            net = self.base - float(trial["base"][0]) + sum(self.cost(x) for x in gone) - sum(cfg.keep + self.cost(x) for x in came)
            if net > best[0]:
                best = (net, team, trial)
        if best[1]:
            self.take(best[1], best[2])
        tried = self._selectors(cfg.selectors, 1)
        S.forget()
        for x in self.learner:
            self.newcomers.pop(x, None)
        order = sorted(self.newcomers, key=lambda x: -saves[x])
        self.newcomers = {x: self.newcomers[x] for x in order[:cfg.waiting]}
        promising = [x for x in order[:cfg.told] if saves[x] > cfg.keep + self.cost(x)][::-1]
        return promising, [x for x in written if saves[x] <= self.cost(x) and x not in self.learner] + tried

    def _selectors(self, n: int, best: int) -> list:
        """New selectors are tried one by one; the best are put in. Returns those that did not help."""
        gain = {}
        for x in self.improver.propose(self.rng, n, self.new, selector=True):
            if self.over():
                break
            gain[x] = self.base - float(self.S.added(x)[0]) - self.cost(x)
            self.tries += 1
        for x in sorted(gain, key=lambda x: -gain[x])[:best]:
            self._place(x, gain[x])
        return [x for x, g in gain.items() if g <= 0 and x not in self.learner]

    def _place(self, line, gain) -> bool:
        """Put a line that helps in, in every place in turn; keep it where it helps most."""
        if gain < -50:
            return False
        own = E.split(self.learner)[line.startswith("!")]
        freed = lambda at: 0.0 if at is None else self.cost(own[at])
        at, b = min(self.S.places(line), key=lambda o: float(o[1][0]) - freed(o[0]))
        if self.base - float(b[0]) + freed(at) - self.cost(line) <= self.cfg.keep:
            return False
        self.take(E.placed(self.learner, line, at))
        self.S.forget()
        return True

    def one_by_one(self):
        """The control's round: no opinions pass; what the improver prefers is tried in full."""
        cfg, gain = self.cfg, {}
        for x in self.improver.propose(self.rng, cfg.slots, self.new, selector=False) + self.improver.propose(self.rng, cfg.single, self.new, selector=True):
            if self.over():
                break
            gain[x] = self.base - float(self.S.added(x)[0]) - self.cost(x)
            self.tries += 1
        order = sorted(gain, key=lambda x: -gain[x])
        for x in order[:cfg.best]:
            self._place(x, gain[x])
        return [x for x in order[:cfg.told] if gain[x] > 0 and x not in self.learner][::-1], [x for x in order if gain[x] <= 0 and x not in self.learner]


def moved(learner, names, moves):
    """The learner after the council's ``moves`` (parts are numbered: its own slots, then ``names``), the
    lines that came and those that went. Who joins takes the place of who leaves."""
    slots, sels = E.split(learner)
    parts, team = slots + names, list(slots)
    for joins, leaves, _ in moves:
        if leaves < 0:
            team.append(parts[joins])
        else:
            team[team.index(parts[leaves])] = parts[joins]
    return tuple(team) + tuple("!" + x for x in sels), [x for x in team if x not in slots], [x for x in slots if x not in team]


def wake(improver: Improver, record: Record, learner, stream, rng, cfg: Wake = Wake()):
    """Rewrite a copy of ``learner`` for ``stream`` (what has been seen of it). Returns the copy, the
    lines that came into it (each in its shortest form), about as many of those that did not help and
    the course: (computing, tries, code length) after every round."""
    start = E.METER.ns
    w = _Waking(improver, learner, stream, rng, cfg, start + cfg.work)
    improver.begin(record, learner)
    dropped_all, course = [], [(0, 0, round(w.base, 2))]
    while not w.over():
        before = set(w.learner)
        promising, dropped = w.by_council() if cfg.council else w.one_by_one()
        improver.note([x for x in w.learner if x not in before], promising, dropped)
        dropped_all += dropped
        course.append((round(E.METER.ns - start), w.tries, round(w.base, 2)))
    kept = [w.H.shorten(x) for x in w.learner if x not in learner]
    return w.learner, kept, few(dropped_all, max(4, len(kept))), course


# ------------------------------------------------------------------ asleep

@dataclass(frozen=True)
class Sleep:
    day: int = 60            # lines of the day that give their opinions
    heard: int = 60          # newly written lines that do
    brief: int = 40          # how many of these, the most promising, hear each other as well
    moves: int = 8           # how many may join
    selectors: int = 6       # selectors tried one by one (half of them of the day)
    listen: int = 4096       # bytes of every stream on which opinions are given
    least: float = 2e-4      # what a newcomer must add to the mean logarithm of the code length
    t: float = 1.0           # the gate's least t over kinds


def score(bits_, lengths, groups) -> np.ndarray:
    """The logarithm of the code length (bits a byte), averaged over a kind's streams: one number a kind."""
    v = np.log(bits_ / lengths + 0.02)
    return np.array([v[groups == g].mean() for g in range(int(groups.max()) + 1)])


def sleep(improver: Improver, record: Record, learner, day, batches, outer, rng, cfg: Sleep = Sleep()):
    """Rewrite ``learner`` itself. ``day``: the lines kept since the last sleep. ``batches(what, rng)``
    gives fresh streams: ``search`` (one of every train kind), ``meaning`` (short ones), ``gate`` (several
    of every train kind and of every gate kind). ``outer`` draws the streams and nothing else, ``rng``
    everything the improver draws, so that improvers that draw differently meet the same streams.
    Returns the learner, the lines taken in, a few of the useless ones and a log of the gate."""
    learner = tuple(learner)
    A, new, V = batches("search", outer), fresh(batches("meaning", outer), learner), batches("gate", outer)
    A.set(learner)
    v0, train, log = score(V.set(learner), V.len, V.groups), V.train_kinds, []
    improver.begin(record, learner)

    def gate(team):
        """Does it help on fresh streams, of the train kinds and of the gate kinds? (gain or None, trial)"""
        trial = V.trial(team)
        d = v0 - score(trial["base"], V.len, V.groups)
        t = d.mean() / (d.std(ddof=1) / np.sqrt(len(d)) + 1e-12)
        ok = bool(d[:train].mean() > 0 and d[train:].mean() > 0 and t > cfg.t)
        log.append(([x for x in team if x not in learner], round(float(d[:train].mean()), 6), round(float(d[train:].mean()), 6), round(float(t), 3), ok))
        return float(d.mean()) if ok else None, trial

    # slots: the lines of the day and newly written ones give their opinions on one stream of every train kind
    today = [x for x in dict.fromkeys(day) if new(x)]
    today = [today[i] for i in rng.permutation(len(today))]
    names = [x for x in today if not x.startswith("!")][:cfg.day] + improver.propose(rng, cfg.heard, new, selector=False)
    part = E.Streams([A.data[a:a + min(n, cfg.listen)] for a, n in zip(np.cumsum(A.len) - A.len, A.len)])
    own = E.split(learner)[0]
    weight = A.len / np.minimum(A.len, cfg.listen) / (A.base + 0.02 * A.len) / A.n
    moves, alone = A.council([A.opinions(p, cfg.listen) for p in own] + [part.slot(x) for x in names], [0.0] * len(own) + [cfg.least] * len(names),
                             len(own), cfg.listen, weight, cfg.moves, cfg.brief)
    best = (0.0, None, None)
    for m in sorted({len(moves), (len(moves) + 1) // 2, (len(moves) + 3) // 4} - {0}, reverse=True):
        team, _, _ = moved(learner, names, moves[:m])
        d, trial = gate(team)
        if d is not None and d > best[0]:
            best = (d, team, trial)
    now = learner
    if best[1]:
        now = best[1]
        V.adopt(best[2])
        v0 = score(V.base, V.len, V.groups)
        A.adopt(A.trial(now))
    # selectors: tried one by one on the same streams, the best put to the gate in every place
    half = cfg.selectors // 2
    sels = [x for x in today if x.startswith("!")][:half]
    sels += improver.propose(rng, cfg.selectors - len(sels), new, selector=True)
    base = score(A.base, A.len, A.groups)
    gain = {x: float((base - score(A.added(x), A.len, A.groups)).mean()) for x in sels}
    x = max(gain, key=gain.get) if gain else None
    if x and gain[x] > 0:
        at, b = max(((p, float((base - score(b, A.len, A.groups)).mean())) for p, b in A.places(x)), key=lambda o: o[1])
        if b > cfg.least:
            team = E.placed(now, x, at)
            if gate(team)[0] is not None:
                now = team
    useless = [x for x, g in zip(names, alone) if g <= 0 and x not in now] + [x for x, g in gain.items() if g <= 0 and x not in now]
    taken = [x for x in now if x not in learner]
    return now, taken, few(useless, max(4, len(taken))), log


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
