"""Worlds that can be split while they live.

Every engine has a process of its own, its keeper. As long as the copies of a world do the same there is only one of them. Where their moves part its keeper is split, threads and all (`forkall.c`), and from then on every copy
has a keeper of its own; what none of them changes lies in memory once. When all are to go on from where one of them has come to, the others are let go and that one is theirs: no move is made twice, and what an engine
has lost in memory goes with its keeper.

Keepers are children of one process that has loaded the engines and opened none. Moves and sights lie in memory that both sides see; a pipe says whose turn it is. An engine that has started programs of its own cannot be
split. One keeper holds all worlds of its pack then, and to bring them together all moves are made once more.
"""
from __future__ import annotations

import contextlib
import ctypes
import gc
import mmap
import os
import pickle
import platform
import select
import shutil
import signal
import socket
import subprocess
import tempfile
import threading
import time
import traceback

import numpy as np

BESIDE = 2                              # so many futures of one world are lived side by side
PATIENCE = 240.                         # seconds; an engine that says nothing for that long is as good as dead
HANGS = 20                              # seconds; and so is a copy that is to live a future
LAST = 3                                # so many sights are kept of the end of a future: the last, the one before it, and what tells how that one had come about
SMALL = 2 ** 17                         # bytes; of a sight no larger than that every moment of a future is kept


class Broken(Exception):
    """An engine has broken down, and its keeper with it."""


# ------------------------------------------------------------------------------------------------------------------------------------------------------------------- what passes between the two sides
def flat(tree, out: list):
    """All arrays of a sight one after another, and its form without them."""
    if isinstance(tree, dict):
        return {k: flat(v, out) for k, v in tree.items()}
    if isinstance(tree, (tuple, list)):
        return tuple(flat(v, out) for v in tree)
    if tree is None:
        return None
    out.append(np.asarray(tree))
    return len(out) - 1


def full(form, arrays: list):
    """And back."""
    if isinstance(form, dict):
        return {k: full(v, arrays) for k, v in form.items()}
    if isinstance(form, tuple):
        return tuple(full(v, arrays) for v in form)
    return None if form is None else arrays[form]


def places(fd: int, plan: list, many: int) -> list:
    """The memory that both sides see: for everything that passes between them one place for each of the worlds."""
    starts = np.cumsum([0] + [-(-max(many * int(np.prod(shape)) * np.dtype(kind).itemsize, 1) // 64) * 64 for shape, kind in plan])
    if os.fstat(fd).st_size < starts[-1]:
        os.ftruncate(fd, int(starts[-1]))
    memory = mmap.mmap(fd, int(starts[-1]))
    os.close(fd)
    return [np.ndarray((many, *shape), kind, memory, int(start)) for (shape, kind), start in zip(plan, starts)]


def holds(pid) -> float:
    """How many megabytes a process holds. What several of them hold together counts for each as its share; what lies in files costs nothing."""
    try:
        with open(f"/proc/{pid}/smaps_rollup") as f:
            told = {line.split(":")[0]: line.split()[1] for line in f}
        return sum(int(told[k]) for k in (("Pss_Anon", "Pss_Shmem") if "Pss_Anon" in told else ("Private_Dirty", "Private_Clean"))) / 1024
    except (OSError, ValueError, KeyError, IndexError):                                        # it has just ended
        return 0.


def pair() -> tuple:
    mine, theirs = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    mine.settimeout(PATIENCE)
    return mine, theirs


# ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ the side of the keepers
def splitter():
    """forkall.c, made ready for this machine. None where that cannot be done; there no engine is ever split."""
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        return None
    room = tempfile.mkdtemp(prefix="liquid_mind_")
    try:
        subprocess.run([os.environ.get("CC", "cc"), *"-O2 -fno-stack-protector -U_FORTIFY_SOURCE -shared -fPIC -o".split(), f"{room}/forkall.so", os.path.join(os.path.dirname(os.path.abspath(__file__)), "forkall.c")],
                       check=True, capture_output=True, timeout=60)
        return ctypes.PyDLL(f"{room}/forkall.so").forkall
    except (OSError, subprocess.SubprocessError) as e:
        print("  no world can be split here:", repr(e)[:200], flush=True)
        return None
    finally:
        shutil.rmtree(room, ignore_errors=True)


def works(forkall) -> bool:
    """Whether this machine lets it be done: a small process with a second thread tries it."""
    if (child := os.fork()) == 0:
        threading.Thread(target=time.sleep, args=(60,), daemon=True).start()
        os._exit(forkall() < 0)                                                                # its copy ends here as well
    fine = os.waitpid(child, 0)[1] == 0
    try:
        while True:
            fine &= os.waitpid(-1, 0)[1] == 0
    except ChildProcessError:
        pass
    if not fine:
        print("  no world can be split here: the machine does not let it be done", flush=True)
    return fine


def programs(of: int) -> list:
    """The programs that this one has started and that still run, whichever of its threads it was."""
    out = []
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            with open(f"/proc/{pid}/stat") as f:
                if int(f.read().rsplit(")", 1)[1].split()[1]) == of:
                    out.append(int(pid))
        except (OSError, ValueError, IndexError):                                              # it has just ended
            pass
    return out


def keep(pipe: socket.socket, *more):
    """The pipe is closed last, when the engine has given back its memory and the programs it has started have ended."""
    serve(pipe, *more)
    gc.collect()
    os._exit(0)


def serve(pipe: socket.socket, forkall, name: str, seeds: list, state: dict, laws: int, at: int, owner: int):
    """The life of a keeper: it opens an engine, makes the moves it is told, and splits when it is told to. at: its place in the memory; owner: the process whose pack it is."""
    from . import worlds
    pipe.set_inheritable(False)                                                                # no program that the engine starts may hold it open: its end tells that this one has ended
    pipe.send(str(os.getpid()).encode())
    worlds.OWNER = owner
    dice = np.random.default_rng(0)
    dice.bit_generator.state = state
    try:
        engine, first = worlds.Pool(name, seeds, dice, laws), []
        form, b = flat(engine.start(), first), len(seeds) * engine.players
    except Exception as e:                                                                     # noqa: BLE001 - told to the other side, where it is raised again
        pipe.send(pickle.dumps(repr(e)[:2000]))
        return
    alone = forkall is not None and not programs(os.getpid())
    plan = [((b,), "<i8") if engine.buttons else ((b, engine.joints), "<f4")] + [(x.shape, x.dtype.str) for x in first]
    pipe.send(pickle.dumps({"splits": alone, "form": form, "plan": plan, "dice": dice.bit_generator.state, **{k: getattr(engine, k) for k in ("players", "turns", "buttons", "joints", "trash")}}))
    many, fds, *_ = socket.recv_fds(pipe, 16, 1)
    if not fds:                                                                                # it is not wanted after all
        return engine.close()
    moves, *sight = places(fds[0], plan, int(many))
    for place, x in zip(sight, first):
        place[at] = x
    del first, place, x
    pipe.send(b"k")
    while True:
        order, fds, *_ = socket.recv_fds(pipe, 4096, 250)
        if order[:1] == b"s":
            met = []
            if flat(engine.step(moves[at].copy()), met) != form:
                raise ValueError("a sight of another form")
            for place, x in zip(sight, met):
                place[at] = x
        elif order[:1] == b"f":                                                                # as many copies of it as pipes have come, each with a place of its own
            for i, fd in enumerate(fds):
                child = forkall()
                if child < 0:
                    raise OSError(-child, "an engine could not be split")
                if child == 0:
                    for other in fds[:i] + fds[i + 1:]:
                        os.close(other)
                    pipe.close()
                    pipe, at, fds = socket.socket(fileno=fd), order[1 + i], []
                    pipe.set_inheritable(False)
                    break
            for fd in fds:
                os.close(fd)
            pipe.send(str(os.getpid()).encode())
            continue
        elif order[:1] == b"r":                                                                # room for futures that nobody watches
            dream = places(fds[0], pickle.loads(order[1:]), int(many))
        elif order[:1] == b"w":                                                                # so many copies make so many moves each, write down what they bring, and end
            (copies, long), living = np.frombuffer(order[1:9], np.int32).tolist(), []
            hands, ticks, gain, cost, over, done, *shown = (x[at] for x in dream)
            done[:] = False
            for i in range(copies):
                if len(living) == BESIDE and not ends(*living.pop(0)):                         # what they have changed lies in memory once more for each of them
                    break
                here, away = os.pipe()
                if (child := forkall()) == 0:
                    try:
                        pipe.close()
                        for t in range(long):
                            gain[i, t], cost[i, t], over[i, t] = 0, 0, False
                            for _ in range(int(ticks[t])):
                                met = engine.step(hands[i, t].copy())
                                gain[i, t], cost[i, t], over[i, t] = gain[i, t] + met[1], cost[i, t] + met[2], over[i, t] | met[3] | met[4]
                            flat(met, seen := [])
                            for place, x in zip(shown, seen):
                                if t >= long - place.shape[1]:
                                    place[i, t - long + place.shape[1]] = x
                        done[i] = np.isfinite(gain[i, :long]).all() and np.isfinite(cost[i, :long]).all()    # where a simulation breaks apart, nobody knows what the hand was worth
                    finally:
                        os._exit(0)
                os.close(away)
                living.append((here, child))
                if child < 0:
                    break
            for one in living:
                ends(*one)
        elif alone:                                                                            # nobody needs it any more
            os._exit(0)
        else:
            return engine.close()
        pipe.send(b"k")


def ends(here: int, child: int) -> bool:
    """Waits until a copy has ended. One that hangs is ended, and what it was asked stays unanswered."""
    waits = select.poll()
    waits.register(here, select.POLLIN)
    well = bool(waits.poll(1000 * HANGS))
    if not well and child > 0:
        with contextlib.suppress(ProcessLookupError):
            os.kill(child, signal.SIGKILL)
    os.read(here, 1)                                                                           # comes back when nobody holds the other end any more
    os.close(here)
    return well


def brood(pipe: socket.socket):
    """The process all keepers come from."""
    import envpool  # noqa: F401 - loaded once for all of them

    from . import worlds  # noqa: F401
    forkall = splitter()
    if forkall is not None and not works(forkall):
        forkall = None
    signal.signal(signal.SIGCHLD, signal.SIG_IGN)                                              # nobody waits for those that have ended
    gc.collect()
    gc.freeze()
    while True:
        order, fds, *_ = socket.recv_fds(pipe, 1 << 16, 1)
        if not order:
            return
        try:
            child = os.fork()
        except OSError:                                                                        # no room for one more: whoever has asked hears that its pipe has ended
            child = -1
        if child == 0:
            pipe.close()
            signal.signal(signal.SIGCHLD, signal.SIG_DFL)
            return keep(socket.socket(fileno=fds[0]), forkall, *pickle.loads(order))
        os.close(fds[0])


class Brood:
    """The way to it."""
    here = None

    def __init__(self):
        self.of = os.getpid()
        self.pipe, theirs = pair()
        if os.fork() == 0:
            code, fd = 1, theirs.fileno()
            try:
                os.closerange(3, fd)                                                           # what else its parent holds open is none of its business
                os.closerange(fd + 1, 1 << 16)
                brood(theirs)
                code = 0
            except BaseException:                                                              # noqa: BLE001
                traceback.print_exc()
            finally:
                os._exit(code)
        theirs.close()

    @classmethod
    def ask(cls, *order) -> socket.socket:
        """The pipe to another keeper."""
        for _ in range(2):
            if cls.here is None or cls.here.of != os.getpid():
                cls.here = cls()
            mine, theirs = pair()
            try:
                socket.send_fds(cls.here.pipe, [pickle.dumps(order)], [theirs.fileno()])
                return mine
            except OSError:                                                                    # it is gone: another one
                cls.here = None
                mine.close()
            finally:
                theirs.close()
        raise Broken


# ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- the side of the pack
class Split:
    """The worlds of a pack, in everything like the engine it stands for."""
    wholes = set()                      # names of engines that cannot be split

    def __init__(self, name: str, seeds: list, dice: np.random.Generator, laws: int = 0):
        self.name, self.n, self.pipes, self.pids, self.trash, state, first = name, len(seeds), {}, {}, [], dice.bit_generator.state, {}
        self.at = np.array([first.setdefault(int(s), w) for w, s in enumerate(seeds)])         # in whose place every world finds its sight: at the beginning those that are one and the same share a keeper
        try:
            for self.splits in (True, False)[name in self.wholes:]:
                if not self.splits:                                                            # one for all of them
                    self.at = np.zeros(1, int)
                self.pipes = {w: Brood.ask(name, [int(seeds[w])] if self.splits else [int(s) for s in seeds], state, laws, w, os.getpid()) for w in np.unique(self.at).tolist()}
                for w, pipe in self.pipes.items():
                    self.pids[w] = int(self._hear(pipe))
                told = []
                for pipe in self.pipes.values():
                    told.append(pickle.loads(self._hear(pipe, 1 << 20)))
                    if isinstance(told[-1], dict) and told[-1]["trash"]:
                        self.trash.append(told[-1]["trash"])
                if wrong := [x for x in told if isinstance(x, str)]:
                    raise RuntimeError(wrong[0])
                if not self.splits or told[0]["splits"]:
                    break
                self.wholes.add(name)
                self.close()
            told, dice.bit_generator.state = told[0], told[0]["dice"]                          # whoever draws from them next goes on where the engine has stopped
            for k in ("players", "turns", "buttons", "joints", "form"):
                setattr(self, k, told[k])
            fd = os.memfd_create("worlds")
            self.moves, *self.sight = places(os.dup(fd), told["plan"], len(self.at))
            try:
                for pipe in self.pipes.values():
                    self._tell(pipe, str(len(self.at)).encode(), fd)
            finally:
                os.close(fd)
            self._wait()
        except BaseException:
            self.close()
            raise

    @staticmethod
    def _hear(pipe: socket.socket, most: int = 16) -> bytes:
        try:
            got = pipe.recv(most)
        except OSError:
            got = b""
        if not got:
            raise Broken
        return got

    @staticmethod
    def _tell(pipe: socket.socket, what: bytes, *fds):
        try:
            socket.send_fds(pipe, [what], fds) if fds else pipe.send(what)
        except OSError as e:
            raise Broken from e

    def _wait(self):
        for pipe in self.pipes.values():
            self._hear(pipe)

    def _met(self) -> tuple:
        """What every world shows now."""
        return full(self.form, [(x := place[self.at]).reshape(len(x) * x.shape[1], *x.shape[2:]) for place in self.sight])

    def start(self) -> tuple:
        return self._met()

    def step(self, moves: np.ndarray) -> tuple:
        if not self.pipes:                                                                     # its keepers have gone while hands were tried out
            raise Broken
        self.moves[:] = moves.reshape(self.moves.shape)
        if len(self.pipes) < len(self.at):
            self._part()
        for pipe in self.pipes.values():
            self._tell(pipe, b"s")
        self._wait()
        return self._met()

    def _part(self):
        """Copies that are about to do different things get a keeper each. Where that fails, the next pack of this world is kept whole."""
        try:
            self._split()
        except Broken:
            self.wholes.add(self.name)
            raise

    def _split(self):
        for at, pipe in list(self.pipes.items()):
            ways = {}
            for w in np.flatnonzero(self.at == at).tolist():
                ways.setdefault(self.moves[w].tobytes(), []).append(w)
            new = {way[0]: way for way in ways.values() if at not in way}
            if not new:
                continue
            pairs = [pair() for _ in new]
            self._tell(pipe, b"f" + bytes(new), *(theirs.fileno() for _, theirs in pairs))
            for (w, way), (mine, theirs) in zip(new.items(), pairs):
                theirs.close()
                self.pipes[w], self.at[way] = mine, w
            for w in (at, *new):
                self.pids[w] = int(self._hear(self.pipes[w]))

    def gather(self, world: int) -> tuple:
        """All of them go on from where one has come to; what they see there."""
        at = int(self.at[world])
        self._let_go([self.pipes.pop(w) for w in list(self.pipes) if w != at])
        self.at[:], self.pids = at, {at: self.pids[at]}
        return self._met()

    def futures(self, hands: np.ndarray, ticks: np.ndarray) -> tuple:
        """What so many moves (copies, moments, bodies[, joints]) would bring from here: copies of every world live them, and nobody watches. Gives back gain and cost and whether a life ended in every moment, what was
        lived to its end, and the last sights of each, (copies, LAST or all moments, bodies, ..)."""
        copies, long, b = hands.shape[:3]
        if not self.pipes:
            raise Broken
        try:
            if getattr(self, "room", (0, 0))[0] < copies or self.room[1] < long:
                p, kind, fd = b // self.n, self.moves.dtype.str, os.memfd_create("futures")
                plan = [((copies, long, p, *hands.shape[3:]), kind), ((long,), "<i8"), ((copies, long, p), "<f4"), ((copies, long, p), "<f4"), ((copies, long, p), "|b1"), ((copies,), "|b1")]
                plan += [((copies, long if x[0].nbytes <= SMALL else min(LAST, long), *x.shape[1:]), x.dtype.str) for x in self.sight]
                try:
                    dream = places(os.dup(fd), plan, self.n)
                    for pipe in self.pipes.values():
                        self._tell(pipe, b"r" + pickle.dumps(plan), fd)
                finally:
                    os.close(fd)
                self._wait()
                self.dream, self.room = dream, (copies, long)
            mine, tick, gain, cost, over, done, *shown = self.dream
            mine[:, :copies, :long] = np.moveaxis(hands.reshape(copies, long, self.n, -1, *hands.shape[3:]), 2, 0)
            tick[:, :long] = ticks
            for pipe in self.pipes.values():
                self._tell(pipe, b"w" + np.array([copies, long], np.int32).tobytes())
            self._wait()
        except Broken:                                                                         # an answer that comes too late would be taken for the next one
            self.close()
            raise
        out = [np.moveaxis(x[self.at][:, :copies, :long], 0, 2).reshape(copies, long, b) for x in (gain, cost, over)]
        lived = done[self.at][:, :copies] & (mine[:, :copies, :long] == mine[self.at][:, :copies, :long]).reshape(self.n, copies, -1).all(-1)    # a keeper lives the hands of one world, and others may hold other hands
        shown = [np.moveaxis(x[self.at][:, :copies], 0, 2).reshape(copies, x.shape[2], len(self.at) * x.shape[3], *x.shape[4:]) for x in shown]
        self.dream[0].base.madvise(mmap.MADV_REMOVE)                                           # pictures are large, and nobody needs them there any more
        return *out, lived.T.repeat(b // self.n, 1), full(self.form, shown)[0]

    def weighs(self) -> float:
        """Megabytes that its keepers hold, and the programs they have started."""
        return sum(holds(y) for x in self.pids.values() for y in ([x] if self.splits else [x, *programs(x)]))

    @staticmethod
    def _let_go(pipes: list):
        """A keeper that hears nothing more ends."""
        for pipe in pipes:
            pipe.close()

    def close(self):
        """Waits until they have ended, for their memory is needed."""
        for w, pipe in self.pipes.items():
            try:
                pipe.shutdown(socket.SHUT_WR)
                pipe.settimeout(10)
                while pipe.recv(1 << 20):
                    pass
            except TimeoutError:                                                               # it hangs, and would go on for ever
                for pid in [*programs(self.pids[w]), self.pids[w]] if w in self.pids else []:
                    with contextlib.suppress(ProcessLookupError):
                        os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
        self._let_go(list(self.pipes.values()))
        self.pipes, self.pids = {}, {}
        for x in self.trash:
            shutil.rmtree(x, ignore_errors=True)
        self.trash = []
