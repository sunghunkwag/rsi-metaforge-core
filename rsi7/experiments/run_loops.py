"""Run arms of the loop (``rsi7/loop.py``) and write one JSON record per arm and loop seed.

    python -m rsi7.experiments.run_loops --out DIR --seeds 1 2 --arms rec fix_init hand:sepcma \
        --generations 12 [--sigma0 0.2 --n-meta 32 --t-meta 30 --batch 16 --val 200]

``hand:<name>`` arms: sepcma, snes, hill, openai (OpenAI-ES with Adam step 0.3 sigma0).
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from .. import engine as E
from .. import loop as LP

HAND = {
    "sepcma": lambda: E.Rule.hand(E.SEPCMA),
    "snes": lambda: E.Rule.hand(E.SNES),
    "hill": lambda: E.Rule.hand(E.HILL),
    "openai": lambda: E.Rule.hand(E.OPENAI, 0.3),
}


def monitors(seed: int = 4242) -> dict:
    """Fixed problems that only describe a loop's course; no decision reads them."""
    return {"train": E.draw_tasks(seed, E.TRAIN_FAMILIES, 60), "dev": E.draw_tasks(seed + 1, E.DEV_FAMILIES, 150)}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", required=True)
    ap.add_argument("--arms", nargs="+", required=True)
    ap.add_argument("--generations", type=int, default=12)
    ap.add_argument("--sigma0", type=float, default=LP.Config.sigma0)
    ap.add_argument("--n-meta", type=int, default=LP.Config.n_meta)
    ap.add_argument("--t-meta", type=int, default=LP.Config.t_meta)
    ap.add_argument("--batch", type=int, default=LP.Config.batch_per_family)
    ap.add_argument("--val", type=int, default=LP.Config.val_per_family)
    ap.add_argument("--fixed-batch", action="store_true", help="one batch per meta-step instead of a fresh one every generation")
    ap.add_argument("--elite", type=int, default=0, help="the second chance of PLAN_S2.md: how many best candidates may be recommended instead of the mean")
    ap.add_argument("--start", default="designed", choices=("designed", "blank"),
                    help="designed: the hand-designed starting rule; blank: a random rule drawn from the loop seed")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cfg = LP.Config(n_meta=a.n_meta, t_meta=a.t_meta, sigma0=a.sigma0, batch_per_family=a.batch, val_per_family=a.val,
                    fresh=not a.fixed_batch, elite=a.elite)
    mon = monitors()
    hand_ref = {k: {n: float(E.scores(f(), tk).mean()) for n, tk in mon.items()} for k, f in HAND.items()}
    print("monitor scores of the hand-written rules:", json.dumps(hand_ref), flush=True)
    for seed in a.seeds:
        theta0 = E.theta_init(0) if a.start == "designed" else E.theta_blank(seed)
        print(f"seed {seed}: start '{a.start}' " + " ".join(
            f"{n} {float(E.scores(E.Rule.learned(theta0), tk).mean()):+.3f}" for n, tk in mon.items()), flush=True)
        for arm in a.arms:
            path = out / f"loop_{arm.replace(':', '-')}_seed{seed}.json"
            if path.exists():
                print("exists, skipped:", path, flush=True)
                continue
            t0 = time.time()
            if arm.startswith("hand:"):
                res = LP.run_loop("hand", theta0, a.generations, cfg, seed, hand=HAND[arm[5:]](), monitor=mon,
                                  log=lambda s: print(s, flush=True))
                res["arm"] = arm
            else:
                res = LP.run_loop(arm, theta0, a.generations, cfg, seed, monitor=mon, log=lambda s: print(s, flush=True))
            res["wall"] = time.time() - t0
            res["monitor_hand"] = hand_ref
            path.write_text(json.dumps(res))
            print(f"wrote {path.name}: adopted {sum(r['adopted'] for r in res['records'])} of {a.generations}, "
                  f"{res['wall']:.0f} s wall, {res['cpu']:.0f} s cpu", flush=True)


if __name__ == "__main__":
    main()
