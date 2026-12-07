"""Process L, development: learners measured side by side on categories that are free for development.

    python -m rsi6.experiments.dev_llm_eval --learners d1,<name>,... --categories a,b,c --seeds 12101-12108 \
        --out run_out/x.json [--workers N] [--block 4] [--timeout SECONDS]

A learner is ``d0`` or ``d1`` (process d's generation 0 and its adopted generation 1), the name of
a module in ``rsi6/learner/proposed``, or ``name=file`` for a module that is kept elsewhere
(``rsi6/learner/plug.py``). Every run is ``rsi6.kernel.run.measure`` unchanged, with the run
budget of the registrations and the purpose ``development``. Nothing is written to any ledger
and none is read.

Only the thirteen categories that are free for development are measured. A category outside
them is refused before anything is loaded, and so is one whose role in ``registry/roles.json``
is ``reserve`` or ``target``, whatever the list here says.

Each category has a process of its own; ``--workers`` of them run at a time (by default one per
category, at most one per processor). Inside it the seeds are taken in blocks of ``--block``, and
in every block each learner in turn measures the block's seeds, so the learners alternate on one
machine as the versions of ``gate_d`` do and their CPU-seconds can be compared. Every run is
measured in a process forked for it: what a learner's module does to the interpreter (NumPy's
error settings, attributes of modules it imported) ends with its run and reaches no other.

A run that does not end with a record does not stop the others. If the learner raises (an
unhandled ``BudgetExhausted`` included), returns something that is not the contract's (no triple,
a capability or a report that is not plain JSON), takes longer than ``--timeout`` seconds or ends
its process, the run is kept with ``error`` set and ``untrained``, ``acquired`` and ``gain`` 0.
(An answer that is not well formed is not such a case: the kernel scores it 0 and goes on.) Its
``cpu`` is then the CPU of the whole failed call, or the time waited for it. A category whose
environment cannot be loaded or measured at all leaves an error run for each of its runs, and
the command then ends with status 1.

The file named by ``--out`` is written again after every category that finishes:

    {"budget", "categories", "seeds", "learners": {name: {"version_digest", "source_sha256"}},
     "runs": [{"learner", "category", "seed", "untrained", "acquired", "gain", "fresh_ids",
               "fresh_untrained", "fresh_acquired", "units", "cpu", "error"}]}

``runs`` holds the categories in the order they were named and, inside a category, the runs in
the order they were measured. ``units`` is the record's, with ``test_limit`` beside it: the sum
of the limits of the fresh instances, which is the same for the untrained and the acquired pass.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing
import multiprocessing.connection
import os
import sys
import time

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np

from rsi6 import environments
from rsi6.environments import fresh
from rsi6.kernel import roles, run
from rsi6.kernel.environment import split
from rsi6.kernel.problem import Meter
from rsi6.learner import designs, plug

FREE = ("binpacking", "jobshop", "forecasting", "quadassign", "pmedian", "knapsack", "regression", "setcover",
        "partitioning", "tardiness", "quadratic", "projects", "clique")
TRAIN = ("binpacking", "jobshop", "quadassign", "knapsack", "forecasting")      # the kinds a proposer is shown
CLOSED = ("reserve", "target")
BUDGET = {"train": 40.0, "test_c": 2.0, "test_e": 1.0, "n_train": 16, "n_fresh": 24}    # the run budget of the registrations
FIELDS = ("untrained", "acquired", "gain", "fresh_ids", "fresh_untrained", "fresh_acquired", "units", "cpu")


def say(*parts) -> None:
    print(time.strftime("%H:%M:%S"), *parts, flush=True)


def check(categories) -> list:
    """The categories, if every one of them may be used in development. Nothing is loaded here."""
    names = list(categories)
    if not names or len(set(names)) != len(names):
        raise SystemExit("name each category once, and at least one")
    for name in names:
        if name not in FREE:
            raise SystemExit(f"{name!r} is not one of the categories that are free for development")
        try:
            role = roles.role_of(name)
        except KeyError:
            raise SystemExit(f"{name!r} has no role in the registry")
        if role in CLOSED:
            raise SystemExit(f"{name!r} has the role {role!r}: reserves and targets are not touched")
    return names


def seeds_of(text: str) -> list:
    """``12101-12108``, ``12101,12105`` or both mixed."""
    out = []
    try:
        for part in text.split(","):
            low, _, high = part.partition("-")
            out += list(range(int(low), int(high or low) + 1))
    except ValueError:
        raise SystemExit(f"{text!r}: seeds are whole numbers and ranges of them")
    if not out or len(set(out)) != len(out):
        raise SystemExit("name each seed once, and at least one")
    return out


def learners_of(text: str) -> list:
    """``(name, version)`` of each learner named: ``d0``, ``d1``, a proposed module, or ``name=file``."""
    out = []
    for part in text.split(","):
        name, _, path = part.partition("=")
        try:
            out.append((name, plug.incumbent(name) if name in plug.INCUMBENTS and not path else plug.version(name, path or None)))
        except ValueError as error:
            raise SystemExit(str(error))
    if not out or len({name for name, _ in out}) != len(out):
        raise SystemExit("name each learner once, and at least one")
    return out


def source_of(version: dict) -> str:
    """The hash of the file that holds the learner's class."""
    return version.get("source_sha256") or plug.sha256(plug.module_file("rsi6.learner.learner"))


# ---- processes ------------------------------------------------------------------------------------
def _send(connection, fn, args) -> None:
    try:
        connection.send((True, fn(*args)))
    except KeyboardInterrupt:
        raise
    except BaseException as error:                               # noqa: BLE001  (a learner may raise anything)
        connection.send((False, f"{type(error).__name__}: {error}"))


def _start(fn, *args):
    """``fn(*args)`` in a forked process; ``(process, connection)``."""
    context = multiprocessing.get_context("fork")
    receive, send = context.Pipe(duplex=False)
    process = context.Process(target=_send, args=(send, fn, args))
    process.start()
    send.close()
    return process, receive


def _result(process, connection, timeout=None) -> tuple:
    """``(True, value)``, or ``(False, why)`` when the call raised, sent nothing in time, or its process ended."""
    try:
        out = connection.recv() if connection.poll(timeout) else (False, f"Timeout: no result within {timeout:g} seconds")
    except (EOFError, OSError):
        process.join()
        out = (False, f"ProcessEnded: the process of the call ended without a result (exit code {process.exitcode})")
    if process.is_alive() and not out[0]:
        process.kill()
    process.join()
    connection.close()
    return out


def _measure(job: dict) -> dict:
    """One run by the kernel; the fields of its record that are kept."""
    started = time.process_time()
    try:
        record = run.measure(job)["record"]
        json.dumps(record)                                       # a capability and a report are plain JSON
        return dict({k: record[k] for k in FIELDS}, error=None)
    except KeyboardInterrupt:
        raise
    except BaseException as error:                               # noqa: BLE001
        return {"error": f"{type(error).__name__}: {error}", "cpu": {"acquire": round(time.process_time() - started, 3), "apply": 0.0}}


def _failed(fresh_ids: list, why: str, cpu: float) -> dict:
    zeros = [0.0] * len(fresh_ids)
    return {"untrained": 0.0, "acquired": 0.0, "gain": 0.0, "fresh_ids": list(fresh_ids), "fresh_untrained": zeros,
            "fresh_acquired": list(zeros), "units": None, "cpu": {"acquire": round(float(cpu), 3), "apply": 0.0}, "error": why}


def order(learners, seeds, block: int) -> list:
    """``(learner, version, seed)`` in the order of measurement: blocks of seeds, every learner in each block."""
    return [(name, version, seed) for k in range(0, len(seeds), block) for name, version in learners for seed in seeds[k:k + block]]


def category_runs(category: str, learners, seeds, block: int, budget: dict, timeout=None) -> list:
    """Every run of one category, in the order of measurement. Runs in the category's own process."""
    env = environments.load(category)
    if env.category != category or roles.role_of(env.category) in CLOSED:
        raise RuntimeError(f"the environment loaded for {category!r} is of the category {env.category!r}")
    fresh_ids = list(split(env, budget["n_train"], budget["n_fresh"])[1])
    # the limit of a fresh instance depends on its size only, so one sum serves every run
    test_limit = float(sum(run._test_limit(env.problem(i, Meter(0.0), 0, False)[0], budget) for i in fresh_ids))
    runs = []
    for name, version, seed in order(learners, seeds, block):
        job = {"env": category, "version": version, "seed": int(seed), "budget": dict(budget), "purpose": "development"}
        started = time.time()
        ok, out = _result(*_start(_measure, job), timeout=timeout)
        if not ok:                                               # no record came back at all
            out = {"error": out, "cpu": {"acquire": time.time() - started, "apply": 0.0}}
        if out["error"] is not None:
            out = _failed(fresh_ids, out["error"], out["cpu"]["acquire"])
        else:
            out["units"] = dict(out["units"], test_limit=test_limit)
        runs.append(dict({"learner": name, "category": category, "seed": int(seed)}, **out))
    return runs


def write(path: str, result: dict) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path + ".part", "w") as handle:
        json.dump(result, handle, indent=1)
    os.replace(path + ".part", path)


def evaluate(learners, categories, seeds, out: str, workers: int | None = None, block: int = 4, budget: dict | None = None,
             timeout=None) -> dict:
    """Measure the learners on the categories and write the result to ``out`` after every category. Returns it,
    with the categories that could not be measured at all under ``failed`` (not written)."""
    categories, seeds, budget = check(categories), [int(s) for s in seeds], dict(budget or BUDGET)
    if os.environ.get("OPENBLAS_NUM_THREADS") != "1":            # the kernel's own rule for runs that are compared by CPU
        raise RuntimeError("set OPENBLAS_NUM_THREADS=1 before starting, so that CPU-seconds are comparable")
    plug.install()
    fresh.install()                                              # the four categories that are not in the registry on disk
    result = {"budget": budget, "categories": categories, "seeds": seeds,
              "learners": {name: {"version_digest": designs.digest(version), "source_sha256": source_of(version)}
                           for name, version in learners}, "runs": []}
    workers = max(1, int(workers or min(len(categories), os.cpu_count() or 1)))
    waiting, running, done, failed = list(categories), {}, {}, []
    while waiting or running:
        while waiting and len(running) < workers:
            name = waiting.pop(0)
            running[name] = _start(category_runs, name, learners, seeds, block, budget, timeout)
        ready = multiprocessing.connection.wait([connection for _, connection in running.values()])
        for name in [n for n, (_, connection) in running.items() if connection in ready]:
            ok, runs = _result(*running.pop(name))
            if not ok:                                           # the environment, not a learner: every run of it is lost
                failed.append(name)
                say(f"{name}: not measured: {runs}")
                lost = _failed([], f"category not measured: {runs}", 0.0)
                runs = [dict({"learner": learner, "category": name, "seed": seed}, **lost) for learner, _, seed in order(learners, seeds, block)]
            done[name] = runs
            result["runs"] = [r for c in categories for r in done.get(c, [])]
            write(out, result)
            for learner, _ in learners:
                mine = [r for r in runs if r["learner"] == learner]
                mean = lambda field: float(np.mean([r[field] for r in mine]))
                say(f"{name}: {learner}: untrained {mean('untrained'):.4f} acquired {mean('acquired'):.4f} gain {mean('gain'):+.4f}",
                    f"cpu {sum(r['cpu']['acquire'] + r['cpu']['apply'] for r in mine):.1f}s",
                    f"errors {sum(r['error'] is not None for r in mine)} of {len(mine)}")
    return dict(result, failed=failed)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--learners", required=True, help="d0, d1, names of proposed modules, or name=file; separated by commas")
    parser.add_argument("--categories", required=True, help="categories free for development, separated by commas")
    parser.add_argument("--seeds", required=True, help="a range (12101-12108), a list (12101,12105), or both")
    parser.add_argument("--out", required=True)
    parser.add_argument("--workers", type=int, default=None, help="categories measured at a time")
    parser.add_argument("--block", type=int, default=4, help="seeds a learner measures before the next learner's turn")
    parser.add_argument("--timeout", type=float, default=None, help="seconds one run may take before it is kept as an error")
    args = parser.parse_args(argv)
    if args.block < 1 or (args.timeout is not None and args.timeout <= 0):
        raise SystemExit("--block is at least 1 and --timeout is positive")
    categories = check(args.categories.split(","))               # before any learner or environment is touched
    result = evaluate(learners_of(args.learners), categories, seeds_of(args.seeds), args.out, args.workers, args.block,
                      timeout=args.timeout)
    say(f"{len(result['runs'])} runs written to {args.out}")
    return 1 if result["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
