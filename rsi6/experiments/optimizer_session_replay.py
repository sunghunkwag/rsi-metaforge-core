"""Rebuild a portable optimizer session and verify every source decision."""
import argparse
import json
from pathlib import Path

import numpy as np

from rsi6.experiments import continue_optimizer as study, optimizer_stream as source
from rsi6.experiments.resume_latent_stream import save_new
from rsi6.learner import optimizer_session as session


def restore(panel, path=study.FOLDER / "continuation.json"):
    archive = study.read_record(path)
    history, info = source.load(study.END)
    if archive["source"] != info or info["ids_sha256"] != study.IDS:
        raise ValueError("checkpoint no longer matches source data")
    fitted = archive["panels"][panel]
    blocks = info["ids"][panel]

    def data(keys):
        return session.Batch(tuple(keys), source.Curve([history[k][-60:] for k in keys]))

    guard = data(blocks[0])
    current = session.start(guard, fitted["scale"])
    for g in range(1, study.END + 1):
        # Restore from plain JSON at each boundary, with no hidden optimizer state.
        parent = json.loads(json.dumps(current, allow_nan=False))
        current = session.advance(parent, data(blocks[2*g-1]), data(blocks[2*g]), guard)
        record = fitted["logs"]["recursive"][g-1]
        if current["decision"]["accepted"] != record["accepted"]:
            raise ValueError(f"admission mismatch at G{g}")
        for key in ("before", "after", "retention_before", "retention_after", "proposed"):
            np.testing.assert_allclose(current["decision"][key], record[key], rtol=0, atol=1e-8)
        for key in ("theta", "velocity"):
            np.testing.assert_allclose(current["state"][key], fitted["states"]["recursive"][g][key],
                                       rtol=0, atol=1e-8)
    return current, guard


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel", required=True, choices=("A", "B"))
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("choose an unused output file")
    record, _ = restore(args.panel)
    save_new(args.out, record)
    print(json.dumps(dict(generation=record["generation"], consumed=len(record["consumed"]),
                          digest=record["digest"])))
