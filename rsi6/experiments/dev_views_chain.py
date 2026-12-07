"""Ideas 1 and 4 of 2026-12-07: views handed down a chain of runs through a wide, a narrow or no channel.
(Development; ``rsi6/results/ideas_20261207/PLAN.md``.)

    python -m rsi6.experiments.dev_views_chain chains --categories quadassign,knapsack,binpacking,jobshop \
        --cycles 2 --replicates 4 --first-seed 792000 --out run_out/chains.json [--workers 4]
    python -m rsi6.experiments.dev_views_chain libraries --chains-file chains.json \
        --categories quadratic,projects,clique --seeds 793001-793008 --out run_out/libraries.json [--workers 4]

**chains.** A chain is a sequence of runs of the view-growing learner (``rsi6/learner/ideas/views.py``)
on the categories in the order given, repeated ``--cycles`` times; each run is handed the memory
the run before it left, through its chain's **channel**:

* ``none``: nothing (every run starts from ``d1``'s way of looking only);
* ``wide``: the whole library the run left (at most ``views.LIBRARY`` views);
* ``narrow``: at most ``NARROW_K`` views of at most ``NARROW_NODES`` operations each, the newest first.

Replicate ``r`` of every channel uses the same seeds (``first_seed + 100 r + i`` for its ``i``-th run),
so the channels can be compared run by run; ``d1`` is measured on the same categories and seeds.

**libraries.** The final library of every chain of a ``chains`` file, the empty library and ``d1``
are measured on the given categories and seeds: a library is handed to a run of the view-growing
learner as its memory. Every run is ``rsi6.kernel.run.measure`` unchanged, the registrations' run
budget, purpose ``development``; nothing is written to a ledger. All runs of one invocation are on
one machine.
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

from rsi6.environments import fresh
from rsi6.experiments.dev_llm_eval import check, seeds_of
from rsi6.kernel import run
from rsi6.learner import plug
from rsi6.learner.ideas import views

HERE = os.path.dirname(os.path.abspath(__file__))
VIEWS_FILE = os.path.join(os.path.dirname(HERE), "learner", "ideas", "views.py")
CHANNELS = ("none", "narrow", "wide")
NARROW_K = 2
NARROW_NODES = 17


def say(*parts) -> None:
    print(time.strftime("%H:%M:%S"), *parts, flush=True)


def through(channel: str, memory: dict) -> dict:
    library = list((memory or {}).get("views", []))
    if channel == "none":
        return {}
    if channel == "wide":
        return {"views": library[:views.LIBRARY]}
    return {"views": [v for v in library if views.size(v) <= NARROW_NODES][:NARROW_K]}


def _one(category: str, version: dict, seed: int, memory: dict | None) -> tuple:
    out = run.measure({"env": category, "version": version, "seed": int(seed), "budget": dict(run.BUDGET),
                       "purpose": "development", "memory": memory, "return_memory": True})
    rec, rep = out["record"], out["record"].get("report") or {}
    return ({"category": category, "seed": int(seed), "acquired": rec["acquired"], "untrained": rec["untrained"],
             "cpu": rec["cpu"]["acquire"] + rec["cpu"]["apply"], "learned": rep.get("learned"),
             "rounds": rep.get("rounds", rep.get("iterations")), "library_in": len((memory or {}).get("views", [])),
             "best": rep.get("best") if rep.get("learned") else None}, out.get("memory") or {})


def _chain(task) -> dict:
    channel, replicate, order, first_seed, version = task
    memory, runs = {}, []
    for i, category in enumerate(order):
        seed = first_seed + 100 * replicate + i
        try:
            result, left = _one(category, version, seed, memory)
            result["error"] = None
        except Exception as error:                               # noqa: BLE001
            result, left = {"category": category, "seed": seed, "acquired": 0.0, "untrained": 0.0, "cpu": 0.0,
                            "learned": None, "rounds": None, "library_in": len(memory.get("views", [])), "best": None,
                            "error": f"{type(error).__name__}: {error}"}, memory
        result["generation"] = i
        result["library_out"] = len(left.get("views", []))
        runs.append(result)
        memory = through(channel, left)
    return {"channel": channel, "replicate": replicate, "runs": runs, "final_library": memory.get("views", [])}


def _d1(task) -> dict:
    category, seed = task
    try:
        result, _ = _one(category, plug.incumbent("d1"), seed, None)
        result["error"] = None
    except Exception as error:                                   # noqa: BLE001
        result = {"category": category, "seed": seed, "acquired": 0.0, "untrained": 0.0, "cpu": 0.0,
                  "error": f"{type(error).__name__}: {error}"}
    return result


def chains(categories, cycles: int, replicates: int, first_seed: int, workers: int, out: str) -> dict:
    version = plug.version("views", VIEWS_FILE)
    order = list(categories) * cycles
    tasks = [(c, r, order, first_seed, version) for r in range(replicates) for c in CHANNELS]
    d1_tasks = sorted({(cat, first_seed + 100 * r + i) for r in range(replicates) for i, cat in enumerate(order)})
    result = {"what": "ideas 1 and 4: chains (development)", "order": order, "replicates": replicates,
              "first_seed": first_seed, "channels": list(CHANNELS), "narrow": {"k": NARROW_K, "nodes": NARROW_NODES},
              "views_sha256": version["source_sha256"], "budget": dict(run.BUDGET),
              "machine": {"python": sys.version.split()[0], "numpy": np.__version__, "cpus": os.cpu_count()}}
    with multiprocessing.get_context("fork").Pool(workers) as pool:
        result["chains"] = []
        for done in pool.imap(_chain, tasks, chunksize=1):
            result["chains"].append(done)
            say(done["channel"], done["replicate"], " ".join(f"{r['acquired']:.3f}" for r in done["runs"]))
        result["d1"] = list(pool.imap(_d1, d1_tasks, chunksize=1))
    write(out, result)
    return result


def _library_run(task) -> dict:
    label, library, category, seed, version = task
    try:
        if label == "d1":
            result, _ = _one(category, plug.incumbent("d1"), seed, None)
        else:
            result, _ = _one(category, version, seed, {"views": library} if library else {})
        result["error"] = None
    except Exception as error:                                   # noqa: BLE001
        result = {"category": category, "seed": seed, "acquired": 0.0, "untrained": 0.0, "cpu": 0.0,
                  "error": f"{type(error).__name__}: {error}"}
    result["label"] = label
    return result


def libraries(chains_file: str, categories, seeds, workers: int, out: str) -> dict:
    version = plug.version("views", VIEWS_FILE)
    data = json.load(open(chains_file))
    labels = [("d1", []), ("empty", [])] + [(f"{c['channel']}-{c['replicate']}", c["final_library"]) for c in data["chains"]]
    tasks = [(label, lib, cat, int(s), version) for cat in categories for s in seeds for label, lib in labels]
    result = {"what": "ideas 1 and 4: the chains' libraries on other kinds (development)", "categories": list(categories),
              "seeds": [int(s) for s in seeds], "labels": [label for label, _ in labels],
              "libraries": {label: lib for label, lib in labels}, "views_sha256": version["source_sha256"],
              "chains_file_sha256": plug.sha256(chains_file), "budget": dict(run.BUDGET),
              "machine": {"python": sys.version.split()[0], "numpy": np.__version__, "cpus": os.cpu_count()}}
    with multiprocessing.get_context("fork").Pool(workers) as pool:
        result["runs"] = list(pool.imap(_library_run, tasks, chunksize=1))
    write(out, result)
    return result


def write(path: str, result: dict) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path + ".part", "w") as handle:
        json.dump(result, handle, indent=1)
    os.replace(path + ".part", path)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("mode", choices=("chains", "libraries"))
    parser.add_argument("--categories", required=True)
    parser.add_argument("--cycles", type=int, default=2)
    parser.add_argument("--replicates", type=int, default=4)
    parser.add_argument("--first-seed", type=int, default=None)
    parser.add_argument("--chains-file", default=None)
    parser.add_argument("--seeds", default=None)
    parser.add_argument("--workers", type=int, default=None)
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    if os.environ.get("OPENBLAS_NUM_THREADS") != "1":
        raise SystemExit("set OPENBLAS_NUM_THREADS=1 before starting, so that CPU-seconds are comparable")
    categories = check(args.categories.split(","))
    plug.install()
    fresh.install()
    workers = args.workers or os.cpu_count() or 1
    if args.mode == "chains":
        if args.first_seed is None:
            raise SystemExit("chains: --first-seed is required")
        chains(categories, args.cycles, args.replicates, args.first_seed, workers, args.out)
    else:
        if not args.chains_file or not args.seeds:
            raise SystemExit("libraries: --chains-file and --seeds are required")
        libraries(args.chains_file, categories, seeds_of(args.seeds), workers, args.out)
    say("written", args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
