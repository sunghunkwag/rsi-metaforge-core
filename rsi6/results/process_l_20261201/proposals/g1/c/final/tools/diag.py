"""Diagnostics on the made-up kinds of harness/smoke.py: run a learner over several seeds and print, per
kind and seed, untrained / acquired / gain, the units used and what the report says.

    python proposal/tools/diag.py proposal/learner.py --kinds sequencing,selection --seeds 1,2,3,4

Run from the folder that holds harness/ (the working directory), PYTHONPATH unset.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "harness"))
sys.path.insert(0, ROOT)

import numpy as np

import smoke  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("file")
    parser.add_argument("--kinds", default=",".join(smoke.KINDS))
    parser.add_argument("--seeds", default="1,2,3,4")
    parser.add_argument("--fresh", type=int, default=smoke.N_FRESH)
    parser.add_argument("--keys", default="failed,learned,iterations,constructions,held_back_start,held_back_learned,mode,note")
    args = parser.parse_args(argv)
    smoke.N_FRESH = args.fresh
    cls, version = smoke.load(args.file), smoke.fields()
    keys = args.keys.split(",")
    total = {}
    for kind in args.kinds.split(","):
        rows = []
        for seed in (int(s) for s in args.seeds.split(",")):
            started = time.process_time()
            out = smoke.protocol(cls, version, kind, seed)
            report = json.loads(out["report"])
            rows.append((out["untrained"], out["acquired"], out["cpu_acquire"], out["cpu_apply"]))
            short = {k: report[k] for k in keys if k in report}
            print(f"{kind:11s} seed {seed}: untrained {out['untrained']:.4f} acquired {out['acquired']:.4f} gain "
                  f"{out['acquired'] - out['untrained']:+.4f} | train {out['train'][0]:.0f}/{out['train'][1]:.0f} "
                  f"test {out['units_acquired'][0]:.0f}/{out['units_acquired'][1]:.0f} | cpu {out['cpu_acquire']:.2f}+{out['cpu_apply']:.2f} "
                  f"| bad {out['malformed']} | {json.dumps(short)[:400]}", flush=True)
        r = np.array(rows)
        total[kind] = r.mean(axis=0)
        print(f"{kind:11s} MEAN untrained {r[:, 0].mean():.4f} acquired {r[:, 1].mean():.4f} gain {(r[:, 1] - r[:, 0]).mean():+.4f} "
              f"cpu acquire {r[:, 2].mean():.2f} apply {r[:, 3].mean():.2f}", flush=True)
    m = np.array(list(total.values()))
    print(f"ALL         untrained {m[:, 0].mean():.4f} acquired {m[:, 1].mean():.4f} gain {(m[:, 1] - m[:, 0]).mean():+.4f} "
          f"cpu acquire {m[:, 2].sum():.2f} apply {m[:, 3].sum():.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
