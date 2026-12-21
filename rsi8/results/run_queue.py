#!/usr/bin/env python3
"""The commands of the registered test of RSI-8 (``rsi8/PLAN.md``), as they are run.

    python rsi8/results/run_queue.py WORKDIR CHECKOUT

``CHECKOUT`` is a checkout of the repository at the commit that fixed the plan; ``WORKDIR`` receives
every output under ``rsi8_registered/``. Every job is one process with one thread; two run at a
time; a job whose outputs exist is skipped. Logs: ``WORKDIR/logs8/``.
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

WORK, CHECKOUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
WORKERS, G = 2, 6
S = range(1, 7)
R, LOOPS = "rsi8_registered", "rsi8_registered/loops"
RSI7 = str(CHECKOUT / "rsi7/results/registered/loops_designed/loop_rec_seed1.json")
ART = str(CHECKOUT / "rsi7/results/registered/artifacts.json")
jobs = []


def job(name, argv, outputs, after=()):
    jobs.append({"name": name, "argv": argv, "outputs": outputs, "after": list(after)})


def loop(arm, s):
    return f"{LOOPS}/loop_{arm.replace(':', '-')}_seed{s}.json"


for s in S:
    job(f"loops_{s}", ["-m", "rsi8.experiments.run_loops", "--out", LOOPS, "--seeds", str(s), "--arms", "rec", "tern",
                       "fix_init", "hand:sepcma", "--generations", str(G)],
        [loop(a, s) for a in ("rec", "tern", "fix_init", "hand:sepcma")])
all_loops = [f"loops_{s}" for s in S]

m0 = f"m0={loop('rec', 1)}:0"
rec = [f"rec{s}={loop('rec', s)}:{G}" for s in S]
tern = [f"tern{s}={loop('tern', s)}:{G}" for s in S]
mids = [f"rec{s}g{g}={loop('rec', s)}:{g}" for s in S for g in (2, 4)]
others = [f"fix{s}={loop('fix_init', s)}:{G}" for s in S] + [f"hnd{s}={loop('hand:sepcma', s)}:{G}" for s in S]
L1 = ["-m", "rsi8.experiments.swap", "l1", "--pool", "sealed", "--episodes", "400", "--key", "1"]
job("swap_l1_a", L1 + ["--out", f"{R}/swap_l1_a.json", "--improvers", m0, *rec, *mids, "--hand", "sepcma"],
    [f"{R}/swap_l1_a.json", f"{R}/swap_l1_a.npz"], after=all_loops)
job("swap_l1_b", L1 + ["--out", f"{R}/swap_l1_b.json", "--improvers", *tern, *others],
    [f"{R}/swap_l1_b.json", f"{R}/swap_l1_b.npz"], after=all_loops)
for seed in range(1, 7):
    job(f"swap_l2_{seed}", ["-m", "rsi8.experiments.swap", "l2", "--pool", "sealed", "--episodes", "150", "--key", "1",
                            "--seeds", str(seed), "--out", f"{R}/swap_l2_{seed}.json", "--searchers", m0, *rec,
                            "--hand", "sepcma", "--artifact", f"rsi7={RSI7}:8"],
        [f"{R}/swap_l2_{seed}.json", f"{R}/swap_l2_{seed}.npz"], after=all_loops)
for seed in (1, 2):
    job(f"full_{seed}", ["-m", "rsi7.experiments.improver_test", "--out", f"{R}/full_{seed}.json", "--artifacts", ART,
                         "--improvers", m0, *rec, *tern, "--hand", "sepcma", "--objective", "sealed", "--seeds", str(seed),
                         "--products", f"{R}/products"],
        [f"{R}/full_{seed}.json"], after=all_loops)
P = f"{R}/products/designed.1"
rules = [f"p_m0={P}.m0.json:1", f"p_sepcma={P}.hand-sepcma.json:1"] + [f"p_rec{s}={P}.rec{s}.json:1" for s in S] \
    + [f"p_tern{s}={P}.tern{s}.json:1" for s in S]
for k in (0, 1):
    job(f"panel_{k}", ["-m", "rsi7.experiments.heldout", "--out", f"{R}/panel_{k}.json", "--panel", "sealed", "--instances", "8",
                       "--analytic", "60", "--instances-key", "85", "--part", str(k), "--parts", "2", "--rules", *rules,
                       "--hand", "sepcma", "snes", "hill", "openai"],
        [f"{R}/panel_{k}.json"], after=["full_1"])


def main() -> int:
    logs = WORK / "logs8"
    logs.mkdir(parents=True, exist_ok=True)
    (WORK / R).mkdir(exist_ok=True)
    env = dict(os.environ, RSI7_THREADS="1", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1",
               PYTHONPATH=str(CHECKOUT))
    subprocess.run([sys.executable, "-c", "import rsi7.engine"], cwd=WORK, env=env, check=True)

    def note(text):
        line = f"{time.strftime('%H:%M:%S')} {text}"
        with open(logs / "queue.log", "a") as fh:
            fh.write(line + "\n")
        print(line, flush=True)

    def done(j):
        return all((WORK / o).exists() for o in j["outputs"])

    state = {j["name"]: ("done" if done(j) else "waiting") for j in jobs}
    running = {}
    while True:
        for name, (proc, fh, t0) in list(running.items()):
            rc = proc.poll()
            if rc is None:
                continue
            fh.close()
            del running[name]
            j = next(x for x in jobs if x["name"] == name)
            state[name] = "done" if rc == 0 and done(j) else "failed"
            note(f"{name}: {state[name]} (exit {rc}, {time.time() - t0:.0f} s)")
        for j in jobs:
            if len(running) >= WORKERS:
                break
            if state[j["name"]] != "waiting":
                continue
            if any(state[a] == "failed" for a in j["after"]):
                state[j["name"]] = "failed"
                note(f"{j['name']}: not run, a job it waits for failed")
                continue
            if not all(state[a] == "done" for a in j["after"]):
                continue
            fh = open(logs / f"{j['name']}.log", "a")
            running[j["name"]] = (subprocess.Popen([sys.executable, *j["argv"]], cwd=WORK, stdout=fh,
                                                   stderr=subprocess.STDOUT, env=env), fh, time.time())
            state[j["name"]] = "running"
            note(f"{j['name']}: started")
        if not running and not any(v == "waiting" for v in state.values()):
            break
        time.sleep(2.0)
    failed = [n for n, v in state.items() if v == "failed"]
    note("queue finished" + (f"; failed: {failed}" if failed else ""))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
