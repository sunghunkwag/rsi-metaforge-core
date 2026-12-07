"""The learned part, as the note of generation 2 measures it, on the made-up kinds of ``bench.py``.

    python proposal/tools/learned.py proposal/learner.py [--kinds quad,bins] [--seeds 1,2,3] [--fresh 12]
                                     [--base incumbent/g1a_s2.py] [--set NAME=VALUE]

For each learner (the proposal, and the incumbent with ``--base``) and each kind and seed: ``acquire``
on 16 training problems, then every fresh problem answered untrained, with the acquired capability,
and with every *control* capability (the learner's way of answering with starting values only, each
setting of its switches). The learned part of a kind is the mean acquired score minus the best of the
mean untrained score and the mean score of each control. The controls come from the module's
``controls(problems, learner)`` if it has one, else from the incumbent's capability layout.

Printed per kind: untrained, best control, acquired, learned part; with ``--base`` the changes, the
10 % point of the change of the learned part over seeds resampled (2000 draws), and the CPU ratio of
the runs themselves (acquiring and answering untrained and acquired; the controls are not counted).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bench  # noqa: E402
import numpy as np  # noqa: E402
from rsi6.kernel.problem import Meter, view  # noqa: E402
from rsi6.learner import learner as base  # noqa: E402


def incumbent_controls(problems, learner):
    """The incumbent's capability with starting values: no fitted weights, no second policy; every
    switch (``extra``) tried each way."""
    P = problems[0]
    if P.kind == "predict":
        return []
    v = learner.v
    lay = base.Layout(P, v)
    start = lay.prior(v)
    quick = []
    for Q in problems:
        lq = base.Layout(Q, v)
        q = sys.modules[type(learner).__module__].Quick(Q, lq) if hasattr(sys.modules[type(learner).__module__], "Quick") else None
        quick.append(q is not None and q.valid and v["feat.scale"] == "minmax" and not lq.templates)
    fast = all(quick)
    known = all(Q.start_answer is not None for Q in problems)
    out = []
    for extra in ((0, 6) if fast else (0,)):
        out.append({"kind": "assign", "weights": lay.weights(start), "learned": True, "fast": bool(fast),
                    "shortlist": 1 if fast else int(v["shortlist"]), "alts": [], "rebuild": bool(known), "extra": extra})
    return out


def run(cls, module, version, kind, seed, n_fresh):
    learner = cls(dict(version))
    meter = Meter(0.0)
    problems = [bench.instance(kind, seed, i, meter, True) for i in range(bench.N_TRAIN)]
    meter.limit = bench.BUDGET["train"] * sum(P.construction_units() for P in problems)
    views = [view(P) for P in problems]
    t0 = time.process_time()
    capability, memory, report = learner.acquire(views, np.random.default_rng([seed, 0]), None)
    cpu = time.process_time() - t0
    parts = {"acquire": cpu, "untrained": 0.0, "acquired": 0.0}
    json.dumps(capability), json.dumps(memory), json.dumps(report)
    free = [view(bench.instance(kind, seed, i, Meter(float("inf")), True)) for i in range(bench.N_TRAIN)]
    controls = module.controls(free, learner) if hasattr(module, "controls") else incumbent_controls(free, learner)
    out = {"report": report, "capability": capability}
    for label, cap in [("untrained", None), ("acquired", capability)] + [(f"control{j}", c) for j, c in enumerate(controls)]:
        scores = []
        for i in range(n_fresh):
            P = bench.instance(kind, seed, bench.N_TRAIN + i, Meter(0.0), False)
            P.meter.limit = bench.test_limit(P)
            if hasattr(P, "_ref"):
                P._ref = bench.REFS.get((kind, seed, i))
            t0 = time.process_time()
            answer = learner.apply(cap, view(P), np.random.default_rng([seed, 1, i]))
            if label in ("untrained", "acquired"):
                cpu += time.process_time() - t0
                parts[label] += time.process_time() - t0
            scores.append(P.score(answer) if bench.valid(P, answer) else 0.0)
            if hasattr(P, "_ref"):
                bench.REFS[(kind, seed, i)] = P._ref
        out[label] = float(np.mean(scores))
    out["controls"] = [out[f"control{j}"] for j in range(len(controls))]
    out["cpu"] = cpu
    out["parts"] = parts
    return out


def summary(runs):
    un = np.array([r["untrained"] for r in runs])
    ac = np.array([r["acquired"] for r in runs])
    k = max(len(r["controls"]) for r in runs)
    ctl = np.array([[r["controls"][j] if j < len(r["controls"]) else -1.0 for j in range(k)] for r in runs]) if k else np.zeros((len(runs), 0))
    return un, ac, ctl


def learned_part(un, ac, ctl, idx):
    best = un[idx].mean()
    if ctl.shape[1]:
        best = max(best, float(ctl[idx].mean(axis=0).max()))
    return float(ac[idx].mean() - best), best


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("file")
    parser.add_argument("--kinds", default="bins,shop,quad,sack,series,fix,route,tasks,plain")
    parser.add_argument("--seeds", default="1,2,3")
    parser.add_argument("--fresh", type=int, default=12)
    parser.add_argument("--base", default=None)
    parser.add_argument("--set", action="append", default=[], metavar="NAME=VALUE")
    parser.add_argument("--report", action="store_true")
    args = parser.parse_args(argv)
    with open(os.path.join(bench.ROOT, "incumbent", "version.json")) as handle:
        version = json.load(handle)
    learners = [("new", bench.load(args.file, "proposal_learner"), sys.modules["proposal_learner"])]
    for item in args.set:
        name, value = item.split("=", 1)
        setattr(sys.modules["proposal_learner"], name, json.loads(value.lower()) if value.lower() in ("true", "false", "null") else float(value))
    if args.base:
        learners.insert(0, ("old", bench.load(args.base, "base_learner"), sys.modules["base_learner"]))
    seeds = [int(x) for x in args.seeds.split(",")]
    rng = np.random.default_rng(0)
    draws = rng.integers(len(seeds), size=(2000, len(seeds)))
    totals = {name: [0.0, 0.0, 0.0, 0.0] for name, _, _ in learners}
    for kind in args.kinds.split(","):
        res = {}
        for name, cls, module in learners:
            runs = [run(cls, module, version, kind, seed, args.fresh) for seed in seeds]
            un, ac, ctl = summary(runs)
            part, best = learned_part(un, ac, ctl, np.arange(len(seeds)))
            res[name] = (un, ac, ctl, runs)
            cpu = sum(r["cpu"] for r in runs)
            totals[name][0] += cpu
            totals[name][1] += ac.mean()
            totals[name][2] += part
            totals[name][3] += un.mean()
            ctl_txt = " ".join(f"{x:.4f}" for x in (ctl.mean(axis=0) if ctl.shape[1] else []))
            pa = {k: sum(r["parts"][k] for r in runs) for k in ("acquire", "untrained", "acquired")}
            print(f"{kind:7s}{name:4s} untrained {un.mean():.4f} controls [{ctl_txt}] acquired {ac.mean():.4f} "
                  f"learned {part:+.4f}  per seed acq [{' '.join(f'{x:.3f}' for x in ac)}]  cpu {cpu:.2f} "
                  f"(acq {pa['acquire']:.2f} un {pa['untrained']:.2f} ac {pa['acquired']:.2f})", flush=True)
            if args.report:
                for r in runs:
                    rep = {k: v for k, v in r["report"].items() if k not in ("descriptors", "trace")}
                    print("     report:", json.dumps(rep)[:1200])
        if len(learners) == 2:
            (uo, ao, co, ro), (un_, an, cn, rn) = res["old"], res["new"]
            d_part = []
            for idx in draws:
                d_part.append(learned_part(un_, an, cn, idx)[0] - learned_part(uo, ao, co, idx)[0])
            full = learned_part(un_, an, cn, np.arange(len(seeds)))[0] - learned_part(uo, ao, co, np.arange(len(seeds)))[0]
            cpu_o, cpu_n = sum(r["cpu"] for r in ro), sum(r["cpu"] for r in rn)
            print(f"{kind:7s}diff acquired {an.mean() - ao.mean():+.4f} untrained {un_.mean() - uo.mean():+.4f} "
                  f"learned {full:+.4f} (10% point {np.quantile(d_part, 0.1):+.4f})  cpu ratio {cpu_n / max(cpu_o, 1e-9):.2f}", flush=True)
    if len(learners) == 2:
        o, n = totals["old"], totals["new"]
        k = len(args.kinds.split(","))
        print(f"ALL    mean diff acquired {(n[1] - o[1]) / k:+.4f} learned {(n[2] - o[2]) / k:+.4f} untrained {(n[3] - o[3]) / k:+.4f}"
              f"  cpu ratio {n[0] / max(o[0], 1e-9):.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
