"""What the learner that simulates itself chooses on each category, and why (study of 2026-12-07).

    python -m rsi6.selfsim.show_choice --categories quadratic,projects,clique \
        --learners ss0=rsi6/learner/ideas/ss0.py,ssa=rsi6/learner/ideas/ssa.py --out run_out/choices.json

The choice depends only on the sizes of a category's training problems (the same for every seed:
the split is fixed and a seed only relabels), so it is computed once per category and learner,
without measuring anything: the chosen change, its predicted gain and CPU ratio, the simulated
rounds of ``d1`` and of the chosen version, and the ten best candidates.
"""
from __future__ import annotations

import argparse
import json
import os

from rsi6 import environments
from rsi6.environments import fresh
from rsi6.experiments.dev_llm_eval import check
from rsi6.kernel.environment import split
from rsi6.kernel.problem import Meter
from rsi6.kernel.run import BUDGET
from rsi6.learner import plug
from rsi6.learner import version as versions
from rsi6.selfsim import learner_ss, simulate


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--categories", required=True)
    parser.add_argument("--learners", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    categories = check(args.categories.split(","))
    plug.install()
    fresh.install()
    out = {"categories": categories, "learners": {}}
    for part in args.learners.split(","):
        name, _, path = part.partition("=")
        learner = plug.make(plug.version(name, path))
        rows = {}
        for c in categories:
            env = environments.load(c)
            train_ids, _ = split(env, BUDGET["n_train"], BUDGET["n_fresh"])
            problems = [env.problem(i, Meter(0.0), 0, True)[0] for i in train_ids]
            if problems[0].kind != "assign":
                rows[c] = {"form": "predict"}
                continue
            shapes = [simulate.shape_of(P) for P in problems]
            ranked = learner_ss.ranked(learner.model, learner.v, shapes, {})
            change, gain, cpu, considered = learner.choose(shapes)
            chosen = versions.validate(dict(learner.v, **change))
            rows[c] = {"change": change, "predicted": gain, "predicted_cpu": cpu, "considered": considered,
                       "rounds_d1": simulate.simulate(learner.v, shapes, draws=200, seed=1)["rounds"],
                       "rounds_chosen": simulate.simulate(chosen, shapes, draws=200, seed=1)["rounds"],
                       "top10": [{"change": ch, "gain": g, "cpu": r} for g, r, ch in ranked[:10]],
                       "shapes": sorted({tuple(s) for s in shapes})}
        out["learners"][name] = rows
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w") as handle:
        json.dump(out, handle, indent=1)
    print(json.dumps({n: {c: r.get("change") for c, r in rows.items()} for n, rows in out["learners"].items()}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
