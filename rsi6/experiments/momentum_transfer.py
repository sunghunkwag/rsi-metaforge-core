"""Pre-registered continuation of the same optimizer from G16 through G24."""
import argparse
import hashlib
import json
from pathlib import Path
from time import process_time

import numpy as np

from rsi6.experiments import dev_recursive_optimizer as base, optimizer_stream as source
from rsi6.experiments import continue_optimizer, large_allocation, momentum_reading as stats
from rsi6.experiments.resume_latent_stream import save_new
from rsi6.kernel.ledger import digest
from rsi6.learner import projected_momentum as opt


FOLDER = source.ROOT / "results/momentum_transfer"
TRAIN = "1a6edaeacb7e5af7923fe31d99eab34fcabc4a31e85aebefe1e9cbe05be38e13"
FRESH = "5f12e35c844d5e9e7bec8005f5c4d6fc902c5fe93cb6048cbfc716a7ce2cd18e"
MODES = dict(full="project", ordinary="project", restart="restart", plain="plain")
FILES = ("experiments/momentum_transfer.py", "experiments/momentum_reading.py",
         "experiments/large_allocation.py", "learner/projected_momentum.py",
         "environments/manifests/extensions/knapsack500.json",
         "results/momentum_transfer/PLAN.md", "results/recursive_optimizer/continuation.json",
         "results/recursive_optimizer/late_scores.json")


def files():
    return {**continue_optimizer.files(), **{
        f: hashlib.sha256((source.ROOT / f).read_text(encoding="utf-8").encode()).hexdigest()
        for f in FILES}}


class Curve(source.Curve):
    """Same twelve-step relative gap and scale as the previous study."""
    def loss(self, theta, mode):
        x = np.zeros_like(self.b)
        v = np.zeros_like(x)
        total = 0.
        for _ in range(source.STEPS):
            x, v = opt.step(theta, x, v, self.gradient, 1., mode, batch=True)
            gap = np.sum(x * (self.product(x) - 2*self.b), axis=1)
            total += float(np.mean(1 + gap / self.gap))
        return total / source.STEPS


def train(history, blocks, parent, modes=MODES, advance=opt.advance):
    def objective(block):
        return Curve([history[k][-60:] for k in block]).loss

    original = parent["states"]["recursive"][-1]
    states = {a: [dict(**original, mode="accelerated" if a == "accelerated" else "plain")]
              for a in stats.ARMS}
    logs, cpu = ({a: [] for a in modes} for _ in range(2))
    guard = objective(blocks[0])
    for g in range(stats.START+1, stats.END+1):
        batch, validate = objective(blocks[2*g-1]), objective(blocks[2*g])
        for a in base.rotate(stats.ARMS, g):
            previous = states[a][-1]
            if a in modes:
                (state, decision), seconds = base.timed(
                    lambda: advance(previous, batch, validate, guard, parent["scale"], modes[a],
                                    ordinary=a == "ordinary"), 4)
                logs[a].append(decision)
                cpu[a].append(seconds)
            else:
                state = previous
            states[a].append(state)
    return dict(states=states, logs=logs, scale=parent["scale"], cpu=cpu)


def fit(fingerprints=files, modes=MODES, advance=opt.advance):
    old = continue_optimizer.read_record(base.FOLDER / "continuation.json")
    history, info = source.load(stats.END)
    if (info["ids_sha256"] != TRAIN or old["code"] != continue_optimizer.files()
            or info["manifest"] != old["source"]["manifest"]
            or any(keys[:33] != old["source"]["ids"][p] for p, keys in info["ids"].items())
            or len(set(k for groups in info["ids"].values() for group in groups for k in group)) != 6272):
        raise ValueError("unexpected source lineage")
    fitted = {p: train(history, blocks, old["panels"][p], modes, advance)
              for p, blocks in info["ids"].items()}
    record = dict(source=info, parent=old["digest"], panels=fitted, code=fingerprints())
    return dict(**record, digest=digest(record))


class Prices:
    """Batch independent same-shape tasks without sharing any update statistics."""
    def __init__(self, items):
        self.indices = [i for i, _ in items]
        self.r, self.p, self.b = [np.stack([getattr(p, key) for _, p in items])
                                 for key in ("_r", "_p", "_b")]
        self.scale = np.array([p.scale for _, p in items])[:, None]

    def gradient(self, x):
        reduced = self.p - np.einsum("bmn,bm->bn", self.r, x)
        selected = np.exp(-np.logaddexp(0., -reduced / base.cold_allocation.TAU))
        return self.b - np.einsum("bmn,bn->bm", self.r, selected)


def nonnegative(x):
    return np.maximum(x, 0.)


class Probe:
    def __init__(self, classification, allocations, solve=opt.solve):
        self.classes = {d: base.Classification(*task[:3]) for d, task in classification.items()}
        groups = {}
        for i, problem in enumerate(allocations):
            groups.setdefault(problem._r.shape, []).append((i, problem))
        self.groups = [Prices(items) for items in groups.values()]
        self.count = len(allocations)
        self.solve = solve

    def apply(self, state, steps):
        logp = {}
        for d, task in self.classes.items():
            weights = self.solve(state, task.start, task.gradient, task.scale, steps)
            logp[d] = base.log_probabilities(task.q @ weights)
        prices = [None] * self.count
        for group in self.groups:
            x = self.solve(state, np.zeros_like(group.b), group.gradient, group.scale,
                           steps, nonnegative, batch=True)
            for i, row in zip(group.indices, x):
                prices[i] = row
        return logp, prices


def measure(states, classification, allocations, confirm=False, solve=opt.solve):
    probe = Probe(classification, allocations, solve)
    arms = stats.ARMS
    indices = [-1] if confirm else range(stats.GENERATIONS + 1)
    scores = {d: {a: [] for a in arms} for d in (*classification, *stats.ALLOCATION)}
    rates = {d: {a: [] for a in arms} for d in classification}
    decisions, cpu = ({a: [] for a in arms} for _ in range(2))
    repeats = 64 if confirm else 6
    for g in indices:
        for a in base.rotate(arms, g):
            prediction, elapsed = base.timed(lambda: probe.apply(states[a][g], source.STEPS), repeats)
            values, accuracy, outcomes = base.outcomes(prediction, classification, allocations)
            cpu[a].append(elapsed)
            decisions[a].append(outcomes)
            for d, v in values.items():
                scores[d][a].append(v)
            for d, v in accuracy.items():
                rates[d][a].append(v)
    totals = {a: sum(cpu[a]) for a in arms}
    extra = {}
    for control in stats.CONTROLS:
        cheap, other = sorted(("full", control), key=totals.get)
        if totals[cheap] * 1.15 >= totals[other]:
            continue
        attempts = []
        for steps in range(source.STEPS+1, 4 * source.STEPS+1):
            predictions, seconds = base.timed(
                lambda: [probe.apply(states[cheap][g], steps) for g in indices], repeats)
            attempts.append([steps, seconds])
            if abs(seconds / totals[other]-1) <= .10:
                extra[control] = dict(arm=cheap, attempts=attempts, matched=True,
                                      scores=[base.outcomes(x, classification, allocations)[0]
                                              for x in predictions])
                break
            if seconds > totals[other] * 1.1:
                break
        if control not in extra:
            extra[control] = dict(arm=cheap, attempts=attempts, matched=False)
    return dict(scores=scores, accuracy=rates, decisions=decisions,
                cpu=dict(seconds=cpu, totals=totals, matched=extra))


def score(record, confirm=False, fingerprints=files, solve=opt.solve, prior_path=None):
    if (record["digest"] != digest({k: v for k, v in record.items() if k != "digest"})
            or record["code"] != fingerprints()):
        raise ValueError("changed fit or protocol")
    if confirm:
        prior_path = prior_path or FOLDER / "scores.json"
        allocation, info = large_allocation.load()
        classes, ci = {p: {} for p in stats.PANELS}, {}
        if digest(info) != FRESH:
            raise ValueError("unregistered 500-item cases")
    else:
        prior_path = prior_path or base.FOLDER / "late_scores.json"
        allocation, info = base.cold_allocation.load()
        classes, ci = base.cold_classes.load()
        if digest(info) != base.ALLOCATION or digest(ci) != base.CLASSES:
            raise ValueError("changed development panel")
    prior = json.loads(prior_path.read_bytes())
    if confirm and record["digest"] != prior["fit_digest"]:
        raise ValueError("confirmation must use the same policies")
    panels = {p: measure(record["panels"][p]["states"], classes[p], allocation[p], confirm, solve)
              for p in stats.PANELS}
    values = {p: row["scores"] for p, row in panels.items()}
    reader = stats.confirm if confirm else stats.reading
    return dict(fit_digest=record["digest"], prior_digest=digest(prior), classes=ci, allocation=info,
                panels=panels, reading=reader(values, prior["reading"]["holm"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("fit", "score", "confirm"))
    parser.add_argument("--frozen", type=Path, default=FOLDER / "rules.json")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("choose an unused output path")
    save_new(args.out, fit() if args.stage == "fit" else score(
        continue_optimizer.read_record(args.frozen), args.stage == "confirm"))
