"""CPU of improvers on the level-1 swap's episodes, measured with the improvers interleaved.

    python -m rsi8.experiments.cpu_interleaved run --out FILE --pool sealed --episodes 100 --key 1 --part 0 --parts 2 \
        --improvers m0=LOOP.json:0 rec1=LOOP.json:6 ... --hand sepcma
    python -m rsi8.experiments.cpu_interleaved read --parts "DIR/cpu_interleaved_*.json" --registered DIR --seeds 1 2 3 4 5 6 --out FILE

Rule 3 of section 14 of ``rsi6/RESEARCH_PLAN.md`` asks for CPU measured with the arms interleaved.
``swap l1`` runs one improver after another over all its episodes, so on a machine whose speed
drifts during the job its CPU figures mix the drift with the improvers. ``run`` goes through the
same episodes (the seeds of ``swap l1 --key``) one episode at a time: every improver does the
episode before the next episode starts, in an order that rotates from episode to episode, and each
improver's CPU is added up. It computes nothing new: the scores it writes are the swap's own, and
``read`` refuses to go on unless they are equal, number for number. ``read`` then gives, for every
level-1 comparison of the plan, the CPU of the first side over the second.
"""
from __future__ import annotations

import argparse
import glob
import json
import time
from pathlib import Path

import numpy as np

from rsi7.loop import stream

from ..episodes import draw_episode, install_sealed_scale, product
from .run_loops import add_size_arguments, config
from .swap import POOLS, named


def run(a) -> None:
    cfg = config(a)
    scale = install_sealed_scale() if a.pool == "sealed" else None
    rules = named(a.improvers, a.hand)
    names = list(rules)
    index = [i for i in range(a.episodes) if i % a.parts == a.part]
    cpu, scores = {n: 0.0 for n in names}, {n: [] for n in names}
    warm = draw_episode(stream(a.key, 31, index[0]), POOLS[a.pool], cfg.size)
    for n in names:                                    # not timed: the first use of anything is not an improver's cost
        product(rules[n], warm, cfg.size)
    for j, i in enumerate(index):
        ep = draw_episode(stream(a.key, 31, i), POOLS[a.pool], cfg.size)
        k = j % len(names)
        for n in names[k:] + names[:k]:
            c0 = time.process_time()
            s = product(rules[n], ep, cfg.size)[1]
            cpu[n] += time.process_time() - c0
            scores[n].append(s)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps({"pool": a.pool, "key": a.key, "episodes": index, "scale": scale, "cpu": cpu, "names": names}))
    np.savez_compressed(Path(a.out).with_suffix(".npz"), **{"scores." + n: np.array(v, dtype=np.float32) for n, v in scores.items()})
    print("wrote", a.out, flush=True)


def read(a) -> None:
    parts = sorted(glob.glob(a.parts))
    cpu, checked = {}, 0
    registered = {}
    for path in sorted(glob.glob(str(Path(a.registered) / "swap_l1_*.npz"))):
        with np.load(path) as z:
            registered.update({k: z[k] for k in z.files})
    for path in parts:
        d = json.loads(Path(path).read_text())
        with np.load(Path(path).with_suffix(".npz")) as z:
            for n in d["names"]:
                if not np.array_equal(z["scores." + n], registered["scores." + n][d["episodes"]]):
                    raise SystemExit(f"{n}: the scores of {path} are not the registered ones")
                checked += z["scores." + n].size
                cpu[n] = cpu.get(n, 0.0) + d["cpu"][n]
    S = a.seeds
    rec, tern = [f"rec{s}" for s in S], [f"tern{s}" for s in S]
    sides = {"A1": (rec, ["m0"]), "A1b": (rec, ["hand:sepcma"]), "A3": (rec, [f"fix{s}" for s in S]),
             "A4": (rec, [f"hnd{s}" for s in S]), "A_late": (rec, [f"rec{s}g{a.early}" for s in S]),
             "A_tern": (tern, ["m0"]), "A_tern_rec": (tern, rec)}
    ratio = {k: float(np.mean([cpu[n] for n in x]) / np.mean([cpu[n] for n in y])) for k, (x, y) in sides.items()}
    out = {"episodes": sum(len(json.loads(Path(p).read_text())["episodes"]) for p in parts), "scores_checked": int(checked),
           "cpu": cpu, "cpu_ratio": ratio,
           "within_1.15": {k: bool(1 / 1.15 <= v <= 1.15) for k, v in ratio.items()}}
    Path(a.out).write_text(json.dumps(out, indent=1))
    print(f"{checked} scores equal the registered ones; CPU-seconds an improver: "
          f"{min(cpu.values()):.1f} to {max(cpu.values()):.1f} (mean {np.mean(list(cpu.values())):.1f})")
    for k, v in ratio.items():
        print(f"{k:11s} CPU, first / second: {v:.3f}  {'within' if out['within_1.15'][k] else 'outside'} the factor 1.15")
    print("wrote", a.out)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="mode", required=True)
    r = sub.add_parser("run")
    r.add_argument("--out", required=True)
    r.add_argument("--pool", choices=tuple(POOLS), required=True)
    r.add_argument("--episodes", type=int, required=True)
    r.add_argument("--key", type=int, default=1)
    r.add_argument("--part", type=int, default=0)
    r.add_argument("--parts", type=int, default=1)
    r.add_argument("--improvers", nargs="*", default=[])
    r.add_argument("--hand", nargs="*", default=[])
    add_size_arguments(r)
    q = sub.add_parser("read")
    q.add_argument("--parts", required=True)
    q.add_argument("--registered", required=True)
    q.add_argument("--seeds", type=int, nargs="+", required=True)
    q.add_argument("--early", type=int, default=2)
    q.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    run(a) if a.mode == "run" else read(a)


if __name__ == "__main__":
    main()
