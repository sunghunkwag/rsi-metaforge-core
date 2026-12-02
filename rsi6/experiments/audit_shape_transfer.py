"""Recheck the archived proof sequences and tabulate paired transfer outcomes."""
import argparse
import json
import math
import sys
from pathlib import Path

from rsi6.experiments.dev_proof_m import World


def compare(solved, before, after):
    gains = sorted(solved[after] - solved[before])
    losses = sorted(solved[before] - solved[after])
    n = len(gains) + len(losses)
    tail = sum(math.comb(n, k) for k in range(min(len(gains), len(losses)) + 1))
    return dict(before=before, after=after, gains=gains, losses=losses,
                net=len(gains) - len(losses), exact_p=min(1.0, 2 * tail / 2**n))


def audit(path):
    world = World()
    with path.open(encoding="utf-8") as source:
        meta = json.loads(next(source))
        rows = [json.loads(line) for line in source]
    expected = world.theorems[1][64:]
    arms = ("parent", "control", "augmented")
    if (meta["corpus"] != world.sha or meta["test_targets"] != len(expected)
            or [r["label"] for r in rows] != expected or meta["budget"] != 3000
            or meta["arms"] != list(arms)):
        raise ValueError("record does not match the planned corpus, panel, arms or budget")
    solved = {key: set() for key in arms}
    units = dict.fromkeys(arms, 0)
    for row in rows:
        label = row["label"]
        if set(row["arms"]) != set(arms):
            raise ValueError(f"incomplete comparison at {label}")
        for proof in row["proofs"]:
            if not world.db.verify(label, proof):
                raise ValueError(f"rejected proof at {label}")
        for key in arms:
            attempt = row["arms"][key]
            index, used = attempt["proof_index"], attempt["units"]
            if index is not None:
                if type(index) is not int or not 0 <= index < len(row["proofs"]):
                    raise ValueError(f"bad proof reference at {label}")
                solved[key].add(label)
            if not 0 <= used <= 3000 + (index is None):
                raise ValueError(f"invalid meter reading at {label}")
            units[key] += used
    return dict(targets=len(rows), solved={k: len(v) for k, v in solved.items()}, units=units,
                paired=[compare(solved, a, b) for a, b in (
                    ("control", "augmented"), ("parent", "control"), ("parent", "augmented"))])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    sys.setrecursionlimit(20000)
    print(json.dumps(audit(parser.parse_args().record), indent=2))
