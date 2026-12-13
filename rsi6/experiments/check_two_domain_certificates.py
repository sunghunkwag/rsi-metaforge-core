"""Recheck archived two-domain witnesses with two independent Metamath implementations."""
import json
import sys
from pathlib import Path

from rsi6.experiments import independent_check
from rsi6.experiments.dev_proof_m import World


RESULTS = Path(__file__).resolve().parents[1] / "results"
ARCHIVES = {
    "anchored_generations/shadow.json": ("final",),
    "proof_portfolio/record.json": ("rows",),
    "two_domain/diverse-proofs.json": ("train", "test"),
    "two_domain/lemmas.json": ("train", "rows"),
    "two_domain/skeletons.json": ("train", "rows"),
    "two_domain/relative.json": ("train", "rows"),
    "two_domain/frozen-proof-a.json": ("rows",),
    "two_domain/frozen-proof-b.json": ("rows",),
}


def witnesses(rows):
    """Extract only the proof-bearing actions used by the five studies."""
    for row in rows:
        if isinstance(row, list):
            yield from witnesses(row)
            continue
        if "proof" in row:
            attempts = [row]
        elif "arms" in row:
            arms = row["arms"]
            attempts = list(arms.values()) if isinstance(arms, dict) else list(arms)
            if "masked" in row:
                attempts.append(row["masked"])
        else:
            attempts = [*row["stages"], row["control"]]
        for attempt in attempts:
            if attempt["proof"] is not None:
                yield row["label"], attempt["proof"]


def check():
    world = World()
    second = independent_check.Database()
    seen = set()
    counts = {}
    for file, sections in ARCHIVES.items():
        data = json.loads((RESULTS / file).read_text(encoding="utf-8"))
        if data["corpus"] != world.sha:
            raise ValueError(f"unexpected set.mm digest in {file}")
        counts[file] = 0
        for section in sections:
            for label, proof in witnesses(data[section]):
                if not isinstance(proof, list) or not proof:
                    raise ValueError(f"missing proof at {file}, {label}")
                key = (label, tuple(proof))
                if key not in seen:
                    if not world.db.verify(label, proof) or not second.verify(label, proof):
                        raise ValueError(f"rejected proof at {file}, {label}")
                    seen.add(key)
                counts[file] += 1
        if not counts[file]:
            raise ValueError(f"no certificates in {file}")
    return dict(corpus=world.sha, occurrences=counts, distinct_certificates=len(seen),
                distinct_targets=len({label for label, _ in seen}))


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    print(json.dumps(check(), indent=2))
