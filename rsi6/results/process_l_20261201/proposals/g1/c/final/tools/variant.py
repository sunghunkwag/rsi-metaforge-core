"""Run the incumbent with some version fields changed, on the made-up kinds (to see what a field is worth before
writing code around it):

    python proposal/tools/variant.py shortlist=1 model.batch=4 --kinds packing,matching --seeds 1,2,3
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for p in (HERE, ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np

import kinds as K  # noqa: E402
import lab  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("changes", nargs="*")
    parser.add_argument("--file", default=os.path.join(ROOT, "incumbent", "learner.py"))
    parser.add_argument("--kinds", default=",".join(K.KINDS))
    parser.add_argument("--seeds", default="1,2,3")
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--fresh", type=int, default=8)
    args = parser.parse_args(argv)
    version = lab.fields()
    for change in args.changes:
        name, value = change.split("=")
        version[name] = json.loads(value) if value[0] in "-0123456789\"" else value
    cls = lab.load(args.file, "variant_learner")
    means = []
    for kind in args.kinds.split(","):
        rows = []
        for seed in (int(s) for s in args.seeds.split(",")):
            out = lab.protocol(cls, version, kind, seed, 16, args.fresh, args.scale)
            rows.append([out["untrained"], out["acquired"], out["cpu_acquire"], out["cpu_apply"], float(bool(out["report"].get("learned")))])
        r = np.array(rows).mean(axis=0)
        means.append(r)
        print(f"{kind:10s} untrained {r[0]:.4f} acquired {r[1]:.4f} gain {r[1] - r[0]:+.4f} cpu {r[2]:.2f}+{r[3]:.2f} learned {r[4]:.2f}", flush=True)
    m = np.array(means).mean(axis=0)
    print(f"ALL        untrained {m[0]:.4f} acquired {m[1]:.4f} gain {m[1] - m[0]:+.4f} cpu {m[2]:.2f}+{m[3]:.2f} learned {m[4]:.2f}  [{' '.join(args.changes)}]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
