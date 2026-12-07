"""Write the self-model arm A of the loop ended with (its global part) as a model file of ``rsi6/selfsim``.

    python -m rsi6.selfsim.export_a --loop loop.json --out rsi6/selfsim/sa.json

The loop (``rsi6/experiments/dev_selfsim_loop.py``) records A's model after every refit
(``models_A``: S0, then after generations 1, 2 and 3). The last one is written here unchanged, with
the loop's file named in its ``meta``. A's corrections per category are not written: they can apply
only to the categories A measured.
"""
from __future__ import annotations

import argparse
import hashlib
import json


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--loop", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    raw = open(args.loop, "rb").read()
    data = json.loads(raw)
    model = dict(data["models_A"][-1])
    model["meta"] = {"what": "SA: the self-model of arm A after the loop's last refit (global part only)",
                     "loop_sha256": hashlib.sha256(raw).hexdigest(), "refits": len(data["models_A"]) - 1}
    with open(args.out, "w") as handle:
        json.dump(model, handle, indent=1)
    print(args.out, hashlib.sha256(open(args.out, "rb").read()).hexdigest())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
