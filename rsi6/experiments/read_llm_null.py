"""Process L: what a nominee learned, apart from the way it answers once it has learned something.

    python -m rsi6.experiments.read_llm_null --eval FILE [--eval FILE ...] --incumbent d1 --nominee X \
        --controls N0,N6 --categories a,b,c [--chosen N0] [--against FILE] [--out FILE]

Nothing is measured here. The files are those ``dev_llm_eval`` wrote.

Why. The gate of the plan reads the gain, the acquired score minus the untrained one. A proposal
may leave the untrained answer to the incumbent's code and answer in another way once it holds
a capability. Its gain then holds two things: what it learned from the training instances, and
a way of answering that is only switched on with a capability. A **control** is the nominee's
class with an ``acquire`` that learns nothing (the starting weights, nothing else) and the
nominee's ``apply`` unchanged; its acquired score is the nominee's way of answering with nothing
learned.

What is computed, on the runs that the incumbent, the nominee and every control share (the same
category and seed):

* the control read is the one with the largest mean acquired score (the first named wins a
  tie), or the one named by ``--chosen`` (the confirmation reads the control chosen on the
  deciding seeds);
* the **learned part** of the nominee is its acquired score minus that control's, run by run;
  the learned part of the incumbent is its gain (the incumbent answers with nothing learned as
  it answers untrained: the same call with the starting weights);
* the **learned change** is the first minus the second; **the way of answering** is the
  control's acquired score minus the nominee's untrained score.

A mean is over the seeds of a category, then over the categories, as in ``read_llm_gate``.
Clause (d) of the plan: the mean learned change is at least 0.005 and its 10 % point, over 2000
resamples of the seeds within each category, is above 0 (the gate's (a) and (b), on the learned
part). ``learned_change_above_zero`` is what the confirmation reads. A run kept as an error
counts with its zeros.

``--against FILE`` compares the incumbent's and the nominee's scores here with their scores in
another file (the gate's own measurement of the same seeds) and counts the runs that differ.
"""
from __future__ import annotations

import argparse
import json
import sys

import numpy as np

from rsi6.experiments.read_llm_gate import GENERATOR_SEED, LEVEL, MARGIN, RESAMPLES, load, runs_of


def reading(evals, nominee: str, incumbent: str, controls, categories, chosen=None, seed: int = GENERATOR_SEED) -> dict:
    evals, categories, controls = [evals] if isinstance(evals, dict) else list(evals), sorted(set(categories)), list(controls)
    if not controls or len(set(controls)) != len(controls) or {nominee, incumbent} & set(controls):
        raise ValueError("name each control once, at least one, and neither the incumbent nor the nominee")
    if chosen is not None and chosen not in controls:
        raise ValueError(f"{chosen!r} is not one of the controls")
    runs = {name: runs_of(evals, name, categories) for name in [incumbent, nominee] + controls}
    keys = sorted(set.intersection(*(set(r) for r in runs.values())))
    index = {c: [k for k, key in enumerate(keys) if key[0] == c] for c in categories}
    for c, idx in index.items():
        if not idx:
            raise ValueError(f"no run of {c} is shared by {incumbent!r}, {nominee!r} and the controls")
    score = {name: {f: np.array([runs[name][key][f] for key in keys]) for f in ("untrained", "acquired")} for name in runs}
    mean = lambda x: float(np.mean([x[idx].mean() for idx in index.values()]))
    control_means = {name: mean(score[name]["acquired"]) for name in controls}
    read = chosen if chosen is not None else max(controls, key=lambda name: control_means[name])
    nothing = score[read]["acquired"]
    learned = {"incumbent": score[incumbent]["acquired"] - score[incumbent]["untrained"], "nominee": score[nominee]["acquired"] - nothing}
    change = learned["nominee"] - learned["incumbent"]
    way = nothing - score[nominee]["untrained"]
    rng = np.random.default_rng(seed)                            # resampled as the gate resamples the gain change
    means = [np.mean([change[rng.choice(idx, size=len(idx))].mean() for idx in index.values()]) for _ in range(RESAMPLES)]
    low = float(np.quantile(means, 1.0 - LEVEL))
    per_category = {}
    for c, idx in index.items():
        row = {"runs": len(idx),
               "incumbent": {f: float(score[incumbent][f][idx].mean()) for f in ("untrained", "acquired")},
               "nominee": {f: float(score[nominee][f][idx].mean()) for f in ("untrained", "acquired")},
               "controls": {name: float(score[name]["acquired"][idx].mean()) for name in controls},
               "way_of_answering": float(way[idx].mean()),
               "learned": {who: float(learned[who][idx].mean()) for who in ("incumbent", "nominee")},
               "learned_change": float(change[idx].mean()),
               "errors": {name: sum(runs[name][keys[k]]["error"] is not None for k in idx) for name in runs}}
        per_category[c] = row
    apart = {name: float(np.max(np.abs(score[name]["untrained"] - score[incumbent]["untrained"]))) for name in [nominee] + controls}
    return {"incumbent": incumbent, "nominee": nominee, "controls": controls, "control_means": control_means, "control_read": read,
            "chosen_beforehand": chosen is not None, "categories": categories, "runs": len(keys),
            "unshared": len(set.union(*(set(r) for r in runs.values()))) - len(keys), "per_category": per_category,
            "mean": {"way_of_answering": mean(way), "learned_incumbent": mean(learned["incumbent"]),
                     "learned_nominee": mean(learned["nominee"]), "learned_change": mean(change),
                     "gain_change": mean(score[nominee]["acquired"] - score[nominee]["untrained"] - learned["incumbent"])},
            "learned_change_lower_bound": low, "learned_change_above_zero": bool(mean(change) > 0.0),
            "untrained_apart_from_the_incumbent": apart,
            "clause_d": bool(mean(change) >= MARGIN and low > 0.0),
            "errors": {name: sum(r["error"] is not None for r in runs[name].values()) for name in runs},
            "rules": {"margin": MARGIN, "resamples": RESAMPLES, "point": round(1.0 - LEVEL, 6), "generator_seed": seed}}


def compare(evals, other, names, categories) -> dict:
    """The scores of ``names`` here and in another measurement of the same categories and seeds."""
    out = {}
    for name in names:
        mine, theirs = runs_of(evals, name, categories), runs_of(other, name, categories)
        keys = sorted(set(mine) & set(theirs))
        gaps = [max(abs(mine[k][f] - theirs[k][f]) for f in ("untrained", "acquired")) for k in keys]
        out[name] = {"shared": len(keys), "differing": int(sum(g > 0.0 for g in gaps)), "largest_difference": float(max(gaps, default=0.0)),
                     "mean_acquired_here": float(np.mean([mine[k]["acquired"] for k in keys])) if keys else None,
                     "mean_acquired_there": float(np.mean([theirs[k]["acquired"] for k in keys])) if keys else None}
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--eval", action="append", required=True, metavar="FILE", help="a file written by dev_llm_eval (repeatable)")
    parser.add_argument("--incumbent", default="d1")
    parser.add_argument("--nominee", required=True)
    parser.add_argument("--controls", required=True, help="separated by commas")
    parser.add_argument("--categories", required=True, help="separated by commas")
    parser.add_argument("--chosen", default=None, help="read this control whatever its mean (the confirmation)")
    parser.add_argument("--against", action="append", default=[], metavar="FILE", help="another measurement of the same runs")
    parser.add_argument("--out", default=None, help="write the JSON here as well")
    args = parser.parse_args(argv)
    evals, categories = load(args.eval), args.categories.split(",")
    try:
        result = reading(evals, args.nominee, args.incumbent, args.controls.split(","), categories, chosen=args.chosen)
        if args.against:
            result["against"] = compare(evals, load(args.against), [args.incumbent, args.nominee], categories)
    except (KeyError, ValueError) as error:
        raise SystemExit(f"read_llm_null: {error}")
    print(json.dumps(result, indent=1))
    if args.out:
        with open(args.out, "w") as handle:
            handle.write(json.dumps(result, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
