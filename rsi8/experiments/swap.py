"""Swap tests: different improvers given the same job and the same budget.

    # level 1: every improver runs the same episodes (same starts, problems and random numbers)
    python -m rsi8.experiments.swap l1 --out FILE --pool sealed --episodes 200 --key 1 \
        --improvers m0=LOOP.json:0 rec1=LOOP.json:6 ... --hand sepcma

    # level 2: every searcher searches from the same improver (the "artifact") with the same budget;
    # what it hands on is scored on the same fresh episodes
    python -m rsi8.experiments.swap l2 --out FILE --pool sealed --episodes 60 --seeds 1 2 \
        --searchers m0=LOOP.json:0 rec1=LOOP.json:6 ... --hand sepcma [--artifact rsi7=RSI7_LOOP.json:8]

An improver is named ``name=path:generation`` (generation 0: the loop's start). ``--pool sealed``
is for registered readings only. The scores of every product on every scoring problem go to
``FILE.npz`` beside ``FILE.json``, so that a reading can pair any two improvers.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from rsi7 import engine as E
from rsi7.loop import stream

from .. import loop2 as L2
from ..episodes import DEV, SEALED, TRAIN, draw_episode, install_sealed_scale, start_scores
from .run_loops import add_size_arguments, config

POOLS = {"train": TRAIN, "dev": DEV, "sealed": SEALED}
HAND = {"sepcma": lambda: E.Rule.hand(E.SEPCMA), "snes": lambda: E.Rule.hand(E.SNES)}


def improver_at(spec: str):
    name, rest = spec.split("=", 1)
    path, gen = rest.rsplit(":", 1)
    rec = json.loads(Path(path).read_text())
    if "frame" in rec:                                   # a record of an RSI-8 loop
        lat = rec["lat0"] if int(gen) == 0 else rec["records"][int(gen) - 1]["lat"]
        return name, L2.as_rule(np.array(lat), rec["frame"])
    theta = rec["theta0"] if int(gen) == 0 else rec["records"][int(gen) - 1]["theta"]     # a record of an RSI-7 loop
    return name, E.Rule.learned(np.array(theta))


def named(specs, hand) -> dict:
    out = dict(improver_at(s) for s in specs)
    for h in hand:
        out["hand:" + h] = HAND[h]()
    return out


def noisy_designed() -> np.ndarray:
    """A degraded copy of the designed rule: the second artifact of the level-2 swap test."""
    return E.theta_init(0) + np.random.default_rng([20261222, 51]).normal(0.0, 0.3, size=E.num_params())


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("level", choices=("l1", "l2"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--pool", choices=tuple(POOLS), required=True)
    ap.add_argument("--episodes", type=int, required=True)
    ap.add_argument("--key", type=int, default=1)
    ap.add_argument("--improvers", nargs="*", default=[])
    ap.add_argument("--searchers", nargs="*", default=[])
    ap.add_argument("--hand", nargs="*", default=[])
    ap.add_argument("--artifact", nargs="*", default=[], help="further level-2 artifacts, name=path:generation")
    ap.add_argument("--seeds", type=int, nargs="+", default=[1])
    add_size_arguments(ap)
    a = ap.parse_args(argv)
    cfg = config(a)
    scale = install_sealed_scale() if a.pool == "sealed" else None
    pool = POOLS[a.pool]
    out = {"level": a.level, "pool": a.pool, "scale": scale, "episodes": a.episodes, "key": a.key,
           "config": json.loads(json.dumps(cfg, default=lambda o: o.__dict__))}
    t0 = time.time()

    arrays = {}
    if a.level == "l1":
        eps = [draw_episode(stream(a.key, 31, i), pool, cfg.size) for i in range(a.episodes)]
        arrays["scale"] = np.array([E.task_scale(ep.val) for ep in eps], dtype=np.float32)
        arrays["start"] = np.array([start_scores(ep) for ep in eps], dtype=np.float32)
        out["cpu"], out["names"] = {}, []
        for name, rule in named(a.improvers, a.hand).items():
            c0 = time.process_time()
            arrays["scores." + name] = np.array(L2.products(rule, eps, cfg.size), dtype=np.float32)
            out["cpu"][name] = time.process_time() - c0
            out["names"].append(name)
            print(f"l1 {a.pool:6s} {name:14s} cpu {out['cpu'][name]:.0f}", flush=True)
    else:
        artifacts = {"designed": E.theta_init(0), "noisy": noisy_designed()}
        for spec in a.artifact:
            name, rule = improver_at(spec)
            artifacts[name] = np.array(rule.params)
        out["rows"] = []
        for ai, (art_name, art) in enumerate(artifacts.items()):
            for seed in a.seeds:
                eps = [draw_episode(stream(a.key, 41, seed, ai, i), pool, cfg.size) for i in range(a.episodes)]
                arrays[f"scale.{art_name}.{seed}"] = np.array([E.task_scale(ep.val) for ep in eps], dtype=np.float32)
                arrays[f"scores.{art_name}.{seed}.artifact"] = np.array(L2.products(E.Rule.learned(art), eps, cfg.size), dtype=np.float32)
                for name, rule in named(a.searchers, a.hand).items():
                    c0 = time.process_time()
                    cand, _, pick = L2.l2_step(rule, art, "real", cfg, seed=stream(a.key, 42, seed, ai))
                    cpu = time.process_time() - c0
                    arrays[f"scores.{art_name}.{seed}.{name}"] = np.array(L2.products(E.Rule.learned(cand), eps, cfg.size), dtype=np.float32)
                    out["rows"].append({"artifact": art_name, "seed": seed, "searcher": name, "pick": pick, "cpu": cpu,
                                        "theta": cand.tolist()})
                    print(f"l2 {art_name:9s} seed {seed} {name:14s} cpu {cpu:.0f}", flush=True)
    out["wall"] = time.time() - t0
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out))
    np.savez_compressed(Path(a.out).with_suffix(".npz"), **arrays)
    print("wrote", a.out, "and its scores (.npz)", flush=True)


if __name__ == "__main__":
    main()
