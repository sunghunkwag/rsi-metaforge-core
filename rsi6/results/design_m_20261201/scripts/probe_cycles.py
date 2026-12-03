"""Probe (development, the train part of design p only): the same search, model and improver in short cycles.

A cycle is one pass over the train theorems not yet proved, in order, each with ``b`` units, the model frozen, the
library what design p's generations have (the pool's statements, the axioms as they come, what the chain proved
itself, kept from cycle to cycle). After a cycle that proved something the model is made again from every proof so
far and ``b`` goes back to its start; after a cycle that proved nothing ``b`` doubles.

    PYTHONPATH=. python rsi6/results/design_m_20261201/scripts/probe_cycles.py <b0> <units to spend> <out.json>
"""
import json
import sys
import time

from rsi6.experiments import dev_proof_p as P
from rsi6.experiments.dev_proof_depth import SETMM
from rsi6.experiments.pred_sections import dev_text, ranges
from rsi6.kernel.metamath import Database
from rsi6.learner.design_x import XModel, make

sys.setrecursionlimit(20000)
b0, limit, out_path = float(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
text = open(SETMM, "rb").read().decode()
r = ranges(text)
db = Database.read(dev_text(text))
lo, hi = r["dev"][0], r["section_starts"][1]
theorems = [(l, a, e) for l, a, e in P.typed_theorems(db, lo, hi) if e is not None]
n = sum(1 for _, a, _ in theorems if a.kind == "p")
proved, events, model, b, spent, cycles, t0 = {}, [], XModel(), b0, 0.0, [], time.process_time()
while spent < limit:
    lib, attempt, new, used_here = P.base_library(db, r), P.Attempts(db, model, record=True), [], 0.0
    for label, a, e in theorems:
        if a.kind == "a" or label in proved:
            lib.add(e)
            continue
        ok, used, bits = attempt(label, b, lib)
        used_here += used
        if ok:
            proved[label] = {"cycle": len(cycles), "units": used, "b": b}
            lib.add(e)
            new.append(label)
    spent += used_here
    events += attempt.events
    row = {"cycle": len(cycles), "b": b, "new": len(new), "proved": len(proved), "units": used_here, "spent": spent,
           "events": len(events), "refused": attempt.refused, "cpu": round(time.process_time() - t0, 1)}
    if new:
        t = time.time()
        model = XModel.from_state(make(events).state())
        row.update(observers=len(model.specs), l2=model.l2, improver_seconds=round(time.time() - t, 1))
        b = b0
    else:
        b *= 2
    cycles.append(row)
    print(json.dumps(row), flush=True)
    json.dump({"b0": b0, "theorems": n, "cycles": cycles, "proved": proved, "model_state": model.state()},
              open(out_path, "w"), indent=0)
