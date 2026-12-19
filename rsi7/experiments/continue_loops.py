"""Continue the recursive arm from rules of earlier loops, in the frame they have or in the extended
frame (the structural proposal of ``rsi7/PLAN_S1.md``).

    python -m rsi7.experiments.continue_loops --out DIR --generations 6 [--extend] \
        --from 101=path/loop_rec_seed1.json:8 102=path/loop_rec_seed2.json:8 ...

``seed=path:generation``: the new loop's seed and the rule it starts from. With ``--extend`` the
rule is first written in the extended frame (two more numbers, both 0). Both versions of a seed see
the same batches, validation sets and search seeds.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from .. import engine as E
from .. import loop as LP
from .improver_test import rule_at
from .run_loops import monitors


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--from", dest="sources", nargs="+", required=True)
    ap.add_argument("--generations", type=int, default=6)
    ap.add_argument("--extend", action="store_true")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    cfg = LP.Config()
    mon = monitors()
    for spec in a.sources:
        seed, rest = spec.split("=", 1)
        path, gen = rest.rsplit(":", 1)
        theta0 = rule_at(path, int(gen))
        if a.extend:
            theta0 = E.extend(theta0)
        name = out / f"loop_{'ext' if a.extend else 'base'}_seed{seed}.json"
        if name.exists():
            print("exists, skipped:", name, flush=True)
            continue
        print(f"seed {seed}: from {path}:{gen}, {'extended' if a.extend else 'same'} frame, start " + " ".join(
            f"{n} {float(E.scores(E.Rule.learned(theta0), tk).mean()):+.3f}" for n, tk in mon.items()), flush=True)
        t0 = time.time()
        res = LP.run_loop("rec", theta0, a.generations, cfg, int(seed), monitor=mon, log=lambda s: print(s, flush=True))
        res["source"] = {"path": path, "generation": int(gen), "extended": bool(a.extend)}
        res["wall"] = time.time() - t0
        name.write_text(json.dumps(res))
        print(f"wrote {name.name}: adopted {sum(r['adopted'] for r in res['records'])} of {a.generations}", flush=True)


if __name__ == "__main__":
    main()
