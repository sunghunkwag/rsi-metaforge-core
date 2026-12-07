"""Idea 3, the loop: does a self-model that is corrected by its own verifications pick better changes
of the learner than the same self-model left as it was? (Development; study of 2026-12-07.)

    python -m rsi6.experiments.dev_selfsim_loop --categories binpacking,jobshop,knapsack,quadassign \
        --generations 3 --seeds 8 --final-seeds 8 --first-seed 780000 --out run_out/loop.json [--workers 4]

Three arms search, side by side, for changes of the version ``d1`` (the first design as process d
adopted it), one category at a time, with the same seeds:

* **A, the self-model that learns from its own checks.** Its model starts as ``S0`` (fitted on the
  two single-field scans, ``rsi6/selfsim/fit.py``, both parts: gain and CPU). After every generation
  both parts are fitted again on the scans and on every change A has measured itself, A's rows
  weighted ``OWN_WEIGHT`` times a scan row of as many seeds, and a correction per category is fitted
  to what is left of A's own measurements there (penalty ``LOCAL_PENALTY``).
* **B, the same self-model, frozen.** ``S0`` throughout; what B measures is recorded and never used.
* **C, no self-model.** A change is scored by the mean change it has been measured to make on the
  category (the scan of ``d1``, then C's own measurements) and by the CPU ratio measured with it; a
  combination C has not measured is scored by the sum of the scores of its parts (CPU ratios
  multiplied).

Every arm considers only changes it expects to take at most ``learner_ss.CPU_LIMIT`` times the
CPU-seconds of ``d1`` (A and B by the model's CPU part, C by its measurements).

In every generation each arm forms its candidates (every single-field change of ``d1`` that can act
on an assignment run; in generation 2 also pairs of its eight best singles, in generation 3 also
triples made of its four best pairs and its singles), takes the best-scored one as its **pick** and
the best-scored one it has not measured yet as its **probe**, and both are measured on the
generation's seeds together with ``d1`` itself. The realized change of a pick is measured on seeds
no arm had seen when it chose it. After the last generation each arm's final pick on each category
is measured once more on seeds used by nothing else (the **final** stage).

Every run is ``rsi6.kernel.run.measure`` unchanged, the registrations' run budget, purpose
``development``, in a process forked for it; nothing is written to a ledger. The categories must be
free for development and in the assignment form. All runs of one invocation are measured on one
machine, so their CPU-seconds can be compared.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing
import os
import sys
import time

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np

from rsi6.experiments.dev_llm_eval import FREE, check
from rsi6.kernel import run
from rsi6.learner import designs, plug
from rsi6.learner import version as versions
from rsi6.selfsim import fit, learner_ss
from rsi6.selfsim import model as smodel

ARMS = ("A", "B", "C")
TOP_PAIRS = 8
TOP_TRIPLES = 4


def say(*parts) -> None:
    print(time.strftime("%H:%M:%S"), *parts, flush=True)


def version_of(change: dict) -> dict:
    return versions.validate(dict(plug.incumbent("d1"), **change))


def key_of(change: dict) -> str:
    return json.dumps(change, sort_keys=True)


# ---- runs -------------------------------------------------------------------------------------------
def _measure(task) -> dict:
    category, change, seed = task
    started = time.process_time()
    try:
        record = run.measure({"env": category, "version": version_of(change), "seed": int(seed),
                              "budget": dict(run.BUDGET), "purpose": "development"})["record"]
        report = record.get("report") or {}
        return {"category": category, "change": change, "seed": int(seed), "acquired": record["acquired"],
                "untrained": record["untrained"], "cpu": record["cpu"]["acquire"] + record["cpu"]["apply"],
                "iterations": report.get("iterations"), "learned": report.get("learned"), "error": None}
    except Exception as error:                                   # noqa: BLE001
        return {"category": category, "change": change, "seed": int(seed), "acquired": 0.0, "untrained": 0.0,
                "cpu": time.process_time() - started, "iterations": None, "learned": None,
                "error": f"{type(error).__name__}: {error}"}


class Runs:
    """Measured runs by (category, change, seed); a run asked for twice is measured once."""

    def __init__(self, workers: int):
        self.workers, self.done = workers, {}

    def get(self, tasks) -> list:
        todo, seen = [], set()
        for c, change, s in tasks:
            k = (c, key_of(change), int(s))
            if k not in self.done and k not in seen:
                seen.add(k)
                todo.append((c, change, int(s)))
        if todo:
            with multiprocessing.get_context("fork").Pool(self.workers) as pool:
                for out in pool.imap(_measure, todo, chunksize=1):
                    self.done[(out["category"], key_of(out["change"]), out["seed"])] = out
        return [self.done[(c, key_of(change), int(s))] for c, change, s in tasks]


def paired_change(runs: Runs, category: str, change: dict, seeds) -> dict:
    """Mean of acquired(change) - acquired(d1) over the seeds, with the per-seed differences."""
    base = runs.get([(category, {}, s) for s in seeds])
    other = runs.get([(category, change, s) for s in seeds])
    diffs = [o["acquired"] - b["acquired"] for o, b in zip(other, base)]
    return {"change": float(np.mean(diffs)), "diffs": diffs, "n": len(diffs),
            "cpu_ratio": float(sum(o["cpu"] for o in other) / max(sum(b["cpu"] for b in base), 1e-9)),
            "errors": sum(o["error"] is not None for o in other) + sum(b["error"] is not None for b in base)}


# ---- the arms -----------------------------------------------------------------------------------------
OWN_WEIGHT = 4.0           # A's own measurements count this many times a scan row of the same number of seeds
LOCAL_PENALTY = 20.0       # the penalty of A's per-category correction (residuals of its own measurements)


class Arm:
    def __init__(self, name: str, shapes: dict, scan_rows: list, s0: smodel.SelfModel):
        self.name, self.shapes = name, shapes
        self.scan_rows = scan_rows                                   # rows of S0's fit
        self.model = s0
        self.local = {c: None for c in shapes}                      # A: per-category corrections
        self.measured = {c: {} for c in shapes}                     # category -> change key -> [paired results]
        self.sims = {c: {} for c in shapes}
        self.base = plug.incumbent("d1")
        # C's table starts from the scan of d1: the mean change and the CPU ratio of each single change
        self.table = {c: {} for c in shapes}
        for r in scan_rows:
            if r["scan"] == "d1" and r["category"] in shapes:
                change = {r["field"]: json.loads(r["value"])}
                self.table[r["category"]][key_of(change)] = (r["change"], r["n"], float(np.exp(r["cpu"])))

    def score(self, category: str, change: dict) -> tuple:
        """``(gain, CPU ratio)`` the arm expects of a change on a category."""
        if self.name in ("A", "B"):
            return learner_ss.predict(self.model, self.base, change, self.shapes[category], self.sims[category],
                                      self.local[category])
        own = self.table[category].get(key_of(change))
        if own is not None:
            return own[0], own[2]
        if len(change) > 1:                                          # C adds up its parts (CPU ratios multiply)
            parts = [self.score(category, {k: v}) for k, v in change.items()]
            return float(sum(g for g, _ in parts)), float(np.prod([r for _, r in parts]))
        return 0.0, 1.0

    def candidates(self, category: str, generation: int) -> list:
        """``(gain, cpu, change)`` within the CPU limit, best first: singles; pairs of the eight best from
        generation 2; triples of the four best pairs and the eight best singles from generation 3."""
        def ok(items):
            return [(g, r, c) for g, r, c in items if r <= learner_ss.CPU_LIMIT]

        def order(items):
            return sorted(items, key=lambda x: (-x[0], key_of(x[2])))

        singles = order(ok([(*self.score(category, c), c) for c in learner_ss.singles(self.base)]))
        out = list(singles)
        if generation >= 2:
            best = [c for _, _, c in singles[:TOP_PAIRS]]
            pairs = order(ok([(*self.score(category, p), p) for p in
                              [dict(a, **b) for i, a in enumerate(best) for b in best[i + 1:] if not set(a) & set(b)]]))
            out += pairs
            if generation >= 3:
                triples = {}
                for _, _, p in pairs[:TOP_TRIPLES]:
                    for s1 in best:
                        if not set(s1) & set(p):
                            t = dict(p, **s1)
                            triples[key_of(t)] = t
                out += ok([(*self.score(category, t), t) for t in triples.values()])
        return order(out)

    def choose(self, category: str, generation: int) -> tuple:
        ranked = self.candidates(category, generation)
        pick = ranked[0]
        probe = next((x for x in ranked[1:] if key_of(x[2]) not in self.measured[category]), ranked[1])
        return pick, probe

    def learn(self, category: str, change: dict, result: dict) -> None:
        self.measured[category].setdefault(key_of(change), []).append(result)
        if self.name == "C":
            old = self.table[category].get(key_of(change))
            n_old, m_old, r_old = (old[1], old[0], old[2]) if old else (0, 0.0, 1.0)
            n = n_old + result["n"]
            ratio = float(np.exp((np.log(r_old) * n_old + np.log(max(result["cpu_ratio"], 1e-9)) * result["n"]) / n))
            self.table[category][key_of(change)] = ((m_old * n_old + result["change"] * result["n"]) / n, n, ratio)

    def own_rows(self) -> list:
        out = []
        for category, by in self.measured.items():
            for key, results in by.items():
                v = version_of(json.loads(key))
                for res in results:
                    out.append({"category": category, "n": res["n"], "change": res["change"],
                                "cpu": float(np.log(max(res["cpu_ratio"], 1e-9))),
                                "features": smodel.features(self.base, v, self.shapes[category], self.sims[category], learner_ss.DRAWS),
                                "cpu_features": smodel.cpu_features(self.base, v, self.shapes[category], self.sims[category],
                                                                    learner_ss.DRAWS), "own": True})
        return out

    def refit(self) -> None:
        """A only: both parts again on the scans and A's own measurements (weighted ``OWN_WEIGHT``), then a
        correction per category fitted to what is left of A's own measurements there."""
        if self.name != "A":
            return
        own = self.own_rows()
        self.model = fit.fit(self.scan_rows + own, weight_of=lambda r: r["n"] * (OWN_WEIGHT if r.get("own") else 1.0))
        for category in self.shapes:
            mine = [r for r in own if r["category"] == category]
            if not mine:
                continue
            residual = [r["change"] - self.model.effect.predict_one(r["features"]) for r in mine]
            self.local[category] = smodel.Model(penalty_mechanism=LOCAL_PENALTY, penalty_setting=LOCAL_PENALTY).fit(
                [r["features"] for r in mine], residual, [r["n"] for r in mine])


# ---- the loop -----------------------------------------------------------------------------------------
def loop(categories, generations: int, n_seeds: int, final_seeds: int, first_seed: int, workers: int, out: str,
         shapes_path: str | None = None) -> dict:
    shapes_all = json.load(open(shapes_path or fit.SHAPES))
    shapes = {c: [tuple(s) for s in shapes_all[c]] for c in categories}
    scan_rows = fit.table(shapes_all)
    s0 = learner_ss.load(learner_ss.SelfSimulating.MODEL, learner_ss.SelfSimulating.EXPECTED)
    again = fit.fit(scan_rows)                                        # the committed S0 is the fit of these rows
    if not (again.effect.names == s0.effect.names and np.allclose(again.effect.coef, s0.effect.coef) and np.allclose(again.cpu.coef, s0.cpu.coef)):
        raise RuntimeError("rsi6/selfsim/s0.json is not the fit of the scans' rows")
    arms = {name: Arm(name, shapes, scan_rows, s0) for name in ARMS}
    runs = Runs(workers)
    result = {"what": "idea 3, the loop (development)", "categories": list(categories), "generations": generations,
              "seeds_per_generation": n_seeds, "final_seeds": final_seeds, "first_seed": first_seed,
              "budget": dict(run.BUDGET), "s0_sha256": smodel.sha256_of(s0.to_json()),
              "machine": {"python": sys.version.split()[0], "numpy": np.__version__, "cpus": os.cpu_count()},
              "stages": [], "models_A": [s0.to_json()]}

    def write():
        with open(out + ".part", "w") as handle:
            json.dump(result, handle, indent=1)
        os.replace(out + ".part", out)

    for g in range(1, generations + 2):
        final = g == generations + 1
        seeds = list(range(first_seed + (9000 if final else 1000 * g), first_seed + (9000 if final else 1000 * g) + (final_seeds if final else n_seeds)))
        stage = {"stage": "final" if final else f"generation {g}", "seeds": seeds, "arms": {}}
        plans = {}
        for name, arm in arms.items():
            for c in categories:
                if final:
                    plans[(name, c)] = {"pick": arm.candidates(c, generations)[0], "probe": None}
                else:
                    pick, probe = arm.choose(c, g)
                    plans[(name, c)] = {"pick": pick, "probe": probe}
        tasks = [(c, {}, s) for c in categories for s in seeds]
        for (name, c), plan in plans.items():
            for role in ("pick", "probe"):
                if plan[role] is not None:
                    tasks += [(c, plan[role][2], s) for s in seeds]
        say(stage["stage"], f"{len(tasks)} runs asked for")
        runs.get(tasks)
        for (name, c), plan in plans.items():
            entry = {}
            for role in ("pick", "probe"):
                if plan[role] is None:
                    continue
                score, cpu, change = plan[role]
                measured = paired_change(runs, c, change, seeds)
                entry[role] = {"change": change, "score": float(score), "expected_cpu": float(cpu),
                               "realized": measured["change"], "diffs": measured["diffs"],
                               "cpu_ratio": measured["cpu_ratio"], "errors": measured["errors"]}
                if not final:
                    arms[name].learn(c, change, measured)
            stage["arms"].setdefault(name, {})[c] = entry
            say(stage["stage"], name, c, json.dumps(entry["pick"]["change"]), f"score {entry['pick']['score']:+.4f}",
                f"realized {entry['pick']['realized']:+.4f}")
        stage["base"] = {c: [runs.done[(c, key_of({}), s)] for s in seeds] for c in categories}
        result["stages"].append(stage)
        if not final:
            for arm in arms.values():
                arm.refit()
            result["models_A"].append(arms["A"].model.to_json())
            result.setdefault("local_A", []).append({c: (m.to_json() if m is not None else None) for c, m in arms["A"].local.items()})
        write()
    result["runs"] = list(runs.done.values())
    write()
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--categories", required=True)
    parser.add_argument("--generations", type=int, default=3)
    parser.add_argument("--seeds", type=int, default=8)
    parser.add_argument("--final-seeds", type=int, default=8)
    parser.add_argument("--first-seed", type=int, required=True)
    parser.add_argument("--workers", type=int, default=None)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    categories = check(args.categories.split(","))
    shapes = json.load(open(fit.SHAPES))
    for c in categories:
        if c not in shapes or c not in FREE:
            raise SystemExit(f"{c!r}: not a category of the scans in the assignment form")
    if os.environ.get("OPENBLAS_NUM_THREADS") != "1":
        raise SystemExit("set OPENBLAS_NUM_THREADS=1 before starting, so that CPU-seconds are comparable")
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    loop(categories, args.generations, args.seeds, args.final_seeds, args.first_seed,
         args.workers or os.cpu_count() or 1, args.out)
    say("written", args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
