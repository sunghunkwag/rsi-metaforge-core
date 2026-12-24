"""The one command that begins the life or goes on with it:

    python -m studies.many_worlds                      until it is stopped (Ctrl-C, or a file called `stop` in the folder of the life)
    python -m studies.many_worlds --minutes 660        for so long
    python -m studies.many_worlds --push               also brings every newest checkpoint to its branch, once an hour

If the folder holds no life, the newest one is fetched from the branch `many-worlds/life`; if there is none either, a mind is born. One worker for each core, up to four; graphics cards are shared out among them. If a world takes a worker down with
it, all are started again from the newest checkpoint, with new visits.
"""
from __future__ import annotations

import argparse
import dataclasses
import os
import signal
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def wishes():
    p = argparse.ArgumentParser(prog="python -m studies.many_worlds", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--life", default=os.path.join(ROOT, "runs", "many_worlds"), help="folder of the life")
    p.add_argument("--minutes", type=float, default=0, help="how long; 0: until it is stopped")
    p.add_argument("--workers", type=int, default=0, help="0: one for each core, up to four")
    p.add_argument("--size", default="", help="cpu, gpu or small; by itself what the machine has")
    p.add_argument("--set", nargs="*", default=[], metavar="NAME=VALUE", help="other numbers of config.py, such as seats=64")
    p.add_argument("--worlds", default="", help="another list of worlds than worlds.json")
    p.add_argument("--keep", type=float, default=15, help="minutes between two checkpoints")
    p.add_argument("--say", type=float, default=60, help="seconds between two lines")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--new-visits", action="store_true", help="the mind goes on, its bodies begin new visits")
    p.add_argument("--newborn", action="store_true", help="do not look for a life elsewhere")
    p.add_argument("--push", action="store_true", help="bring the newest checkpoint to its branch every hour and at the end")
    p.add_argument("--worker", nargs=3, type=int, metavar=("RANK", "RANKS", "MEMORY"), help=argparse.SUPPRESS)
    p.add_argument("--until", type=float, default=0, help=argparse.SUPPRESS)
    return p.parse_args()


def size(a, gpus):
    from .config import PRESETS
    c = PRESETS[a.size or ("gpu" if gpus else "cpu")]
    given = dict(x.split("=", 1) for x in a.set)
    return dataclasses.replace(c, **{k: type(getattr(c, k))(v) for k, v in given.items()})


def live(a):
    """One worker."""
    import faulthandler

    import torch

    from . import keep
    from .life import Life
    from .link import Alone, Link
    from .mind import Mind
    faulthandler.enable()
    rank, ranks, fd = a.worker
    gpus = torch.cuda.device_count()
    c, device = size(a, gpus), f"cuda:{rank % gpus}" if gpus else "cpu"
    torch.set_num_threads(max(1, (os.cpu_count() or 1) // ranks) if not gpus else 1)
    folder = os.path.abspath(a.life)
    room = os.path.join(folder, f"room_{rank}")                  # some engines write into the folder they are started in
    os.makedirs(room, exist_ok=True)
    os.chdir(room)
    say = lambda x: print(x, flush=True)                                                             # noqa: E731
    link = Alone() if ranks == 1 else Link(fd, rank, ranks, c.slots * (c.word + 1), Mind.weight_of(c))
    life = Life(c, device, folder, a.seed, link, say, a.worlds)
    how = keep.take_up(life, folder, not a.new_visits)
    if rank == 0:
        say(f"{how} | {ranks} workers on {device.split(':')[0]}, {c.seats} seats each, {sum(p.numel() for p in life.m.parameters()):,} weights")
    said = kept = time.time()
    stop = os.path.join(folder, "stop")
    while True:
        now = time.time()
        orders = dict(say=now - said > a.say, keep=now - kept > a.keep * 60, stop=(a.until and now > a.until) or os.path.exists(stop)) if rank == 0 else None
        orders = life.window(orders)
        if orders["say"] or orders["stop"]:
            line = life.report(time.time() - said)
            said = time.time()
            if rank == 0:
                say(time.strftime("%H:%M ", time.gmtime()) + line)
        if orders["keep"] or orders["stop"]:
            keep.keep(life)
            kept = time.time()
        if orders["stop"]:
            break
    life.close()


def sweep(folder):
    """When a worker falls, the processes of the Doom engine that it had started live on, and their common memory stays. Ends the ones without a parent that ran in the folder of this life, and removes what belongs to nobody alive."""
    alive = set()
    for d in filter(str.isdigit, os.listdir("/proc")):
        try:
            c = open(f"/proc/{d}/cmdline").read().split("\0")
            if not c[0].endswith("/vizdoom/bin/vizdoom"):
                continue
            if open(f"/proc/{d}/stat").read().rsplit(") ", 1)[1].split()[1] == "1" and os.readlink(f"/proc/{d}/cwd").startswith(folder):
                os.kill(int(d), signal.SIGKILL)
            else:
                alive.add(c[c.index("+viz_instance_id") + 1])
        except (OSError, ValueError, IndexError):
            pass
    for f in os.listdir("/dev/shm") if os.path.isdir("/dev/shm") else ():
        path = os.path.join("/dev/shm", f)
        try:
            if f.startswith("ViZDoom") and not any(f.endswith(i) for i in alive) and time.time() - os.path.getmtime(path) > 60 and os.stat(path).st_uid == os.getuid():
                os.remove(path)
        except OSError:
            pass


def main():
    a = wishes()
    if a.worker:
        return live(a)
    from . import keep
    from .link import Link
    folder = os.path.abspath(a.life)
    os.makedirs(folder, exist_ok=True)
    url = subprocess.run(["git", "remote", "get-url", "origin"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    if keep.newest(folder) is None and not a.newborn and url:
        print("fetched the newest life" if keep.fetch(folder, url) else "no life was found elsewhere", flush=True)
    if os.path.exists(os.path.join(folder, "stop")):
        os.remove(os.path.join(folder, "stop"))
    ranks = a.workers or min(4, os.cpu_count() or 1)
    until = time.time() + a.minutes * 60 if a.minutes else 0
    signal.signal(signal.SIGTERM, lambda *_: open(os.path.join(folder, "stop"), "w").close())
    signal.signal(signal.SIGINT, lambda *_: open(os.path.join(folder, "stop"), "w").close())
    env = {"MALLOC_ARENA_MAX": "2", "ONEDNN_PRIMITIVE_CACHE_CAPACITY": "8192", "PYTHONUNBUFFERED": "1", **os.environ, "PYTHONPATH": os.pathsep.join(x for x in (ROOT, os.environ.get("PYTHONPATH")) if x)}
    from . import streams
    if len(streams.there(os.path.join(folder, "cache"))) < len(streams.KINDS) and not a.worlds:
        print("fetches the recordings of weather, speech and a robot arm", flush=True)
        try:
            subprocess.run([sys.executable, "-m", "studies.many_worlds.streams", streams.home(os.path.join(folder, "cache"))], cwd=ROOT, env=env, timeout=600)
        except subprocess.TimeoutExpired:
            print("that took too long; the mind lives in the other worlds", flush=True)
    fresh, falls, pushed = a.new_visits, 0, time.time()
    while True:
        sweep(folder)
        fd = 0
        if ranks > 1:
            import torch
            from .mind import Mind
            c = size(a, torch.cuda.device_count())
            fd = Link.open(ranks, c.slots * (c.word + 1), Mind.weight_of(c))
        given = [x for x in sys.argv[1:] if x != "--new-visits"] + ["--until", str(until)] + (["--new-visits"] if fresh else [])
        crew = [subprocess.Popen([sys.executable, "-m", "studies.many_worlds", *given, "--worker", str(k), str(ranks), str(fd)], cwd=ROOT, env=env, pass_fds=(fd,) if fd else (), start_new_session=True) for k in range(ranks)]
        if fd:
            os.close(fd)
        begun, before = time.time(), keep.newest(folder) and os.path.getmtime(os.path.join(keep.newest(folder), "now.json"))
        while all(p.poll() is None for p in crew):
            time.sleep(1)
            if a.push and url and time.time() - pushed > 3600 and keep.newest(folder):
                pushed = time.time()
                try:
                    print("brought to its branch:", keep.push(folder, url), flush=True)
                except (subprocess.CalledProcessError, OSError) as e:
                    print("could not be brought to its branch:", (getattr(e, "stderr", "") or repr(e))[-300:], flush=True)
        for _ in range(240):                                     # the others are given the time to end as well
            if all(p.poll() is not None for p in crew) or any(p.poll() for p in crew):
                break
            time.sleep(1)
        codes = [p.poll() for p in crew]
        for p in crew:                                           # and with every worker goes what it had started
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            p.wait()
        if not any(codes):
            break
        after = keep.newest(folder) and os.path.getmtime(os.path.join(keep.newest(folder), "now.json"))
        falls = 1 if after != before else falls + 1
        print(f"a worker fell ({codes}) after {time.time() - begun:.0f} s", flush=True)
        if falls > 5 or os.path.exists(os.path.join(folder, "stop")) or until and time.time() > until - 60:
            break
        fresh = True
    if a.push and url and keep.newest(folder):
        print("brought to its branch:", keep.push(folder, url), flush=True)


if __name__ == "__main__":
    main()
