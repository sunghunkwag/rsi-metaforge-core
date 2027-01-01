"""A few helpers, each a process of its own, that keep the worlds running. They share the arrays of the present moment with the mind; everything else goes through a pipe.

A helper knows nothing of the mind: it takes the moves, runs its packs, and writes what every body meets. Most engines have a process of their own (forks.py), and one that breaks down there takes nothing with it but its own
pack. Those that live in the helper itself may take the helper with them; then another one takes its place.
"""
from __future__ import annotations

import ctypes
import gc
import multiprocessing as mp
import os
import shutil
import signal
import sys
import tempfile
import time
import traceback
from collections import deque
from multiprocessing import shared_memory
from multiprocessing.connection import wait

import numpy as np

from .bodies import lead
from .forks import Broken, Brood, holds
from .worlds import FINGERS, TURNS, Pack, blank


def share(seats: int, pieces: int, name: str | None = None):
    """The arrays of one moment, in memory that all processes see."""
    plan = {**blank(1, pieces), "finger": np.zeros(1, np.int32), "turn": np.zeros((1, TURNS), np.uint8), "busy": np.full(1, -1)}
    sizes = {k: (seats,) + v.shape[1:] for k, v in plan.items()}
    offsets, total = {}, 0
    for k, v in plan.items():
        offsets[k] = total
        total += -(-int(np.prod(sizes[k])) * v.dtype.itemsize // 64) * 64
    room = shared_memory.SharedMemory(name=name, create=name is None, size=total, **({"track": name is None} if sys.version_info >= (3, 13) else {}))
    now = {k: np.ndarray(sizes[k], v.dtype, room.buf, offsets[k]) for k, v in plan.items()}
    if name is None:
        for k in now:
            now[k][:] = plan[k][0]
    return room, now


def tidy():
    """Gives memory nobody uses back to the machine, and to whoever shares a GPU."""
    ctypes.CDLL("libc.so.6").malloc_trim(0)
    if (torch := sys.modules.get("torch")) is not None and torch.cuda.is_initialized():
        torch.cuda.empty_cache()


def machine() -> tuple:
    """How many megabytes the mind and its worlds may take here, and how many of them are free: what the system says or the fence around this program, whichever is tighter."""
    with open("/proc/meminfo") as f:
        told = {line.split(":")[0]: int(line.split()[1]) / 1024 for line in f}
    total, free = told["MemTotal"], told["MemAvailable"]
    with open("/proc/self/cgroup") as f:
        fences = [line.strip().split(":", 2)[1:] for line in f]
    for kinds, path in fences:
        if kinds and "memory" not in kinds.split(","):
            continue
        root, most, names = ("/sys/fs/cgroup/memory", "memory.limit_in_bytes", ("total_rss", "total_shmem")) if kinds else ("/sys/fs/cgroup", "memory.max", ("anon", "shmem"))
        path = path.strip("/")
        while True:                                                                            # every fence up to the outermost
            try:
                with open(os.path.join(root, path, most)) as f:
                    most_ = float(f.read()) / 2 ** 20                                          # "max", where there is no fence, is no number
                with open(os.path.join(root, path, "memory.stat")) as f:
                    stat = dict(line.split() for line in f)
                if most_ < told["MemTotal"]:
                    total, free = min(total, most_), min(free, most_ - sum(int(stat[k]) for k in names) / 2 ** 20)
            except (OSError, ValueError, KeyError):
                pass
            if not path:
                break
            path = os.path.dirname(path)
    return total, free


def helper(pipe, name: str, seats: int, pieces: int, hand: int):
    os.setsid()                                                                                # a Ctrl-C meant for the mind must not take the worlds away before it has saved
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    place = tempfile.mkdtemp(prefix="liquid_mind_")                                            # some engines drop files where they stand
    os.chdir(place)
    Brood.here = Brood()                                                                       # before anything else lies in this memory
    room, now = share(seats, pieces, name)
    packs, seats_of, flying, lost = {}, {}, {}, set()                                          # flying: packs that still go a long way to where the mind has been before; nobody has a seat in them yet

    def tell(pack: Pack) -> dict:
        e = pack.engine
        return {"n": pack.n, "players": e.players, "worlds": pack.worlds, "litter": pack.litter, "fingers": pack.fingers, "buttons": pack.buttons, "joints": pack.joints, "sights": pack.sights, "where": pack.where, "twin": pack.twin,
                "masked": bool(pack.fingers > FINGERS or e.turns or pack.masks), "led": pack.led, "splits": getattr(e, "splits", False),
                "reads": pack.readings().shape[1] if pack.joints and pack.readings() is not None else 0,
                "looks": getattr(e, "splits", False) and hasattr(e, "futures")}

    def held() -> float:
        """Tidies up, and says how much this process still holds itself."""
        tidy()
        return holds("self")

    def work():
        while flying and not pipe.poll(0):                                                     # nobody waits for this helper: meanwhile the long ways are gone, one of them at a time
            i = next(iter(flying))
            now["busy"][hand] = i
            try:
                if flying[i].fly(.005):
                    flying.pop(i)
            except Exception:                                                                  # noqa: BLE001 - nothing but this pack has gone; the mind hears of it when it asks who has come
                flying.pop(i)
                lost.add(i)
                try:
                    packs.pop(i).close()
                except Exception:                                                              # noqa: BLE001, S110 - what is left of it goes with the helper
                    pass
        order = pipe.recv_bytes()
        if order[:1] == b"s":                                                                  # one moment in the packs that are named
            spent, i = [], -1
            try:
                for i in np.frombuffer(order, np.int32, offset=4).tolist():
                    now["busy"][hand] = i                                                      # should this be the last thing the helper does, the mind knows where not to go
                    began, pack, at = time.perf_counter(), packs.get(i), seats_of[i]
                    if pack is None:                                                           # it broke down on its way back
                        spent.append(None)
                        continue
                    moves = None if pack.age == 0 else (np.maximum(now["finger"][at], 0) if pack.buttons else (now["turn"][at, :pack.joints].astype(np.float32) - 4) / 4)
                    pack.thought = 0.
                    try:
                        pack.step(moves, now, at)
                        if pack.met is not None:                                               # it goes back to where it has been farthest, whenever nobody waits for this helper
                            flying[i] = pack
                        spent.append(time.perf_counter() - began - pack.thought)               # what the world takes; thinking is something else
                    except Broken:                                                             # nothing but its own worlds has gone
                        spent.append(None)
            except Exception:                                                                  # noqa: BLE001 - told to the mind, which stops
                spent = f"{packs[i].name if i in packs else i}: {traceback.format_exc()}"
            pipe.send(spent)
            return True
        what, *rest = pipe.recv()
        answer = None
        try:
            if what == "seat":
                seats_of[rest[0]] = rest[1]
            elif what == "open":
                i, name_, worlds, litter, seed, most, sights, way, quick, usual = rest[:10]
                now["busy"][hand], before, began = i, held(), time.perf_counter()
                pack, took = Pack(name_, worlds, litter, seed, pieces, way, quick, usual), time.perf_counter() - began
                if pack.n > most or pack.sights > sights or pack.joints > TURNS:
                    answer = {"n": 0, "players": pack.engine.players, "sights": pack.sights, "joints": pack.joints}
                    pack.close()
                else:
                    packs[i] = pack
                    if pack.road is not None and pack.look and rest[10:] == [True]:
                        flying[i] = pack
                    answer = {**tell(pack), "ram": max(held() - before + weighs(pack), 1.), "took": took, "flies": i in flying}
            elif what == "came":                                                               # which of these have gone their way; None: it broke down there
                answer = {i: None if i in lost else i not in flying for i in rest[0]}
                lost.difference_update(rest[0])
            elif what == "close":
                flying.pop(rest[0], None)
                packs.pop(rest[0]).close()
                gc.collect()
            elif what == "weigh":                                                              # megabytes of every pack, and of the helper with all of them
                answer = {i: weighs(pack) for i, pack in packs.items()}
                answer = answer, held() + sum(answer.values())
            elif what == "gather":
                swift = getattr(packs[rest[0]].engine, "splits", False)
                before, began, busy = 0. if swift else held(), time.perf_counter(), time.process_time()
                answer = packs[rest[0]].gather(rest[1])
                took, busy = time.perf_counter() - began, time.process_time() - busy
                gc.collect()
                if answer is not None:                                                         # what the engine that was closed has not given back; and how long it took, wherever others learn on the same processors meanwhile
                    answer.update(left=0. if swift else held() - before, spent=min(max(busy, took / 2), took))
            elif what == "futures":                                                            # what these hands would bring from here: nobody sees it, and the worlds stay where they are
                answer = {}
                for i, (hands, *how) in rest[0].items():
                    began, now["busy"][hand] = time.perf_counter(), i
                    try:
                        answer[i] = *packs[i].futures(hands, *how), time.perf_counter() - began
                    except Broken:                                                             # the next moment will tell
                        pass
                    except Exception as e:                                                     # noqa: BLE001 - it is not asked again, and lives on
                        print(f"  no futures in {packs[i].name}: {e!r}"[:300], flush=True)
            elif what == "guide":                                                              # a body is known again; or nobody leads it any more
                if rest[1:]:
                    lead(packs[rest[0]], *rest[1:])
                else:
                    packs[rest[0]].guide = None
            elif what == "way":
                answer = packs[rest[0]].way(rest[1])
            elif what == "keep":
                answer = packs[rest[0]].keep()
            elif what == "take":
                packs[rest[0]] = Pack.take_up(rest[1])
                answer = tell(packs[rest[0]])
            elif what == "end":
                return False
        except Broken:
            answer = {"n": 0, "broken": True}
        except Exception as e:                                                                 # noqa: BLE001 - a world that cannot be opened is passed over
            answer = {"n": 0, "why": repr(e)[:300]}
        pipe.send(answer)
        return True
    try:
        while work():
            pass
    except (EOFError, OSError):                                                                # the mind is gone
        pass
    for pack in packs.values():
        pack.close()
    os.chdir("/")
    shutil.rmtree(place, ignore_errors=True)
    now.clear()
    room.close()
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    os.killpg(0, signal.SIGTERM)                                                               # programs that an engine has started and left behind


def weighs(pack: Pack) -> float:
    """Megabytes of the keepers of its worlds."""
    return pack.engine.weighs() if hasattr(pack.engine, "weighs") else 0.


class Gone(Exception):
    """A helper has died."""


class Crew:
    def __init__(self, hands: int, seats: int, pieces: int):
        self.seats, self.pieces, self.context = seats, pieces, mp.get_context("spawn")
        self.room, self.now = share(seats, pieces)
        self.pipes, self.jobs, self.term = [None] * hands, [None] * hands, [0] * hands         # term: how often a new helper has taken this place; what the last one held is gone with it
        self.order = [deque() for _ in range(hands)]                                           # what still has to be sent to every helper; one thing at a time, or both sides wait for each other
        self.busy, self.answers, self.asked, self.held, self.fatal = [None] * hands, {}, 0, np.zeros(hands), {}       # held: megabytes in the hands of every helper; fatal: what helpers have died over
        for hand in range(hands):
            self._hire(hand)

    def _hire(self, hand: int):
        self.term[hand] += 1
        self.pipes[hand], theirs = self.context.Pipe()
        self.jobs[hand] = self.context.Process(target=helper, args=(theirs, self.room.name, self.seats, self.pieces, hand), daemon=True)
        self.jobs[hand].start()
        theirs.close()

    def _bury(self, hand: int) -> int:
        """Another helper for one that has died or does not answer; the number of the pack it was busy with. What was asked of it stays without an answer."""
        self._sweep(self.jobs[hand])
        self.fatal[self.busy[hand]] = culprit = int(self.now["busy"][hand])
        for number in [self.busy[hand]] + [n for n, _ in self.order[hand]]:
            if number is not None:
                self.answers[number] = Gone
        self.busy[hand] = None
        self.order[hand].clear()
        self.now["busy"][hand] = -1
        self.pipes[hand].close()
        self._hire(hand)
        self.held[hand] = 0
        return culprit

    def renew(self, hand: int, patience: float = 10.):
        """A helper goes, with all that engines have left in its memory, and a new one comes."""
        try:
            self.pipes[hand].send_bytes(b"o")
            self.pipes[hand].send(("end",))
        except OSError:
            pass
        self.jobs[hand].join(patience)
        busy = self.busy[hand]
        self._bury(hand)
        self.fatal.pop(busy, None)                                                              # it had to go, whatever it was busy with

    @staticmethod
    def _sweep(job):
        """The helper and every program its engines have started."""
        try:
            os.killpg(job.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        if job.is_alive():
            job.kill()
        job.join(5)

    def ask(self, hand: int, *what) -> int:
        """Gives a number, under which the answer can be fetched."""
        self.asked += 1
        self.order[hand].append((self.asked, what))
        self._send(hand)
        return self.asked

    def _send(self, hand: int):
        if self.busy[hand] is None and self.order[hand]:
            self.busy[hand], what = self.order[hand].popleft()
            try:
                self.pipes[hand].send_bytes(b"o")
                self.pipes[hand].send(what)
            except OSError:
                self._bury(hand)

    def _hear(self, patience: float = 300.):
        """Takes in what has come. A helper that says nothing for minutes is as good as dead."""
        hands, end = [h for h, n in enumerate(self.busy) if n is not None], time.monotonic() + patience
        ready, dead = [], []
        while not ready and not dead:
            ready = wait([self.pipes[h] for h in hands], min(patience, 2.))
            dead = [h for h in hands if not self.jobs[h].is_alive()] if not ready else []      # what an engine has started may hold the pipe open
            if time.monotonic() >= end:
                break
        if patience > 1 and not ready and not dead:
            dead = hands
        for hand in dead or [self.pipes.index(p) for p in ready]:
            try:
                if dead:
                    raise EOFError
                self.answers[self.busy[hand]], self.busy[hand] = self.pipes[hand].recv(), None
                self._send(hand)
            except (EOFError, OSError):
                self._bury(hand)

    def answer(self, number: int):
        """`Gone` if the helper died over it."""
        while number not in self.answers:
            self._hear()
        return self.answers.pop(number)

    def nudge(self):
        """Hands out what is waiting to be sent, without waiting for anybody."""
        if any(n is not None for n in self.busy):
            self._hear(0)

    def step(self, plan: list) -> list:
        """One moment in all packs of the plan (for every helper the numbers of its packs), all helpers at once. How long every pack took; or the number of the pack a helper died over."""
        while any(n is not None for n in self.busy):
            self._hear()
        spent = [None] * len(self.pipes)
        for hand, ids in enumerate(plan):
            try:
                self.pipes[hand].send_bytes(b"s\0\0\0" + np.array(ids, np.int32).tobytes())
            except OSError:
                pass
        for hand, pipe in enumerate(self.pipes):
            try:
                end = time.monotonic() + 120                                                   # one moment in all of its worlds: who is not through by then never will be
                while not pipe.poll(2):
                    if not self.jobs[hand].is_alive() or time.monotonic() > end:
                        raise EOFError
                spent[hand] = pipe.recv()
            except (EOFError, OSError):
                spent[hand] = self._bury(hand)
            if isinstance(spent[hand], str):
                raise RuntimeError(spent[hand])
        self.spent = spent
        return spent

    def end(self):
        for p in self.pipes:
            try:
                p.send_bytes(b"o")
                p.send(("end",))
            except OSError:
                pass
        for j in self.jobs:
            j.join(10)
            self._sweep(j)
        self.now = None
        self.room.close()
        self.room.unlink()
