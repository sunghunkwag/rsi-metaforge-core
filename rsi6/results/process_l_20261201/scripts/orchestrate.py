"""Process L, the steps between a proposer and a hosted runner (kept as they were run).

    python rsi6/results/process_l_20261201/scripts/orchestrate.py submit <generation> <round> <proposer> [<proposer> ...]
    python rsi6/results/process_l_20261201/scripts/orchestrate.py feedback <generation> <round> <eval.json> <proposer> [...]

``submit`` takes each proposer's ``proposal/learner.py`` as it stands in its folder, stores it under ``proposals/``
with its hash, runs the automatic audit, copies what passes to ``rsi6/learner/proposed/<name>.py`` and writes the
hosted plan that measures the incumbent and every passing submission on the train kinds. ``feedback`` writes, from
that measurement, what each proposer is sent.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
HERE = os.path.join(ROOT, "rsi6", "results", "process_l_20261201")
FOLDERS = "/home/claude/proposers"
TRAIN = "binpacking,jobshop,quadassign,knapsack,forecasting"
SEEDS = "12101-12108"


def name(generation, proposer, rnd):
    return f"g{generation}{proposer}_s{rnd}"


def submit(generation, rnd, proposers, incumbent="d1"):
    passed, report = [], {}
    for p in proposers:
        src = os.path.join(FOLDERS, f"g{generation}", p, "proposal", "learner.py")
        keep = os.path.join(HERE, "proposals", f"g{generation}", p)
        os.makedirs(keep, exist_ok=True)
        if not os.path.exists(src):
            report[p] = "no proposal/learner.py"
            continue
        raw = open(src, "rb").read()
        shutil.copyfile(src, os.path.join(keep, f"s{rnd}_learner.py"))
        audit = subprocess.run([sys.executable, "-m", "rsi6.experiments.llm_audit", src], capture_output=True, text=True, cwd=ROOT)
        verdict = json.loads(audit.stdout)
        json.dump(verdict, open(os.path.join(keep, f"s{rnd}_audit.json"), "w"), indent=1)
        report[p] = {"sha256": hashlib.sha256(raw).hexdigest(), "lines": raw.count(b"\n"), "audit_ok": verdict["ok"],
                     "violations": verdict["violations"][:5]}
        if verdict["ok"]:
            shutil.copyfile(src, os.path.join(ROOT, "rsi6", "learner", "proposed", name(generation, p, rnd) + ".py"))
            passed.append(name(generation, p, rnd))
    plan = {"what": f"Process L (rsi6/results/process_l_20261201/PLAN.md), generation {generation}, submission {rnd}: the incumbent "
                    f"and the submissions that passed the automatic audit, on the five train kinds, seeds {SEEDS}, the registered "
                    "budget, in alternating blocks on one runner. Development; nothing is written to the ledger; no reserve or "
                    "sealed target is touched.",
            "tests": ["rsi6.tests.test_llm_harness"], "fetch": TRAIN.split(","),
            "jobs": [{"id": "train", "module": "rsi6.experiments.dev_llm_eval",
                      "args": ["--learners", ",".join([incumbent] + passed), "--categories", TRAIN, "--seeds", SEEDS,
                               "--out", f"run_out/train_g{generation}_s{rnd}.json", "--timeout", "1800"]}]}
    json.dump(plan, open(os.path.join(ROOT, "rsi6", "runs", f"llm-g{generation}-s{rnd}.json"), "w"), indent=1)
    print(json.dumps({"passed": passed, "report": report}, indent=1))


def feedback(generation, rnd, record, proposers, incumbent="d1"):
    for p in proposers:
        keep = os.path.join(HERE, "proposals", f"g{generation}", p)
        out = os.path.join(keep, f"s{rnd}_feedback.md")
        done = subprocess.run([sys.executable, "-m", "rsi6.experiments.read_llm_gate", "--eval", record, "--incumbent", incumbent,
                               "--nominee", name(generation, p, rnd), "--categories", TRAIN, "--feedback", out,
                               "--out", os.path.join(keep, f"s{rnd}_train_reading.json")], capture_output=True, text=True, cwd=ROOT)
        if done.returncode != 0:
            print(p, "no reading:", done.stderr[-300:])
            continue
        shutil.copyfile(out, os.path.join(FOLDERS, f"g{generation}", p, f"feedback_s{rnd}.md"))
        r = json.load(open(os.path.join(keep, f"s{rnd}_train_reading.json")))
        print(p, json.dumps(r, indent=None)[:900])


if __name__ == "__main__":
    if sys.argv[1] == "submit":
        submit(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:])
    else:
        feedback(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5:])
