"""Which worlds there are. Opens every world that this mind may live in through the same adapter as life does and writes down its size and what a moment of it costs, so that a life can plan ahead without looking at a clock.

    python -m studies.many_worlds.catalogue [part of a name]

A world that crashes takes only its own process with it and is left out.
"""
from __future__ import annotations

import collections
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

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
    return out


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
    p.close()
    return dict(ms=round(engine / k / 2 * 1e3, 3), look=round(sight / k / p.rows * 1e3, 3), open=round(opened, 2), players=p.rows // 2, pieces=p.pieces, n=p.n, k=p.k)


def work(fam, ids):
    with tempfile.TemporaryDirectory() as room:
        os.chdir(room)
        for i in ids:
            try:
                d = visit(i, os.path.join(room, "cache"))
            except Exception as e:
                d = dict(error=repr(e)[:200])
            print("@" + json.dumps(dict(id=i, family=fam, **d)), flush=True)


def main():
    part = sys.argv[1] if len(sys.argv) > 1 else ""
    jobs = [(f, v[j:j + 8]) for f, ids in families().items() for v in [[i for i in ids if part in i]] for j in range(0, len(v), 8)]
    found = [] if not os.path.exists(FILE) else [w for w in json.load(open(FILE)) if part and part not in w["id"]]

    def run(job):
        fam, left = job
        while left:
            try:
                p = subprocess.run([sys.executable, "-m", "studies.many_worlds.catalogue", "--work", fam, *left], capture_output=True, text=True, timeout=60 + 20 * len(left), cwd=os.path.dirname(os.path.dirname(HERE)))
                out = p.stdout
            except subprocess.TimeoutExpired as e:
                out = e.stdout.decode() if isinstance(e.stdout, bytes) else e.stdout or ""
            got = [json.loads(x[1:]) for x in out.splitlines() if x.startswith("@{")]
            for d in got:
                print(d["id"], d.get("error", "ok"), flush=True)
            found.extend(d for d in got if "error" not in d)
            if len(got) < len(left):
                print(left[len(got)], "crashed", flush=True)
            left = left[len(got) + 1:]
    with ThreadPoolExecutor(os.cpu_count() or 1) as ex:
        list(ex.map(run, jobs))
    found.sort(key=lambda w: (w["family"], w["id"]))
    with open(FILE, "w") as f:
        f.write("[\n" + ",\n".join(json.dumps(w) for w in found) + "\n]\n")
    print(len(found), "worlds in", len({w["family"] for w in found}), "families")


if __name__ == "__main__":
    work(sys.argv[2], sys.argv[3:]) if sys.argv[1:2] == ["--work"] else main()
