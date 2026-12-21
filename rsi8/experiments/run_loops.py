"""Run level-2 loops and write one record a loop.

    python -m rsi8.experiments.run_loops --out DIR --seeds 1 2 3 --arms rec tern fix_init hand:sepcma --generations 6
"""
from __future__ import annotations

import argparse
import json
from dataclasses import replace
from pathlib import Path

from .. import loop2 as L2
from ..episodes import Size


def config(a) -> L2.Config:
    size = Size(n=a.n1, t=a.t1, fams=a.fams, per=a.per, val=a.val, dims=tuple(a.dims))
    return replace(L2.Config(), n2=a.n2, t2=a.t2, e=a.e, sigma2=a.sigma2, elite=a.elite, gate_train=a.gate_train,
                   gate_dev=a.gate_dev, size=size)


def add_size_arguments(ap) -> None:
    d, s = L2.Config(), Size()
    ap.add_argument("--n1", type=int, default=s.n)
    ap.add_argument("--t1", type=int, default=s.t)
    ap.add_argument("--fams", type=int, default=s.fams)
    ap.add_argument("--per", type=int, default=s.per)
    ap.add_argument("--val", type=int, default=s.val)
    ap.add_argument("--dims", type=int, nargs="+", default=list(s.dims))
    ap.add_argument("--n2", type=int, default=d.n2)
    ap.add_argument("--t2", type=int, default=d.t2)
    ap.add_argument("--e", type=int, default=d.e)
    ap.add_argument("--sigma2", type=float, default=d.sigma2)
    ap.add_argument("--elite", type=int, default=d.elite)
    ap.add_argument("--gate-train", type=int, default=d.gate_train)
    ap.add_argument("--gate-dev", type=int, default=d.gate_dev)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", required=True)
    ap.add_argument("--arms", nargs="+", default=list(L2.ARMS))
    ap.add_argument("--generations", type=int, default=6)
    add_size_arguments(ap)
    a = ap.parse_args(argv)
    cfg = config(a)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    mon = L2.monitor(cfg)
    for seed in a.seeds:
        for arm in a.arms:
            path = out / f"loop_{arm.replace(':', '-')}_seed{seed}.json"
            if path.exists():
                print(f"{path.name}: exists, skipped", flush=True)
                continue
            rec = L2.run_loop(arm, a.generations, cfg, seed, mon=mon, log=lambda s: print(s, flush=True))
            path.write_text(json.dumps(rec))
            print(f"wrote {path.name}: adopted {sum(r['adopted'] for r in rec['records'])} of {a.generations}, {rec['cpu']:.0f} s cpu", flush=True)


if __name__ == "__main__":
    main()
