"""python -m studies.continual_mind --life runs/first --preset cpu --minutes 60

Begins a life, or goes on with it from its checkpoint if there is one. Everything is kept after a sleep, so a run may be cut off at any time.
"""
from __future__ import annotations

import argparse
import os
import time

import numpy as np
import torch

from .config import load
from .fields import FIELDS
from .life import Life, write

ROADS = {"cpu": ("room,pole-shifting,room-shifting,slope-shifting,gap,wheel", "pole,room-shifting,pole-shifting,gap-shifting,slope-shifting,room-shifting"), "tiny": ("room,pole", "pole,room"),
         "kaggle": ("room,pole-shifting,slope-shifting,open,gap-shifting,arms-shifting,door,open", "pole,room-shifting,wheel-shifting,open,slope-shifting,memory,gap-shifting,open")}
STAY = {"cpu": 1536, "tiny": 96, "kaggle": 8192}


def line(out: dict, slept: dict | None) -> str:
    text = []
    for name, x in out.items():
        by_field = {}
        for field, utility, cost in x["finished"]:
            by_field.setdefault(field, []).append((utility, cost))
        what = "; ".join(f"{k} utility {np.mean([u for u, _ in v]):.2f} cost {np.mean([c for _, c in v]):.2f} ({len(v)})" for k, v in by_field.items()) or x["field"]
        log, did = x["log"], x["did"]
        text.append(f"{name}: {what} | ahead {log.get('ahead1', 9):.3f}/{log.get('ahead', 9):.3f} fresh {log.get('blank', 9):.3f}>{log.get('borrowed', 9):.3f} served {log.get('served', 0):.2f}, abroad {log.get('abroad', 0):.2f} when {log.get('when', 9):.2f} thoughts {log.get('effort', 0):.2f} "
                    f"ops {log.get('ops', 0):.1f}/{log.get('at once', 0):.1f} | won own {did.get('own won', 0)} recalled {did.get('recalled won', 0)} heard {did.get('heard won', 0)} | {x['patterns']} patterns, {x['fragments']} fragments")
    if slept:
        text.append(f"slept {slept['seconds']:.0f}s from '{slept['start']}': " + ", ".join(f"{k} {slept['at the start'][k]:.3f}>{slept['after'][k]:.3f}" for k in slept["after"]) + f"; naps went on from {dict(slept['naps'])}")
    return "\n    ".join(text)


def main():
    p = argparse.ArgumentParser(prog="python -m studies.continual_mind", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--life", default="runs/life", help="the folder of this life: checkpoint.pkl and log.jsonl")
    p.add_argument("--preset", default="cpu", help="cpu, kaggle, tiny, or a json file with the numbers of config.py (only when a life begins)")
    p.add_argument("--a", help="the fields the first worker passes through, with commas: " + ", ".join(FIELDS))
    p.add_argument("--b", help="the fields of the second worker")
    p.add_argument("--stay", type=int, help="moments in a field before the stream changes (only when a life begins)")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--moments", type=int, help="stop after so many further moments of each worker")
    p.add_argument("--minutes", type=float, help="stop after so many minutes")
    p.add_argument("--keep-every", type=int, default=1, help="sleeps between two checkpoints")
    p.add_argument("--together", action="store_true", help="both workers in this process (the default on a GPU); otherwise each has its own")
    p.add_argument("--device", help="cpu or cuda; a life can move from one to the other")
    a = p.parse_args()
    torch.set_num_threads(max(1, (os.cpu_count() or 2) // 2))
    path, log = os.path.join(a.life, "checkpoint.pkl"), os.path.join(a.life, "log.jsonl")
    if os.path.exists(path):
        life = Life.take_up(path, not a.together and (a.device or "cpu") == "cpu", a.device)
        for name, road in (("a", a.a), ("b", a.b)):
            if road:
                life.seats[name].ask("turn", road.split(",")).answer()
        print(f"going on after {life.now} moments and {life.sleeps} sleeps", flush=True)
    else:
        cfg = load(a.preset, seed=a.seed, **({"device": a.device} if a.device else {}))
        if cfg.device == "cuda" and not torch.cuda.is_available():
            raise SystemExit("this preset needs a GPU; use --device cpu to run it (slowly) without one")
        road = ROADS.get(a.preset, ROADS["cpu"])
        os.makedirs(a.life, exist_ok=True)
        life = Life(cfg, {"a": (a.a or road[0]).split(","), "b": (a.b or road[1]).split(",")}, a.stay or STAY.get(a.preset, 1536), not a.together and cfg.device == "cpu")
        print(f"a new life; {sum(x.numel() for x in life.mind.parameters())} numbers in the mind before it has a body", flush=True)
    began, first, stop = time.time(), life.now, False
    try:
        while not stop:
            out = life.live(life.cfg.sleep_every)
            slept = life.sleep()
            slept["naps"], life.naps = dict(life.naps), type(life.naps)()
            stop = (a.moments is not None and life.now - first >= a.moments) or (a.minutes is not None and time.time() - began >= 60 * a.minutes)
            print(f"{life.now} moments, {time.time() - began:.0f}s\n    {line(out, slept)}", flush=True)
            write(log, {"now": life.now, "seconds": round(time.time() - began, 1), "workers": out, "sleep": slept})
            if stop or life.sleeps % a.keep_every == 0:
                life.keep(path)
    finally:
        life.leave()
    print(f"kept in {path}; the same command goes on from there", flush=True)


if __name__ == "__main__":
    main()
