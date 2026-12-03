"""Ways of answering a fresh instance compared on the same acquired capability.

For each kind and seed the learner acquires once; every fresh instance is then answered, under the registered
limit of a fresh instance, by variants of the capability:

  plain    the weights alone (the incumbent's random changes after the construction)
  edits    the weights and the record of the kinds of change (no rebuilds)
  full     the capability as acquired (rebuilds only if the trial on the training problems said so)
  rebuild  the same with rebuilds switched on whatever the trial said

and with no capability (untrained). The differences between the columns are then differences of the answering
alone, the search for the weights being the same.

    python proposal/tools/applylab.py --kinds sequencing,tour --seeds 1,2,3 --fresh 16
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

NAMES = ("untrained", "plain", "edits", "full", "rebuild")


def variants(capability):
    plain = {k: v for k, v in capability.items() if k not in ("edits", "rebuild")}
    edits = dict(capability, rebuild=0)
    forced = dict(capability, rebuild=1)
    return {"untrained": None, "plain": plain, "edits": edits, "full": capability, "rebuild": forced}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("options", nargs="*")
    parser.add_argument("--file", default=os.path.join(ROOT, "proposal", "learner.py"))
    parser.add_argument("--kinds", default=",".join(K.ASSIGN))
    parser.add_argument("--seeds", default="1,2,3")
    parser.add_argument("--fresh", type=int, default=16)
    parser.add_argument("--train", type=int, default=16)
    parser.add_argument("--scale", type=float, default=1.0)
    args = parser.parse_args(argv)
    cls, version = lab.load(args.file, "applylab_learner"), lab.fields()
    overall = []
    for kind in args.kinds.split(","):
        rows, cpus, used = [], [], []
        for seed in (int(x) for x in args.seeds.split(",")):
            learner = cls(dict(version))
            for option in args.options:
                name, value = option.split("=")
                learner.o[name] = json.loads(value)
            meter = Meter(0.0)
            problems = [K.make(kind, seed, i, meter, True, args.scale) for i in range(args.train)]
            meter.limit = 40.0 * sum(P.construction_units() for P in problems)
            capability, _, report = learner.acquire([view(P) for P in problems], np.random.default_rng([seed, 0]), None)
            caps = variants(capability)
            scores, cpu = {name: [] for name in NAMES}, {name: 0.0 for name in NAMES}
            for i in range(args.fresh):
                for name in NAMES:
                    P = K.make(kind, seed, 100 + i, Meter(0.0), False, args.scale)
                    P.meter.limit = lab.test_limit(P)
                    started = time.process_time()
                    answer = learner.apply(caps[name], view(P), np.random.default_rng([seed, 1, i]))
                    cpu[name] += time.process_time() - started
                    scores[name].append(P.score(answer) if lab.valid(P, answer) else 0.0)
            rows.append([np.mean(scores[name]) for name in NAMES])
            cpus.append([cpu[name] for name in NAMES])
            used.append(float(bool((report.get("ways") or {}).get("rebuild"))))
        r, c = np.array(rows).mean(axis=0), np.array(cpus).mean(axis=0)
        overall.append(np.concatenate([r, c]))
        print(f"{kind:10s} " + "  ".join(f"{name} {r[j]:.4f}" for j, name in enumerate(NAMES)) + f"  | rebuilds chosen {np.mean(used):.2f}"
              + " | cpu " + " ".join(f"{c[j]:.2f}" for j in range(len(NAMES))), flush=True)
    m = np.array(overall).mean(axis=0)
    print(f"{'ALL':10s} " + "  ".join(f"{name} {m[j]:.4f}" for j, name in enumerate(NAMES)) + " | cpu "
          + " ".join(f"{m[len(NAMES) + j]:.2f}" for j in range(len(NAMES))) + f"  [{' '.join(args.options)}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
