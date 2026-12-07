"""Process L, generation 1: what clause (d) rests on. Computed after the look; no rule of the plan.

    python rsi6/results/process_l_20261201/scripts/beside_d.py > rsi6/results/process_l_20261201/records/null_g1_beside.json

Clause (d) subtracts from the nominee's acquired score the score of its way of answering with
nothing learned (the control). On one gate kind the control answers far worse than the untrained
answer, and the learned part read that way is large for that reason. Here the same arithmetic is
repeated with other things subtracted, on the same runs, so that a reader can see how much the
clause's pass depends on the choice:

* ``as_written``: the control read by the plan (the one with the larger mean on the deciding seeds);
* ``other_control``: the other control;
* ``better_of_control_and_untrained``: per category, whichever of the control and the untrained
  answer has the larger mean (a learner with nothing learned can always give the untrained answer;
  the nominee's own code does exactly that when its search is refused);
* ``untrained``: the untrained answer, which is the gain as the gate reads it.

For each: the mean learned change (nominee's acquired minus what is subtracted, minus the
incumbent's gain), its 10% point by the gate's resampling, and the change per category. Beside
them, the share of the room to the reference that learning closes: learned part divided by
(1 - what is subtracted), per category, for both learners.
"""
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
sys.path.insert(0, ROOT)
from rsi6.experiments.read_llm_gate import GENERATOR_SEED, LEVEL, RESAMPLES, load, runs_of  # noqa: E402

RECORDS = os.path.join(ROOT, "rsi6", "results", "process_l_20261201", "records")
CATEGORIES = ["clique", "partitioning", "projects", "quadratic"]
INCUMBENT, NOMINEE, READ, OTHER = "d1", "g1a_s2", "g1a_s2_n6", "g1a_s2_n0"


def one(path: str) -> dict:
    evals = load([path])
    runs = {name: runs_of(evals, name, CATEGORIES) for name in (INCUMBENT, NOMINEE, READ, OTHER)}
    keys = sorted(set.intersection(*(set(r) for r in runs.values())))
    index = {c: [k for k, key in enumerate(keys) if key[0] == c] for c in CATEGORIES}
    col = lambda name, field: np.array([runs[name][key][field] for key in keys])
    untrained, gain = col(INCUMBENT, "untrained"), col(INCUMBENT, "acquired") - col(INCUMBENT, "untrained")
    acquired = col(NOMINEE, "acquired")
    mean = lambda x: float(np.mean([x[idx].mean() for idx in index.values()]))

    def better(control):
        out = control.copy()
        for idx in index.values():
            if untrained[idx].mean() > control[idx].mean():
                out[idx] = untrained[idx]
        return out

    subtracted = {"as_written": col(READ, "acquired"), "other_control": col(OTHER, "acquired"),
                  "better_of_control_and_untrained": better(col(READ, "acquired")), "untrained": untrained}
    out = {}
    for label, base in subtracted.items():
        learned = acquired - base
        change = learned - gain
        rng = np.random.default_rng(GENERATOR_SEED)
        means = [np.mean([change[rng.choice(idx, size=len(idx))].mean() for idx in index.values()]) for _ in range(RESAMPLES)]
        out[label] = {"mean_learned_change": mean(change), "ten_percent_point": float(np.quantile(means, 1.0 - LEVEL)),
                      "per_category": {c: {"subtracted": float(base[idx].mean()), "learned_nominee": float(learned[idx].mean()),
                                           "learned_incumbent": float(gain[idx].mean()), "learned_change": float(change[idx].mean()),
                                           "room_closed_nominee": float(learned[idx].mean() / max(1.0 - base[idx].mean(), 1e-9)),
                                           "room_closed_incumbent": float(gain[idx].mean() / max(1.0 - untrained[idx].mean(), 1e-9))}
                                       for c, idx in index.items()},
                      "mean_without_partitioning": float(np.mean([change[idx].mean() for c, idx in index.items() if c != "partitioning"]))}
    out["acquired_change_per_category"] = {c: float((acquired - col(INCUMBENT, "acquired"))[idx].mean()) for c, idx in index.items()}
    out["runs"] = len(keys)
    return out


if __name__ == "__main__":
    print(json.dumps({"note": "computed after the look; no rule of the plan",
                      "deciding_seeds": one(os.path.join(RECORDS, "null_g1_decide.json")),
                      "confirmation_seeds": one(os.path.join(RECORDS, "null_g1_confirm.json"))}, indent=1))
