"""Errands: what is done beside the life, in processes of their own for which nobody waits. Each does one thing and is gone, and with it all the memory that it took.

Two kinds of them there are. One goes to the ground of a body and practises there for a while, going on from what its hand has learned before (practice.py). The other finds out, in copies of a visit that is being lived,
which of the bodies in memory it is, and how it is wired this time (bodies.py). Both happen in the real engines, at their speed, and the mind sees nothing of it but a hand that knows its body."""
import contextlib
import multiprocessing as mp
import os
import shutil
import signal
import tempfile
import time

SLACK = 240.                                                                                       # seconds that an errand may take beyond what it was given: engines have to be opened first, and others want the processors as well


def run(pipe, nice: int, place: str, what: str, args: tuple, most: float):
    os.setsid()                                                                                    # with everything that it starts
    signal.alarm(int(most) + 60)                                                                   # should nobody be left who calls it back
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    os.chdir(place)
    os.nice(nice)
    with contextlib.suppress(OSError), open("/proc/self/oom_score_adj", "w") as f:                 # should memory run out it is not the life that goes
        f.write("600")
    from .bodies import known_again
    from .forks import Brood
    from .practice import practise
    if what == "find":
        Brood.here = Brood()                                                                       # before anything else lies in this memory
    try:
        told = {"practise": practise, "find": known_again}[what](*args)
    except Exception as e:                                                                         # noqa: BLE001 - an engine may refuse this body, or fall apart: then nothing comes of it
        told = e.__class__.__name__
    with contextlib.suppress(OSError):                                                             # the life may be gone
        pipe.send(told)
        pipe.close()
    os.chdir("/")
    shutil.rmtree(place, ignore_errors=True)
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    os.killpg(0, signal.SIGTERM)                                                                   # programs that an engine has started and left behind


class Errands:
    """Those that are under way, by a name each; the name says what it is about."""

    def __init__(self, nice: int = 10):
        self.context, self.nice, self.out = mp.get_context("spawn"), nice, {}

    def send(self, key: tuple, seconds: float, *args):
        """key: what is done ("practise", "find"), and whatever tells this one from others; seconds: how long a processor will have to do with it."""
        mine, theirs = self.context.Pipe()
        place, most = tempfile.mkdtemp(prefix="liquid_mind_"), 20 * seconds + SLACK
        job = self.context.Process(target=run, args=(theirs, self.nice, place, key[0], args, most), daemon=False)
        job.start()
        theirs.close()
        self.out[key] = job, mine, place, time.monotonic() + most

    def about(self, what: str) -> int:
        return sum(key[0] == what for key in self.out)

    def heard(self) -> list:
        """(key, what it has brought) of those that are back; nothing but a word where it went wrong."""
        told = []
        for key, (job, pipe, _, until) in list(self.out.items()):
            try:
                if pipe.poll(0):
                    told.append((key, pipe.recv()))
                elif not job.is_alive() or time.monotonic() > until:
                    told.append((key, "lost"))
                else:
                    continue
            except (EOFError, OSError):
                told.append((key, "lost"))
            self._sweep(key)
        return told

    def _sweep(self, key: tuple):
        job, pipe, place, _ = self.out.pop(key)
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(job.pid, signal.SIGKILL)
        if job.is_alive():
            job.kill()
        job.join(5)
        pipe.close()
        shutil.rmtree(place, ignore_errors=True)

    def drop(self, what: str) -> tuple | None:
        """Calls one of a kind back before its time, and says which."""
        key = next((key for key in self.out if key[0] == what), None)
        if key is not None:
            self._sweep(key)
        return key

    def end(self):
        for key in list(self.out):
            self._sweep(key)
