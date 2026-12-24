"""Carries a life from one machine to another through a branch of git: a checkpoint in parts below 100 MB, and the parts back into a checkpoint.

    python -m studies.liquid_mind.carry apart runs/liquid_mind/mind.pkl some/folder --room 250
    python -m studies.liquid_mind.carry together some/folder runs/liquid_mind/mind.pkl
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import pickle

import numpy as np

PART = 95 * 10 ** 6


def apart(path: str, folder: str, room: float):
    """room: megabytes of lived stretches that go along; those the mind has just lived, and a mixture of older ones. Everything else goes whole."""
    with open(path, "rb") as f:
        kept = pickle.load(f)                                                                  # noqa: S301 - our own checkpoint
    memory, dice = kept["memory"], np.random.default_rng(0)
    memory.room = room * 1e6
    memory.shrink(dice)
    kept["fresh"] = [key for key in kept["fresh"] if key[1] in memory.visits.get(key[0], {})]
    data = pickle.dumps(kept, 5)
    os.makedirs(folder, exist_ok=True)
    for old in glob.glob(os.path.join(folder, "mind.part*")):
        os.remove(old)
    for i in range(0, len(data), PART):
        with open(os.path.join(folder, f"mind.part{i // PART:02d}"), "wb") as f:
            f.write(data[i:i + PART])
    told = {**{k: kept["count"][k] for k in ("chapter", "moments", "visits", "seconds")}, "updates": kept["slow"]["steps"], "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    with open(os.path.join(folder, "mind.json"), "w") as f:
        json.dump(told, f)
    print(told)


def together(folder: str, path: str):
    with open(os.path.join(folder, "mind.json")) as f:
        told = json.load(f)
    data = b"".join(open(part, "rb").read() for part in sorted(glob.glob(os.path.join(folder, "mind.part*"))))
    if hashlib.sha256(data).hexdigest() != told["sha256"]:
        raise SystemExit("the parts do not fit together")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    with open(path + ".json", "w") as f:
        json.dump(told, f)
    print("together again:", told)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("what", choices=("apart", "together"))
    a.add_argument("source")
    a.add_argument("goal")
    a.add_argument("--room", type=float, default=250)
    a = a.parse_args()
    apart(a.source, a.goal, a.room) if a.what == "apart" else together(a.source, a.goal)
