"""Which worlds there are. Opens every world that this mind may live in through the same adapter as life does and writes down its size, what a moment of it costs, how much memory it takes and whether it gives that back, so that a life can
plan ahead without looking at a clock.

    python -m studies.many_worlds.catalogue [part of a name]
    python -m studies.many_worlds.catalogue --memory [family]

A world that crashes takes only its own process with it and is left out. A busy computer makes a world look dearer than it is, never cheaper, so of all times that were ever taken here the shortest is kept.
"""
from __future__ import annotations

import collections
import ctypes
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

from . import streams

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = os.path.join(HERE, "worlds.json")
SKIP = {"toy_text", "classic_control", "gymnax", "minigrid", "xminigrid", "marlgrid", "mpe2", "mo_gymnasium", "jumanji", "box2d"}
NOT = re.compile(r"Cartpole|Pendulum|Acrobot|PointMass|PointMaze|Lqr|SafetyPoint|BallInCup|^mo-|TicTacToe|ConnectFour|Kuhn|Leduc|2048|RPS|AnimalShogi|jaxnav|switch_riddle|coin_game|storm"      # poles, pendulums, point masses, toys, rewards that are vectors
                 r"|Lab2D/pushbox|Lab2D/chase_eat|:debug|VizdoomCustom|Mjlab-Tracking|Vision")                                                                                             # and what needs files of its own or is too slow to live in


def families():
    from envpool.registration import registry
    seen, out = set(), collections.OrderedDict()
    for i, (path, spec, kw) in registry.specs.items():
        part = path.split(".")
        key = (path, spec, json.dumps(kw, sort_keys=True, default=str))
        if set(part) & SKIP or NOT.search(i) or key in seen:
            continue
        seen.add(key)
        out.setdefault(part[-1], []).append(i)
    out["nethack"] = ["NetHack"]
    out.update(streams.names())
    return out


def memory():
    """Megabytes of this process and the ones it started, after what is free has been given back."""
    ctypes.CDLL("libc.so.6").malloc_trim(0)
    mine, total = {os.getpid()}, 0
    for d in sorted((d for d in os.listdir("/proc") if d.isdigit()), key=int):
        try:
            state = open(f"/proc/{d}/stat").read().rsplit(")", 1)[1].split()
            if int(d) in mine or int(state[1]) in mine:
                mine.add(int(d))
                total += int(open(f"/proc/{d}/statm").read().split()[1])
        except (OSError, IndexError):
            pass
    return total * os.sysconf("SC_PAGE_SIZE") / 1e6


def visit(i, cache):
    import numpy as np

    from .worlds import Party
    rng, t = np.random.default_rng(0), time.perf_counter()
    p = Party(i, 1, 2, cache)
    opened, engine, sight, t0, k = time.perf_counter() - t, 0.0, 0.0, time.perf_counter(), 0
    while k < 24 or time.perf_counter() - t0 < 0.3 and k < 100:
        now, k = p.now, k + 1
        can = rng.random((p.rows, p.n)) if now["legal"] is None else rng.random((p.rows, p.n)) * now["legal"]
        p.send(np.where(now["awake"], can.argmax(1), -1) if p.n else np.full(p.rows, -1), rng.integers(0, 7, (p.rows, p.k)))
        a = time.perf_counter()
        x = p.engine.recv()
        b = time.perf_counter()
        p.now = p.show(x)
        engine, sight = engine + b - a, sight + time.perf_counter() - b
        assert np.isfinite(p.now["x"]).all() and np.isfinite(p.now["u"]).all()
    size = dict(players=p.rows // 2, pieces=p.pieces, n=p.n, k=p.k)
    p.close()
    return dict(ms=round(engine / k / 2 * 1e3, 3), look=round(sight / k / (size["players"] * 2) * 1e3, 3), open=round(opened, 2), **size)


def weigh(ids):
    """What a further world of an engine takes, and what it never gives back. Engines keep themselves and many pictures and shapes in memory for the next time, so only what a second round over the same worlds takes is counted, and only what it leaves
    behind is lost."""
    import numpy as np

    from .worlds import Party
    took, after = [], []
    with tempfile.TemporaryDirectory() as room:
        os.chdir(room)
        for i in ids + ids:
            before = memory()
            try:
                p = Party(i, 1, 2, os.path.join(room, "cache"))
                for _ in range(4):
                    p.send(np.zeros(p.rows, int) if p.n else np.full(p.rows, -1), np.full((p.rows, p.k), 3))
                    p.recv()
                took.append(memory() - before)
                p.close()
                del p
            except Exception as e:                                                                   # noqa: BLE001
                print(i, repr(e)[:200], flush=True)
            after.append(memory())
            if len(after) > len(ids):
                print("@" + json.dumps(dict(id=i, mb=round(max(0.0, took[-1]) / 2, 1), all=round(max(0.0, after[-2] + took[-1] - after[len(ids) - 1]) / 2, 1), lost=round((after[-1] - after[len(ids) - 1]) / 2 / len(ids), 1) if len(after) == 2 * len(ids) else 0.0)), flush=True)


def work(fam, ids):
    with tempfile.TemporaryDirectory() as room:
        os.chdir(room)
        for i in ids:
            try:
                d = visit(i, os.path.join(room, "cache"))
            except Exception as e:
                d = dict(error=repr(e)[:200])
            print("@" + json.dumps(dict(id=i, family=fam, **d)), flush=True)


def child(*a, wait):
    try:
        out = subprocess.run([sys.executable, "-m", "studies.many_worlds.catalogue", *a], capture_output=True, text=True, timeout=wait, cwd=os.path.dirname(os.path.dirname(HERE))).stdout
    except subprocess.TimeoutExpired as e:
        out = e.stdout.decode() if isinstance(e.stdout, bytes) else e.stdout or ""
    return [json.loads(x[1:]) for x in out.splitlines() if x.startswith("@{")]


def main():
    part = sys.argv[1] if len(sys.argv) > 1 else ""
    os.environ.setdefault("MANY_WORLDS_STREAMS", os.path.join(HERE, "_build", "streams"))
    if not part or part != "--memory" and "Stream/".startswith(part[:7]):
        subprocess.run([sys.executable, "-m", "studies.many_worlds.streams", os.environ["MANY_WORLDS_STREAMS"]], cwd=os.path.dirname(os.path.dirname(HERE)))
    known = json.load(open(FILE)) if os.path.exists(FILE) else []
    found = known if part == "--memory" else [w for w in known if part and part not in w["id"]]
    old = {w["id"]: w for w in known}
    jobs = [] if part == "--memory" else [(f, v[j:j + 8]) for f, ids in families().items() for v in [[i for i in ids if part in i]] for j in range(0, len(v), 8)]

    def run(job):
        fam, left = job
        while left:
            got = child("--work", fam, *left, wait=60 + 20 * len(left))
            for d in got:
                print(d["id"], d.get("error", "ok"), flush=True)
            found.extend({**d, "ms": min(d["ms"], old.get(d["id"], d)["ms"])} for d in got if "error" not in d)
            if len(got) < len(left):
                print(left[len(got)], "crashed", flush=True)
            left = left[len(got) + 1:]

    def heavy(f):
        """In a small family every world is weighed, in a large one a few speak for all."""
        here = sorted((w for w in found if w["family"] == f), key=lambda w: w["id"])
        some = here if len(here) <= 40 else [here[int(j * len(here) / 12)] for j in range(12)]
        got = [x for k in range(0, len(some), 10) for x in child("--weigh", *[w["id"] for w in some[k:k + 10]], wait=300)]
        lost = max([x["lost"] for x in got], default=0.0)
        each = {x["id"]: x["mb"] if lost > 10 else max(x["mb"], x["all"]) for x in got}
        usual = sum(each.values()) / max(1, len(each))
        for w in here:
            w.pop("lost", None)
            w.update(mb=round(each.get(w["id"], usual), 1), **(dict(lost=lost) if lost > 10 else {}))
        print(f, round(usual, 1), "at most", max(w["mb"] for w in here), "lost", lost, flush=True)
    with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) - 1)) as ex:
        list(ex.map(run, jobs))
        list(ex.map(heavy, sorted({w["family"] for w in found if (sys.argv[2:] in ([], [w["family"]]) if part == "--memory" else w["family"] in {f for f, _ in jobs})})))
    found.sort(key=lambda w: (w["family"], w["id"]))
    with open(FILE, "w") as f:
        f.write("[\n" + ",\n".join(json.dumps(w) for w in found) + "\n]\n")
    print(len(found), "worlds in", len({w["family"] for w in found}), "families")


if __name__ == "__main__":
    work(sys.argv[2], sys.argv[3:]) if sys.argv[1:2] == ["--work"] else weigh(sys.argv[2:]) if sys.argv[1:2] == ["--weigh"] else main()
