"""Verify the G16 to G24 continuation across JSON-only restarts."""
import argparse
import json
from pathlib import Path

import numpy as np

from rsi6.experiments import momentum_transfer as study, optimizer_stream as source
from rsi6.experiments.resume_latent_stream import save_new
from rsi6.learner import momentum_session as session


def _check_state(actual, expected):
    if actual["mode"] != expected["mode"]:
        raise ValueError("momentum mode changed on replay")
    for k in ("theta", "velocity"):
        np.testing.assert_allclose(actual[k], expected[k], atol=1e-8, rtol=0)


def restore(panel):
    fit = study.continue_optimizer.read_record(study.FOLDER / "rules.json")
    history, info = source.load(study.stats.END)
    if info["ids_sha256"] != study.TRAIN or info != fit["source"] or fit["code"] != study.files():
        raise ValueError("changed source stream or learning code")
    blocks = info["ids"][panel]
    fitted = fit["panels"][panel]
    legacy = json.loads((study.base.FOLDER / f"session_{panel}.json").read_bytes())
    current = session.upgrade(legacy)
    start = study.stats.START
    previous = sorted(k for block in blocks[:2*start+1] for k in block)
    if (current["consumed"] != previous or current["generation"] != start
            or current["scale"] != fitted["scale"]):
        raise ValueError("unexpected G16 session")
    _check_state(current["state"], fitted["states"]["full"][0])

    def data(keys):
        return session.Batch(tuple(keys), study.Curve([history[k][-60:] for k in keys]).loss)

    guard = data(blocks[0])
    for g in range(start+1, study.stats.END+1):
        parent = json.loads(json.dumps(current, allow_nan=False))
        current = session.advance(parent, data(blocks[2*g-1]), data(blocks[2*g]), guard)
        step = current["decision"]
        logged = fitted["logs"]["full"][g-start-1]
        if step["accepted"] != logged["accepted"]:
            raise ValueError(f"admission mismatch at G{g}")
        for k in ("before", "after", "retention_before", "retention_after"):
            np.testing.assert_allclose(step[k], logged[k], atol=1e-8, rtol=0)
        _check_state(step["proposal"], logged["proposal"])
        _check_state(current["state"], fitted["states"]["full"][g-start])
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
    print(json.dumps(dict(generation=record["generation"], mode=record["state"]["mode"],
                          consumed=len(record["consumed"]), digest=record["digest"])))
