"""Probe 1 before design x's plan: generations on the first two sections (library C), read on the third.

Train-A: readable theorems 0..392 (implication, negation, equivalence). Validation: 392..850 (conjunction).
Both inside what will be design x's train part; nothing after index 850 is touched.
"""
import json
import sys
import time

sys.setrecursionlimit(20000)
import numpy as np

from rsi6.experiments.dev_proof_depth import SETMM, pool_text
from rsi6.experiments.dev_proof_w import theorems
from rsi6.kernel.metamath import Database, Rejected
from rsi6.kernel.problem import Meter
from rsi6.learner import design_x as X
from rsi6.learner.design_w import GuidedProver, Model
from rsi6.learner.prover import Library


def run_range(db, lo, hi, model, budget, kind, record):
    lib, events, proved, units, r = Library(), [], [], 0.0, 0
    t0 = time.process_time()
    for label, a, e in theorems(db):
        if e is None:
            continue
        if a.kind == "p":
            if r >= hi:
                break
            if r >= lo:
                meter = Meter(budget)
                if kind == "x":
                    prover = X.XProver(db, lib, model, record=record)
                else:
                    prover = GuidedProver(db, lib, model, record=record)
                proof = prover.prove(label, meter)
                units += meter.used
                ok = False
                if proof is not None:
                    try:
                        ok = db.verify(label, proof)
                    except Rejected:
                        ok = False
                if ok:
                    proved.append(label)
                    if record:
                        if kind == "x":
                            events += [(c, k, label) for (c, k) in prover.events]
                        else:
                            events += prover.events
            r += 1
        lib.add(e)
    return {"proved": proved, "events": events, "units": units, "cpu": time.process_time() - t0}


def main():
    # python probe_x.py {w,x} GENERATIONS TRAIN_BUDGET VALIDATION_BUDGET OUT  (run as: 4 50000 20000)
    kind = sys.argv[1]               # w or x
    gens = int(sys.argv[2])
    budget = float(sys.argv[3])
    vbudget = float(sys.argv[4])
    out = sys.argv[5]
    raw = open(SETMM, "rb").read()
    db = Database.read(pool_text(raw.decode()))
    res = {"kind": kind, "budget": budget, "vbudget": vbudget, "gens": []}
    guide = X.XModel() if kind == "x" else Model(use=())
    vals = {}
    for g in range(1, gens + 1):
        tr = run_range(db, 0, 392, guide, budget, kind, record=True)
        t = time.time()
        if kind == "x":
            start = guide.specs if g > 1 else ()
            made = X.make(tr["events"], start=start, log=lambda s: print(s, flush=True))
            desc = {"specs": ["|".join(s) for s in made.specs], "l2": made.l2}
        else:
            made = Model()
            made.learn(tr["events"])
            desc = {}
        fit_s = time.time() - t
        va = run_range(db, 392, 850, made, vbudget, kind, record=False)
        row = {"gen": g, "train_proved": len(tr["proved"]), "train_units": tr["units"], "train_cpu": round(tr["cpu"], 1),
               "events": len(tr["events"]), "fit_seconds": round(fit_s, 1), "model": desc,
               "val_proved": len(va["proved"]), "val_units": va["units"], "val_cpu": round(va["cpu"], 1),
               "val_labels": va["proved"]}
        res["gens"].append(row)
        print(f"{kind} gen {g}: train {row['train_proved']}/392 ({row['events']} events, {row['train_cpu']} s), "
              f"made in {row['fit_seconds']} s {desc}; validation {row['val_proved']}/458 ({row['val_cpu']} s)", flush=True)
        json.dump(res, open(out, "w"), indent=0)
        guide = made


if __name__ == "__main__":
    main()
