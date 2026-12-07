"""The kernel's protocol (as harness/smoke.py states it) on the made-up kinds of kinds.py, for one or two
learners side by side, over several seeds.

    python proposal/tools/lab.py proposal/learner.py [--base incumbent/learner.py] [--kinds packing,tour]
                                 [--seeds 1,2,3] [--scale 1.0] [--fresh 8] [--train 16] [--check]

Prints per kind: untrained, acquired and gain of the learner (and of the base, and the differences), the units
used, the CPU of both, and what the report says. ``--check`` also verifies every state method of the made-up
kinds against the slow reference (do it once after editing kinds.py).

Run from the folder that holds harness/, PYTHONPATH unset. Scores here say nothing about a benchmark.
"""
from __future__ import annotations

import argparse
import importlib.util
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
from rsi6.kernel.problem import AssignProblem, Meter, view  # noqa: E402

BUDGET = {"train": 40.0, "test_c": 2.0, "test_e": 1.0}


def load(path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.Learner


def fields() -> dict:
    with open(os.path.join(ROOT, "incumbent", "version.json")) as handle:
        return json.load(handle)


def test_limit(P) -> float:
    if P.kind == "predict":
        return 4.0 * P.construction_units()
    return BUDGET["test_c"] * P.construction_units() + BUDGET["test_e"] * P.n_vars * P.n_vars


def valid(P, answer) -> bool:
    if not isinstance(answer, np.ndarray):
        return False
    if P.kind == "predict":
        return answer.dtype.kind == "f" and answer.shape == (P.n_queries,) and bool(np.all(np.isfinite(answer)))
    return answer.dtype.kind in "iu" and bool(P.well_formed(answer))


def protocol(cls, version, kind, seed, n_train, n_fresh, scale):
    learner = cls(dict(version))
    meter = Meter(0.0)
    problems = [K.make(kind, seed, i, meter, True, scale) for i in range(n_train)]
    meter.limit = BUDGET["train"] * sum(P.construction_units() for P in problems)
    started = time.process_time()
    capability, memory, report = learner.acquire([view(P) for P in problems], np.random.default_rng([seed, 0]), None)
    out = {"cpu_acquire": time.process_time() - started, "train": (meter.used, meter.limit), "malformed": 0, "report": report,
           "capability": json.dumps(capability, sort_keys=True)}
    json.dumps(memory)
    json.dumps(report)
    started = time.process_time()
    for label, cap in (("untrained", None), ("acquired", capability)):
        scores, used, limit = [], 0.0, 0.0
        for i in range(n_fresh):
            P = K.make(kind, seed, n_train + i, Meter(0.0), False, scale)
            P.meter.limit = test_limit(P)
            answer = learner.apply(cap, view(P), np.random.default_rng([seed, 1, i]))
            ok = valid(P, answer)
            scores.append(P.score(answer) if ok else 0.0)
            out["malformed"] += not ok
            used, limit = used + P.meter.used, limit + P.meter.limit
        out[label], out["units_" + label], out["each_" + label] = float(np.mean(scores)), (used, limit), scores
    out["cpu_apply"] = time.process_time() - started
    return out


def check_states(kind: str, seed: int = 5) -> None:
    """Every fast state method against the slow reference of the interface."""
    rng = np.random.default_rng(seed)
    for number in range(3):
        P = K.make(kind, seed, number, Meter(float("inf")), True, 0.5)
        if P.kind != "assign":
            return
        s = P.start()
        for _ in range(P.n_vars):
            U = P.unassigned(s)
            allowed = P.allowed(s)
            pick = U[rng.permutation(len(U))[:3]] if not P.ordered else U
            fast = P.candidates(s, pick)
            slow = AssignProblem._rows(P, s, pick)
            if not np.allclose(fast[:, allowed], slow[:, allowed], atol=1e-6):
                raise AssertionError(f"{kind}: _rows differs from the reference")
            v = int(pick[0])
            ok = allowed if P.domain is None else allowed & P.domain[v]
            o = int(rng.choice(np.flatnonzero(ok)))
            P.assign(s, v, o)
            if not np.allclose(s["tot"], P.partial_totals(s["a"]), atol=1e-6):
                raise AssertionError(f"{kind}: _push differs from the reference")
    print(f"{kind}: state methods agree with the reference")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("file")
    parser.add_argument("--base", default=None)
    parser.add_argument("--kinds", default=",".join(K.KINDS))
    parser.add_argument("--seeds", default="1,2,3")
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--fresh", type=int, default=8)
    parser.add_argument("--train", type=int, default=16)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--keys", default="failed,learned,iterations,constructions,note,plan")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)
    names = args.kinds.split(",")
    if args.check:
        for kind in names:
            check_states(kind)
    version = fields()
    cls = load(args.file, "lab_learner")
    base = load(args.base, "lab_base") if args.base else None
    seeds = [int(s) for s in args.seeds.split(",")]
    keys = args.keys.split(",")
    table = []
    for kind in names:
        rows = []
        for seed in seeds:
            out = protocol(cls, version, kind, seed, args.train, args.fresh, args.scale)
            row = [out["untrained"], out["acquired"], out["cpu_acquire"], out["cpu_apply"], 0.0, 0.0, 0.0, 0.0]
            text = (f"{kind:10s} seed {seed}: untrained {out['untrained']:.4f} acquired {out['acquired']:.4f} gain "
                    f"{out['acquired'] - out['untrained']:+.4f} | train {out['train'][0]:.0f}/{out['train'][1]:.0f} test "
                    f"{out['units_acquired'][0]:.0f}/{out['units_acquired'][1]:.0f} | cpu {out['cpu_acquire']:.2f}+{out['cpu_apply']:.2f}"
                    f" | bad {out['malformed']}")
            if base is not None:
                ref = protocol(base, version, kind, seed, args.train, args.fresh, args.scale)
                row[4:] = [ref["untrained"], ref["acquired"], ref["cpu_acquire"], ref["cpu_apply"]]
                text += (f" || base untrained {ref['untrained']:.4f} acquired {ref['acquired']:.4f} cpu "
                         f"{ref['cpu_acquire']:.2f}+{ref['cpu_apply']:.2f}")
            short = {k: out["report"][k] for k in keys if k in out["report"]}
            if not args.quiet:
                print(text + " | " + json.dumps(short)[:300], flush=True)
            rows.append(row)
        r = np.array(rows).mean(axis=0)
        table.append(r)
        text = f"{kind:10s} MEAN untrained {r[0]:.4f} acquired {r[1]:.4f} gain {r[1] - r[0]:+.4f} cpu {r[2]:.2f}+{r[3]:.2f}"
        if base is not None:
            text += (f" || base untrained {r[4]:.4f} acquired {r[5]:.4f} gain {r[5] - r[4]:+.4f} cpu {r[6]:.2f}+{r[7]:.2f} || "
                     f"d_untrained {r[0] - r[4]:+.4f} d_acquired {r[1] - r[5]:+.4f} d_gain {(r[1] - r[0]) - (r[5] - r[4]):+.4f} "
                     f"cpu x{(r[2] + r[3]) / max(r[6] + r[7], 1e-9):.2f}")
        print(text, flush=True)
    t = np.array(table)
    m = t.mean(axis=0)
    text = f"ALL        MEAN untrained {m[0]:.4f} acquired {m[1]:.4f} gain {m[1] - m[0]:+.4f} cpu {t[:, 2].sum():.2f}+{t[:, 3].sum():.2f}"
    if base is not None:
        text += (f" || base untrained {m[4]:.4f} acquired {m[5]:.4f} gain {m[5] - m[4]:+.4f} cpu {t[:, 6].sum():.2f}+{t[:, 7].sum():.2f} || "
                 f"d_untrained {m[0] - m[4]:+.4f} d_acquired {m[1] - m[5]:+.4f} d_gain {(m[1] - m[0]) - (m[5] - m[4]):+.4f} "
                 f"cpu x{(t[:, 2].sum() + t[:, 3].sum()) / max(t[:, 6].sum() + t[:, 7].sum(), 1e-9):.2f}")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
