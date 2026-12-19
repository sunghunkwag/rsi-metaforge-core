#!/usr/bin/env python3
"""The commands of 2026-12-19, as they were run: the registered test's panel and improver test
(``rsi7/PLAN.md``, step 3), S1 (``rsi7/PLAN_S1.md``) and S2 (``rsi7/PLAN_S2.md``).

    python rsi7/results/run_queue.py WORKDIR CHECKOUTS

``WORKDIR`` holds ``rsi7_registered/loops_designed`` and ``rsi7_registered/loops_blank`` (the 36 loop
records; copies are in ``rsi7/results/registered/``) and receives every output. ``CHECKOUTS`` holds
one checkout of the repository per protocol, each at the commit that fixed its code:

    rsi7-frozen      e8a0e0b   the registered test
    rsi7-frozen-s1   c0074da   S1
    rsi7-frozen-s2   09f9638   S2

Every job is one process with one thread; two run at a time; a job whose outputs exist is skipped,
so the script can be started again after an interruption. Each job's output goes to
``WORKDIR/logs/<job>.log`` and one line per job to ``WORKDIR/logs/queue.log`` (the copies committed
here are ``queue_log.txt`` and ``<protocol>/logs/<job>.txt``; their times are UTC).
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

WORK = Path(sys.argv[1]).resolve()
SRC = Path(sys.argv[2]).resolve()
CHECKOUT = {"registered": SRC / "rsi7-frozen", "s1": SRC / "rsi7-frozen-s1", "s2": SRC / "rsi7-frozen-s2"}
WORKERS = 2
S, T = range(1, 7), range(7, 13)
HAND = ["--hand", "sepcma", "snes", "hill", "openai"]
PANEL = ["--panel", "sealed", "--instances", "8", "--analytic", "60"]
D, B = "rsi7_registered/loops_designed", "rsi7_registered/loops_blank"
ART = "rsi7_registered/artifacts.json"

jobs = []          # name, protocol, argv after "python", outputs, names of the jobs it waits for


def job(name, protocol, argv, outputs, after=()):
    jobs.append({"name": name, "protocol": protocol, "argv": argv, "outputs": outputs, "after": list(after)})


# ---- the registered test, step 3 -------------------------------------------------------------
job("artifacts", "registered",
    ["-c", "import json; from rsi7 import engine as E; "
           f"json.dump({{'designed': E.theta_init(0).tolist(), 'blank': E.theta_blank(1001).tolist()}}, open('{ART}', 'w'))"],
    [ART])
rules = [f"d_start={D}/loop_rec_seed1.json:0"]
for s in S:
    rules += [f"d{s}_rec={D}/loop_rec_seed{s}.json:8", f"d{s}_fix={D}/loop_fix_init_seed{s}.json:8",
              f"d{s}_hand={D}/loop_hand-sepcma_seed{s}.json:8",
              f"b{s}_start={B}/loop_rec_seed{s}.json:0", f"b{s}_rec={B}/loop_rec_seed{s}.json:8",
              f"b{s}_fix={B}/loop_fix_init_seed{s}.json:8", f"b{s}_hand={B}/loop_hand-sepcma_seed{s}.json:8"]
for k in (0, 2, 1, 3):
    out = f"rsi7_registered/panel_{k}.json"
    job(f"panel_{k}", "registered", ["-m", "rsi7.experiments.heldout", "--out", out, *PANEL, "--part", str(k), "--parts", "4",
                                     "--rules", *rules, *HAND], [out])
job("improver_designed", "registered",
    ["-m", "rsi7.experiments.improver_test", "--out", "rsi7_registered/improver_designed.json", "--artifacts", ART,
     "--improvers", f"start={D}/loop_rec_seed1.json:0", *[f"final{s}={D}/loop_rec_seed{s}.json:8" for s in S],
     "--hand", "sepcma", "--objective", "sealed", "--seeds", "1", "2"],
    ["rsi7_registered/improver_designed.json"], after=["artifacts"])
job("improver_blank", "registered",
    ["-m", "rsi7.experiments.improver_test", "--out", "rsi7_registered/improver_blank.json", "--artifacts", ART,
     "--improvers", *[f"start{s}={B}/loop_rec_seed{s}.json:0" for s in S], *[f"final{s}={B}/loop_rec_seed{s}.json:8" for s in S],
     "--hand", "sepcma", "--objective", "sealed", "--seeds", "1", "2"],
    ["rsi7_registered/improver_blank.json"], after=["artifacts"])

# ---- S2: blank rules of loop seeds 7 to 12, the second chance in both arms ---------------------
L2 = "rsi7_s2/loops_blank"
for tag, seeds in (("a", (7, 8, 9)), ("b", (10, 11, 12))):
    job(f"s2_loops_{tag}", "s2",
        ["-m", "rsi7.experiments.run_loops", "--out", L2, "--seeds", *map(str, seeds), "--start", "blank",
         "--arms", "rec", "fix_init", "--generations", "8", "--elite", "4"],
        [f"{L2}/loop_{arm}_seed{s}.json" for s in seeds for arm in ("rec", "fix_init")])

# ---- S1: six more generations from the designed-start rec rules, same frame and extended frame -
src = [f"{100 + s}={D}/loop_rec_seed{s}.json:8" for s in S]
job("s1_base", "s1", ["-m", "rsi7.experiments.continue_loops", "--out", "rsi7_s1", "--generations", "6", "--from", *src],
    [f"rsi7_s1/loop_base_seed{100 + s}.json" for s in S])
job("s1_ext", "s1", ["-m", "rsi7.experiments.continue_loops", "--out", "rsi7_s1", "--generations", "6", "--extend", "--from", *src],
    [f"rsi7_s1/loop_ext_seed{100 + s}.json" for s in S])

# ---- S2: panel and improver test ---------------------------------------------------------------
rules2 = []
for s in T:
    rules2 += [f"b{s}_start={L2}/loop_rec_seed{s}.json:0", f"b{s}_rec={L2}/loop_rec_seed{s}.json:8",
               f"b{s}_fix={L2}/loop_fix_init_seed{s}.json:8"]
for k in (0, 1):
    out = f"rsi7_s2/panel_{k}.json"
    job(f"s2_panel_{k}", "s2", ["-m", "rsi7.experiments.heldout", "--out", out, *PANEL, "--part", str(k), "--parts", "2",
                                "--rules", *rules2, *HAND], [out], after=["s2_loops_a", "s2_loops_b"])
job("s2_improver", "s2",
    ["-m", "rsi7.experiments.improver_test", "--out", "rsi7_s2/improver_blank.json", "--artifacts", ART,
     "--improvers", *[f"start{s}={L2}/loop_rec_seed{s}.json:0" for s in T], *[f"final{s}={L2}/loop_rec_seed{s}.json:8" for s in T],
     "--hand", "sepcma", "--objective", "sealed", "--seeds", "1", "2", "--elite", "4"],
    ["rsi7_s2/improver_blank.json"], after=["artifacts", "s2_loops_a", "s2_loops_b"])

# ---- S1: panel ---------------------------------------------------------------------------------
rules1 = []
for s in S:
    b, e = f"rsi7_s1/loop_base_seed{100 + s}.json", f"rsi7_s1/loop_ext_seed{100 + s}.json"
    rules1 += [f"base{s}={b}:6", f"ext{s}={e}:6", f"carry{s}={e}:0", f"src{s}={b}:0"]
for k in (0, 1):
    out = f"rsi7_s1/panel_{k}.json"
    job(f"s1_panel_{k}", "s1", ["-m", "rsi7.experiments.heldout", "--out", out, *PANEL, "--part", str(k), "--parts", "2",
                                "--rules", *rules1, *HAND], [out], after=["s1_base", "s1_ext"])


def main() -> int:
    logs = WORK / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    for d in ("rsi7_registered", "rsi7_s1", "rsi7_s2"):
        (WORK / d).mkdir(exist_ok=True)
    env = dict(os.environ, RSI7_THREADS="1", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
    for name, path in CHECKOUT.items():       # compile each checkout's core once, one after another
        subprocess.run([sys.executable, "-c", "import rsi7.engine"], cwd=WORK, env=dict(env, PYTHONPATH=str(path)), check=True)

    def note(text):
        line = f"{time.strftime('%H:%M:%S')} {text}"
        with open(logs / "queue.log", "a") as fh:
            fh.write(line + "\n")
        print(line, flush=True)

    def done(j):
        return all((WORK / o).exists() for o in j["outputs"])

    state = {j["name"]: ("done" if done(j) else "waiting") for j in jobs}
    for j in jobs:
        if state[j["name"]] == "done":
            note(f"{j['name']}: outputs exist, skipped")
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
            proc = subprocess.Popen([sys.executable, *j["argv"]], cwd=WORK, stdout=fh, stderr=subprocess.STDOUT,
                                    env=dict(env, PYTHONPATH=str(CHECKOUT[j["protocol"]])))
            running[j["name"]] = (proc, fh, time.time())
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
