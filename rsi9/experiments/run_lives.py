"""Run lives. A life that was interrupted is started again from birth: it depends on its arguments only.

    python -m rsi9.experiments.run_lives --out DIR --arms self frozen hand --seeds 1 2 3 --days 40
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from rsi9 import world
from rsi9.life import ARMS, Life, live


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--arms", nargs="+", default=["self", "frozen", "hand"], choices=ARMS)
    ap.add_argument("--seeds", type=int, nargs="+", required=True)
    ap.add_argument("--days", type=int, default=40)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for seed in a.seeds:
        for arm in a.arms:
            p = out / f"life_{arm}_{seed}.json"
            if p.exists() and len(json.loads(p.read_text())["days"]) == a.days + 1:
                print(p, "is there")
                continue

            def save(d, p=p):
                tmp = p.with_suffix(".tmp")
                tmp.write_text(json.dumps(d))
                os.replace(tmp, p)
            live(arm, seed, world, Life(days=a.days), log=lambda s: print(s, flush=True), after_day=save)


if __name__ == "__main__":
    main()
