"""Process L: a learner run on small made-up instances, by the kernel's protocol.

    python harness/smoke.py proposal/learner.py [--kinds packing,series] [--seed 1]

(in the repository: ``python -m rsi6.experiments.llm_smoke FILE``). The file is a module with a
class ``Learner``; it is built with the version fields in force (``incumbent/version.json`` in a
folder handed to a proposer, the adopted learner's fields in the repository).

The instances are made up here from random numbers. Each kind has the generic layout of one of
the five kinds a proposer is shown: which arrays a view exposes, whether the variables are
ordered, which groups are hard, what the capacities are. As there, the instances of a kind
differ in size, and an attribute column can be all zeros. Nothing of their data is here, the
instances are far smaller, and the scores are measured against simple bounds made up with the
instances. A score here says nothing about a benchmark: the run shows that a learner keeps the
contract, how it uses its units, and what its CPU is.

The protocol is the kernel's (``rsi6/kernel/run.py``): one meter for all training instances with
the limit of a registered run, 40 constructions an instance; ``acquire``; then every fresh
instance answered twice by the same learner object, with no capability and with the acquired
one, each time with a meter of its own (two constructions and one unit per pair of variables in
the assignment form, four passes over the data in the prediction form) and the same random
generator. An answer that is not well formed scores 0. Everything is then done a second time
from the same seeds, and the capability and every answer are compared.

For each kind the command prints the mean scores, the units used against the limits, the CPU,
and whether the second run gave the same outputs. (A meter counts the call that crosses its
limit before it refuses it, so the units used can stand a little above a limit.) It ends with
status 1 if a kind raised, returned something that is not plain JSON, gave a malformed answer,
or differed on the second run.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = next(d for d in (os.path.dirname(HERE), os.path.dirname(os.path.dirname(HERE)))
            if os.path.isfile(os.path.join(d, "rsi6", "kernel", "problem.py")))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)                                     # the package next to this file, wherever it is run from

import numpy as np

from rsi6.kernel.problem import AssignProblem, Meter, PredictProblem, view

BUDGET = {"train": 40.0, "test_c": 2.0, "test_e": 1.0}           # of a registered run
N_TRAIN, N_FRESH = 16, 8                                         # a registered run has up to 16 and 24


class Packing(AssignProblem):
    """Items of given sizes go into boxes of one capacity; there are as many boxes as items.
    Groups: [0] boxes in use (soft); [1] size above capacity (hard)."""

    def __init__(self, rng, meter):
        n = int(rng.integers(10, 15))
        self.sizes, self.room = rng.integers(15, 50, size=n).astype(float), 100.0
        super().__init__(n, n, hard=[False, True], var_attr=self.sizes[:, None], opt_attr=np.full((n, 1), self.room), meter=meter)

    def partial_totals(self, a):
        on = a >= 0
        load = np.bincount(a[on], weights=self.sizes[on], minlength=self.n_opts)
        return np.array([float(np.count_nonzero(load)), float(np.maximum(load - self.room, 0.0).sum())])

    def score(self, a) -> float:
        boxes, over = self.partial_totals(a)
        return 0.0 if over > 0 else float(min(1.0, math.ceil(self.sizes.sum() / self.room) / boxes))


class Sequencing(AssignProblem):
    """Jobs of several steps, each step on one machine for a given time. Position k of an answer names the job whose
    next step is placed then, as early as the sequence allows. Groups: [0] the time the last placed step ends
    (soft); [1] the sum of the ending times (detail). The times are exposed by job and step; the machines are not."""

    def __init__(self, rng, meter):
        jobs, steps = int(rng.integers(3, 6)), int(rng.integers(3, 5))
        self.machine = np.array([rng.permutation(steps) for _ in range(jobs)])
        self.duration = rng.integers(1, 10, size=(jobs, steps)).astype(float)
        super().__init__(jobs * steps, jobs, hard=[False, False], detail=[False, True], ordered=True,
                         capacity=np.full(jobs, steps), occ_attr=(self.duration,), meter=meter)

    def partial_totals(self, a):
        done = np.zeros(self.n_opts, dtype=int)
        job_ready, machine_ready = np.zeros(self.n_opts), np.zeros(self.duration.shape[1])
        end = total = 0.0
        for j in a:
            if j < 0:
                break
            m = self.machine[j, done[j]]
            finish = max(job_ready[j], machine_ready[m]) + self.duration[j, done[j]]
            job_ready[j] = machine_ready[m] = finish
            done[j] += 1
            end, total = max(end, finish), total + finish
        return np.array([end, total])

    def score(self, a) -> float:
        busy = np.bincount(self.machine.ravel(), weights=self.duration.ravel())
        return float(min(1.0, max(self.duration.sum(axis=1).max(), busy.max()) / self.partial_totals(a)[0]))


class Matching(AssignProblem):
    """Every variable takes an option of its own; two variables cost their flow times the distance of their options.
    One group: the cost of the pairs placed (soft)."""

    def __init__(self, rng, meter):
        n = int(rng.integers(7, 10))
        self.flow = rng.integers(0, 10, size=(n, n)).astype(float)
        np.fill_diagonal(self.flow, 0.0)
        points = rng.uniform(0.0, 10.0, size=(n, 2))
        self.far = np.abs(points[:, None, :] - points[None, :, :]).sum(axis=2)
        super().__init__(n, n, hard=[False], capacity=np.ones(n, dtype=np.int64), var_var=(self.flow,), opt_opt=(self.far,),
                         meter=meter)

    def partial_totals(self, a):
        on = np.flatnonzero(a >= 0)
        return np.array([float((self.flow[np.ix_(on, on)] * self.far[np.ix_(a[on], a[on])]).sum())])

    def score(self, a) -> float:
        """The share of the way from the expected cost of a random answer to a bound no answer can beat (the
        largest flows on the shortest distances)."""
        off = ~np.eye(self.n_vars, dtype=bool)
        chance = self.flow.sum() * self.far.sum() / (self.n_vars * (self.n_vars - 1))
        bound = float(np.sort(self.flow[off])[::-1] @ np.sort(self.far[off]))
        return float(min(1.0, max(0.0, (chance - self.partial_totals(a)[0]) / (chance - bound))))


class Selection(AssignProblem):
    """Every item is left (option 0) or taken (option 1); a taken item uses several resources, each with a limit.
    Groups: [0] minus the worth of the taken items (soft); [1] the amount above the limits (hard). The worth and
    the uses of an item are its attributes; the limits are in no exposed array. Every instance has a column for
    each of five resources; an instance with fewer has zeros in the others."""

    def __init__(self, rng, meter):
        n, resources = int(rng.integers(16, 23)), int(rng.choice((2, 3, 5)))
        self.worth = rng.integers(10, 60, size=n).astype(float)
        self.use = rng.integers(5, 40, size=(resources, n)).astype(float)
        self.limit = 0.4 * self.use.sum(axis=1)
        shown = np.zeros((n, 5))
        shown[:, :resources] = self.use.T
        super().__init__(n, 2, hard=[False, True], var_attr=np.column_stack([self.worth, shown]), meter=meter)

    def partial_totals(self, a):
        taken = a == 1
        return np.array([-float(self.worth[taken].sum()), float(np.maximum(self.use[:, taken].sum(axis=1) - self.limit, 0.0).sum())])

    def score(self, a) -> float:
        worth, over = self.partial_totals(a)
        return 0.0 if over > 0 else float(-worth / self.worth.sum())


class Series(PredictProblem):
    """Points of a series with a level, a trend and a period of its own; the queries are its next positions. The
    score is one minus the symmetric percentage error, over 200."""

    def __init__(self, rng, meter, training):
        history, horizon, period = int(rng.integers(36, 73)), int(rng.choice((6, 8, 12))), int(rng.choice((4, 6, 12)))
        t = np.arange(history + horizon, dtype=float)
        y = rng.uniform(10.0, 200.0) * (1.0 + rng.uniform(0.002, 0.015) * t + rng.uniform(0.02, 0.1) * np.sin(2.0 * np.pi * t / period)
                                        + 0.005 * rng.standard_normal(len(t)))
        self.future = y[history:]
        super().__init__(t[:history, None], y[:history], t[history:, None], True, target=self.future if training else None, meter=meter)

    def score(self, answer) -> float:
        error = np.mean(200.0 * np.abs(answer - self.future) / (np.abs(answer) + np.abs(self.future) + 1e-12))
        return float(1.0 - min(error, 200.0) / 200.0)


KINDS = {"packing": Packing, "sequencing": Sequencing, "matching": Matching, "selection": Selection, "series": Series}


def instance(kind: str, seed: int, number: int, meter, training: bool):
    rng = np.random.default_rng([seed, sorted(KINDS).index(kind), number])
    return Series(rng, meter, training) if kind == "series" else KINDS[kind](rng, meter)


def test_limit(P) -> float:
    """As ``rsi6/kernel/run.py`` sets the limit of a fresh instance."""
    if P.kind == "predict":
        return 4.0 * P.construction_units()
    return BUDGET["test_c"] * P.construction_units() + BUDGET["test_e"] * P.n_vars * P.n_vars


def valid(P, answer) -> bool:
    """As the kernel decides whether an answer is scored at all."""
    if not isinstance(answer, np.ndarray):
        return False
    if P.kind == "predict":
        return answer.dtype.kind == "f" and answer.shape == (P.n_queries,) and bool(np.all(np.isfinite(answer)))
    return answer.dtype.kind in "iu" and bool(P.well_formed(answer))


def protocol(cls, version: dict, kind: str, seed: int) -> dict:
    """One run of the kernel's protocol on one made-up kind."""
    learner = cls(dict(version))
    meter = Meter(0.0)
    problems = [instance(kind, seed, i, meter, True) for i in range(N_TRAIN)]
    meter.limit = BUDGET["train"] * sum(P.construction_units() for P in problems)
    started = time.process_time()
    capability, memory, report = learner.acquire([view(P) for P in problems], np.random.default_rng([seed, 0]), None)
    out = {"cpu_acquire": time.process_time() - started, "train": (meter.used, meter.limit), "answers": [], "malformed": 0,
           "capability": json.dumps(capability, sort_keys=True), "report": json.dumps(report, sort_keys=True)}
    json.dumps(memory)
    started = time.process_time()
    for label, cap in (("untrained", None), ("acquired", capability)):
        scores, used, limit = [], 0.0, 0.0
        for i in range(N_FRESH):
            P = instance(kind, seed, N_TRAIN + i, Meter(0.0), False)
            P.meter.limit = test_limit(P)
            answer = learner.apply(cap, view(P), np.random.default_rng([seed, 1, i]))
            ok = valid(P, answer)
            scores.append(P.score(answer) if ok else 0.0)            # a malformed answer scores 0; it is never repaired
            out["malformed"] += not ok
            out["answers"].append(np.array(answer) if ok else None)
            used, limit = used + P.meter.used, limit + P.meter.limit
        out[label], out["units_" + label] = float(np.mean(scores)), (used, limit)
    out["cpu_apply"] = time.process_time() - started
    return out


def same(a: dict, b: dict) -> bool:
    return a["capability"] == b["capability"] and len(a["answers"]) == len(b["answers"]) and all(
        (x is None and y is None) or (x is not None and y is not None and np.array_equal(x, y)) for x, y in zip(a["answers"], b["answers"]))


def fields() -> dict:
    """The version fields a learner is built with."""
    path = os.path.join(ROOT, "incumbent", "version.json")
    if os.path.isfile(path):
        with open(path) as handle:
            return json.load(handle)
    from rsi6.learner import plug                                # in the repository
    return plug.incumbent("d1")


def load(path: str):
    spec = importlib.util.spec_from_file_location("proposal_learner", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.Learner


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("file", help="a module with a class Learner")
    parser.add_argument("--kinds", default=",".join(KINDS), help="of: " + ", ".join(KINDS))
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args(argv)
    kinds = args.kinds.split(",")
    if any(k not in KINDS for k in kinds):
        parser.error("the kinds are " + ", ".join(KINDS))
    cls, version = load(args.file), fields()
    print(f"{args.file}: {N_TRAIN} training and {N_FRESH} fresh made-up instances of each kind, seed {args.seed}; "
          "the scores say nothing about a benchmark")
    bad = 0
    for kind in kinds:
        try:
            first = protocol(cls, version, kind, args.seed)
            again = same(first, protocol(cls, version, kind, args.seed))
        except Exception:                                        # noqa: BLE001
            bad += 1
            print(f"{kind:11s} FAILED\n{traceback.format_exc()}", flush=True)
            continue
        bad += bool(first["malformed"]) or not again
        units = lambda pair: f"{pair[0]:.0f} of {pair[1]:.0f}"
        print(f"{kind:11s} untrained {first['untrained']:.4f}  acquired {first['acquired']:.4f}  gain {first['acquired'] - first['untrained']:+.4f}\n"
              f"{'':11s} units: acquiring {units(first['train'])}; answering untrained {units(first['units_untrained'])}, "
              f"with the capability {units(first['units_acquired'])}\n"
              f"{'':11s} cpu: acquiring {first['cpu_acquire']:.2f} s, answering {first['cpu_apply']:.2f} s; malformed answers "
              f"{first['malformed']} of {2 * N_FRESH}; the same outputs on a second run: {'yes' if again else 'NO'}", flush=True)
    print("ok" if not bad else f"{bad} of {len(kinds)} kinds did not pass")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
