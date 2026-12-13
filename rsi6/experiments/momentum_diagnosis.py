"""Reconstruct price dynamics for the archived G16 and fixed Nesterov runs only."""
import argparse
import json
from pathlib import Path
from statistics import fmean

import numpy as np

from rsi6.experiments import audit_optimizer_continuation as archive, cold_allocation
from rsi6.experiments.resume_latent_stream import save_new
from rsi6.kernel.ledger import digest
from rsi6.learner import recursive_optimizer as opt


MEASURES = ("bound", "feasible")
METHODS = ("g16", "nesterov")
STEPS = (3, 4, 7, 12)
EARLY = (4, 5)


def trace(problem, state, accelerated):
    """Capture descent at the actual lookahead point, before moving or projecting."""
    theta, _ = opt.parameters(state)
    x = problem.start.copy()
    velocity = np.zeros_like(x)
    sums, cosines = {}, {}
    for i in range(12):
        def observe(point):
            grad = problem.gradient(point)
            if i + 1 in EARLY:
                h = -grad / problem.scale
                size = np.linalg.norm(velocity) * np.linalg.norm(h)
                cosines[i + 1] = float(h @ velocity / size) if size > 1e-30 else None
            return grad

        x, velocity = opt.step(theta, x, velocity, observe, problem.scale, problem.project,
                               nesterov=i / (i + 3) if accelerated else None)
        if i + 1 in STEPS:
            sums[i + 1] = float(x.sum())
    # Compare dispersion across different numbers of resource constraints.
    return dict(sums=sums, cosines=cosines, dispersion=float(len(x) * x.std())), problem.metrics(x)


def summarize(rows):
    methods = {}
    for name in METHODS:
        traces = [row[name] for row in rows]
        early = {}
        for step in EARLY:
            active = [t["cosines"][step] for t in traces if t["cosines"][step] is not None]
            early[str(step)] = dict(active=len(active), opposed=sum(c < 0. for c in active),
                                    mean_cosine=fmean(active) if active else None)
        methods[name] = dict(mean_price_sum={str(s): fmean(t["sums"][s] for t in traces)
                                             for s in STEPS},
                             opposition=early, mean_final_dispersion=fmean(t["dispersion"] for t in traces))
    return dict(n=len(rows), g16_minus_nesterov={d: fmean(r[d] for r in rows) for d in MEASURES},
                **methods)


def blocks(rows):
    return {str(cap): summarize([r for r in rows if r["capacity"] == cap]) for cap in (25, 50, 75)}


def diagnose():
    old, old_digest = archive.checkpoint("rules.json", archive.ORIGINAL)
    fit, signature = archive.checkpoint("continuation.json", archive.EXTENDED)
    archive.verify_prefix(old, fit)
    first = json.loads((archive.FOLDER / "scores.json").read_bytes())
    late = json.loads((archive.FOLDER / "late_scores.json").read_bytes())
    archive.check(first["fit_digest"] == fit["parent_digest"] == old_digest and old["steps"] == 12
                  and late["primary_digest"] == digest(first) and late["fit_digest"] == signature,
                  "broken optimizer record chain")
    tasks, info = cold_allocation.load()
    archive.check(info == first["allocation"], "changed allocation split or manifest")
    worst = 0.
    panels = {}
    for panel, problems in tasks.items():
        panels[panel] = []
        for i, task in enumerate(problems):
            archive.check(task.key == info["ids"][panel][i], "changed item order")
            capacity = 25 * (1 + int(task.key.split("-")[1]) // 10)
            archive.check(np.allclose(task._limit / task._use.sum(axis=1), capacity / 100,
                                      rtol=0., atol=1e-4), "unexpected capacity stratum")
            row = dict(capacity=capacity, items=len(task._profit))
            for name, record, params, arm, g in (
                ("g16", late, fit, "recursive", 16),
                ("nesterov", first, old, "accelerated", 0),
            ):
                state = params["panels"][panel]["states"][arm][g]
                row[name], replay = trace(task, state, name == "nesterov")
                for d in MEASURES:
                    # The late array starts at G9. Use archived scores for all differences.
                    value = record["scores"][panel][d][arm][-1 if g == 16 else 0][i]
                    error = abs(value - replay[d])
                    archive.check(error <= 1e-10, f"changed {name} {d} for {task.key}")
                    worst = max(worst, error)
                    row[d] = value if name == "g16" else row[d] - value
            panels[panel].append(row)
    all_rows = [r for rows in panels.values() for r in rows]
    archive.check(len(all_rows) == 180, "unexpected instance count")
    return dict(fit_digest=signature, ids_sha256=info["ids_sha256"], checked=4 * len(all_rows),
                max_abs_error=worst, capacity_units="percent of total load",
                dispersion="number of prices times population standard deviation after step 12",
                opposition="negative cosine of prior movement and lookahead descent, active pairs only",
                panels={p: blocks(rows) for p, rows in panels.items()}, pooled=blocks(all_rows),
                by_size={str(n): summarize([r for r in all_rows if r["items"] == n]) for n in (100, 250)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    report = diagnose()
    if args.out is None:
        print(json.dumps(report, allow_nan=False, indent=2))
    else:
        save_new(args.out, report)
