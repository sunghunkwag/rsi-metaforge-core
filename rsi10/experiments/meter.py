"""What every operation costs on this machine, beside what ``engine.Meter`` counts for it (nanoseconds a byte).

    python -m rsi10.experiments.meter
"""
from __future__ import annotations

import time

import numpy as np

from rsi10 import engine as E
from rsi10 import world
from rsi10.experiments.exams import BY_HAND
from rsi10.life import Improver, Record, Wake, wake


def cost(f, n: int = 15) -> tuple[float, float]:
    """(median CPU seconds, modelled seconds) of one call."""
    cpu = []
    for _ in range(n):
        c, w = time.process_time(), E.METER.ns
        f()
        cpu.append(time.process_time() - c)
        work = E.METER.ns - w
    return float(np.median(cpu)), work / 1e9


def main() -> None:
    x = world.stream("train/code_c", 3)[:8192]
    size = len(x)
    more = tuple(f"{i}b{j}b" for i in range(4) for j in range(5, 9))
    small, full = E.BLANK, BY_HAND[:-1] + more[:E.MAX_SLOTS - 15] + ("!", "!0b", "!1b", "!l")
    S = E.Streams([x])

    def say(what, f, per=size, n=15):
        cpu, work = cost(f, n)
        print(f"{what:44s} {1e9 * cpu / per:8.0f}   counted {1e9 * work / per:8.0f}", flush=True)
    for p in ("b", "0b1b2b", "l2b2b3bl5bs9b"):
        say(f"a slot's opinions, {len(p)} instructions", lambda: S.slot(p))
        say(f"a line's meaning, {len(p)} instructions", lambda: S.meaning(p))
        say(f"a selector, {len(p)} instructions", lambda: S.selector(p))
    say("the shortest form of 13 instructions", lambda: S.shorten("l2b2b3bl5bs9b"), n=5)
    for name, g in (("1 slot, 1 selector", small), ("15 slots, 1 selector", BY_HAND), (f"{E.MAX_SLOTS} slots, 4 selectors", full)):
        S.set(g)
        extra = S.slot("3b1b2b")
        if len(S.slots) < E.MAX_SLOTS:
            say(f"mixing with one more, {name}", lambda: S._mix(extra))
        say(f"a trial, {name}", lambda: S.trial(g))
        learner = E.Learner(g)
        record = ("\n".join(["0b1b2b", "l3b", "!7b8/", "s2b"] * 100) + "\n").encode()
        say(f"reading, {name}", lambda: learner.read(record), len(record), 7)
        say(f"asking, {name}", lambda: learner.ask(b"0b1b2b\n"), 7, 99)
        lines = learner.write(120, 5)
        say(f"writing 120 lines, {name}", lambda: learner.write(120, 5), sum(len(v) + 1 for v in lines), 7)
        say(f"a copy, {name} (whole)", learner.copy, 1, 7)
    rng = np.random.default_rng(0)
    come = ["".join(E.TOKENS[i] for i in rng.integers(0, len(E.TOKENS), 6)) for _ in range(120)]
    for g in (BY_HAND, full):
        S.set(g)
        parts = [S.opinions(p, 4096) for p in S.slots] + [E.Streams([x[:4096]]).slot(p) for p in come]
        say(f"a council, {len(S.slots)} parts and 120 newcomers (whole)", lambda: S.council(parts, [0.0] * len(parts), len(S.slots), 4096, [2.0], 6), 1)
    for name, g, author in (("blank", small, small), ("written by hand", BY_HAND, BY_HAND), ("full", full, full)):
        imp, cpu, work = Improver("self", author), 0.0, 0.0
        imp.study(Record(["0b1b", "l2b", "s0b+"] * 50, ["99", "p"] * 50))
        for i, k in enumerate(world.kinds("gate")[:6]):
            c, w = time.process_time(), E.METER.ns
            wake(imp, Record(["0b1b", "l2b", "s0b+"] * 50, ["99", "p"] * 50), g, world.stream(k, 3)[:8192], np.random.default_rng(i), Wake())
            cpu, work = cpu + time.process_time() - c, work + (E.METER.ns - w) / 1e9
        print(f"a waking, learner and author {name:16s} CPU seconds {cpu / 6:.3f}   counted {work / 6:.3f}   ratio {cpu / work:.3f}", flush=True)


if __name__ == "__main__":
    main()
