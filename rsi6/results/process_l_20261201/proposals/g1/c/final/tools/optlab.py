"""How good are the weights that ``acquire`` returns, as a constructive policy alone?

For each kind and seed: acquire on 16 made-up training instances under the registered budget, then construct once
(no improvement afterwards, unlimited units) on fresh instances with the acquired weights and with the prior, and
print the mean scores. Options of the learner (its ``o`` dictionary) can be set on the command line, so that
variants of the search are compared without the noise of the improvement phase:

    python proposal/tools/optlab.py sigma=0.5 sparse=0.5 --kinds selection,sequencing --seeds 1,2,3,4
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for p in (HERE, ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np

import kinds as K  # noqa: E402
import lab  # noqa: E402
from rsi6.kernel.problem import Meter, view  # noqa: E402
from rsi6.learner import learner as base  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("options", nargs="*")
    parser.add_argument("--file", default=os.path.join(ROOT, "proposal", "learner.py"))
    parser.add_argument("--kinds", default=",".join(K.ASSIGN))
    parser.add_argument("--seeds", default="1,2,3,4")
    parser.add_argument("--fresh", type=int, default=16)
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--version", default="")
    parser.add_argument("--train", type=int, default=16)
    parser.add_argument("--mult", type=float, default=1.0, help="multiplies the training budget (to see what a search could reach)")
    args = parser.parse_args(argv)
    cls = lab.load(args.file, "optlab_learner")
    version = lab.fields()
    for change in filter(None, args.version.split(",")):
        name, value = change.split("=")
        version[name] = json.loads(value)
    rows_all = []
    for kind in args.kinds.split(","):
        rows = []
        for seed in (int(x) for x in args.seeds.split(",")):
            learner = cls(dict(version))
            for option in args.options:
                name, value = option.split("=")
                learner.o[name] = json.loads(value)
            meter = Meter(0.0)
            problems = [K.make(kind, seed, i, meter, True, args.scale) for i in range(args.train)]
            meter.limit = 40.0 * args.mult * sum(P.construction_units() for P in problems)
            started = time.process_time()
            capability, _, report = learner.acquire([view(P) for P in problems], np.random.default_rng([seed, 0]), None)
            cpu = time.process_time() - started
            scores = [[], []]
            for i in range(args.fresh):
                P = K.make(kind, seed, 100 + i, Meter(float("inf")), False, args.scale)
                V = view(P)
                lay = base.Layout(V, version)
                for j, theta in enumerate((lay.prior(version), lay.vector(capability["weights"]))):
                    _, answer = base.construct(V, lay, theta, np.random.default_rng([seed, 2, i]), int(version["shortlist"]))
                    scores[j].append(P.score(answer))
            rows.append([np.mean(scores[0]), np.mean(scores[1]), cpu, float(bool(report.get("learned"))), meter.used / meter.limit])
        r = np.array(rows)
        rows_all.append(r.mean(axis=0))
        print(f"{kind:10s} prior {r[:, 0].mean():.4f} learned {r[:, 1].mean():.4f} diff {(r[:, 1] - r[:, 0]).mean():+.4f} "
              f"(worst {(r[:, 1] - r[:, 0]).min():+.4f}) accepted {r[:, 3].mean():.2f} cpu {r[:, 2].mean():.2f} units {r[:, 4].mean():.2f}", flush=True)
    m = np.array(rows_all).mean(axis=0)
    print(f"ALL        prior {m[0]:.4f} learned {m[1]:.4f} diff {m[1] - m[0]:+.4f} accepted {m[3]:.2f} cpu {m[2]:.2f}  [{' '.join(args.options)}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
