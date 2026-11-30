"""Development in predicate calculus: design x's chain on sections no search had read (2026-11-29, instruction 24).

Design x (``dev_proof_x.py``) unchanged in what it learns and how — its primitives, its model, its improver, its
frozen generations, its bank — moved to the typed language (``rsi6/learner/typed.py``) and to the development
sections of instruction 24 (``pred_sections.py``). The plan is ``rsi6/results/design_p_20261129/PLAN.md``,
committed before the runs.

* **Train part**: Tarski's system S2 (the first development section). A generation goes through it with the model
  it is handed, frozen, by the bank; its library is every statement of the propositional pool (what predicate
  calculus is built on), the axioms and definitions as they come, and what it proved itself. No assertion of the
  kept propositional section is in any library.
* **Test part**: the auxiliary axiom schemes and uniqueness (the other two development sections), one attempt per
  theorem, the library every earlier statement except the kept section's.

    python -m rsi6.experiments.dev_proof_p train --out p-chain.json --proofs p-chain-proofs.json
    python -m rsi6.experiments.dev_proof_p control --out p-control.json
    python -m rsi6.experiments.dev_proof_p test --chain p-chain.json --key M1 --budget 20000 --out t1.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time

from rsi6.experiments.dev_proof_depth import SETMM
from rsi6.experiments.dev_proof_gate import GROWTH, STALL, constructors
from rsi6.experiments.pred_sections import dev_text, ranges
from rsi6.kernel.metamath import Database, Rejected
from rsi6.kernel.problem import Meter
from rsi6.learner.design_x import XModel, make
from rsi6.learner.prover import Library
from rsi6.learner.typed import TypedXProver, entry

ALLOWANCE = 100000.0
FIRST = 50000.0


def typed_theorems(db, lo, hi):
    """(label, assertion, entry or None) of every assertion about truth with index in [lo, hi)."""
    for label in db.order[lo:hi]:
        a = db.assertions[label]
        if a.typecode == "|-":
            yield label, a, entry(db, label)


def base_library(db, r) -> Library:
    """Every assertion about truth before the kept section (the pool), as statements."""
    lib = Library()
    for label, a, e in typed_theorems(db, 0, r["kept"][0]):
        if e is not None:
            lib.add(e)
    return lib


def earlier(lib: Library, index: int) -> Library:
    """The library as it would be at ``index`` (what ``Library.add`` would build, sorted once)."""
    out = Library()
    for e in lib.entries.values():
        if e.index < index:
            out.entries[e.label] = e
            (out.by_head.setdefault(e.head, []) if e.head is not None else out.anyhead).append(e)
            if not e.hyps:
                out.closed.append(e)
    for lst in list(out.by_head.values()) + [out.anyhead]:
        lst.sort(key=lambda x: (len(x.hyps), -x.index))
    out.closed.sort(key=lambda x: x.index)
    return out


class Attempts:
    def __init__(self, db, model, record: bool):
        self.db, self.model, self.record = db, model, record
        self.rejected, self.proofs, self.events, self.refused = [], {}, [], 0

    def __call__(self, label, units, library):
        meter = Meter(units)
        prover = TypedXProver(self.db, library, self.model, record=self.record)
        proof = prover.prove(label, meter)
        self.refused += prover.rejected
        ok = False
        if proof is not None:
            try:
                ok = self.db.verify(label, proof)
            except Rejected as e:
                self.rejected.append({"label": label, "reason": str(e)})
        bits = None
        if ok:
            self.proofs[label] = list(proof)
            bits = round(prover.bits, 3)
            if self.record:
                self.events.extend((c, k, label) for c, k in prover.events)
        return ok, meter.used, bits


def bank(db, r, model, allowance: float, first: float) -> tuple:
    """Arm D's way to spend with design w's choice of the retry, over the train part, with a frozen ``model``."""
    attempt = Attempts(db, model, record=True)
    idx = db.assertions
    lo, hi = r["dev"][0], r["section_starts"][1]
    lib = base_library(db, r)
    entries, rows, syms = {}, {}, {}
    budget = {"bank": 0.0, "spent": 0.0, "allowance": 0.0}
    proved_with, unproved_with, frontier = {}, {}, {}
    retries, consec, t0, c0 = [], 0, time.time(), time.process_time()

    def go(label, units, library):
        ok, used, bits = attempt(label, units, library)
        budget["bank"] -= used
        budget["spent"] += used
        return ok, used, bits

    def mark_proved(label, how, bits):
        rows[label].update({"proved": True, "how": how, "bits": bits})
        lib.add(entries[label])
        frontier.pop(label, None)
        for s in syms[label]:
            proved_with[s] = proved_with.get(s, 0) + 1
            unproved_with.get(s, set()).discard(label)

    def priority(label):
        return max((len(unproved_with.get(s, ())) / (proved_with.get(s, 0) + 1.0) for s in syms[label]), default=0.0)

    for label, a, e in typed_theorems(db, lo, hi):
        if e is None:
            continue
        if a.kind == "a":
            lib.add(e)
            continue
        entries[label] = e
        syms[label] = constructors(e.concl, set())
        for h in e.hyps:
            constructors(h, syms[label])
        rows[label] = {"label": label, "proved": False, "first_units": None, "retries": []}
        budget["allowance"] += allowance
        budget["bank"] += allowance
        ok, used, bits = go(label, first, lib)
        rows[label]["first_units"] = used
        if ok:
            mark_proved(label, "first", bits)
            consec = 0
            continue
        frontier[label] = first
        for s in syms[label]:
            unproved_with.setdefault(s, set()).add(label)
        consec += 1
        if consec < STALL or not frontier:
            continue
        covered = [f for f in frontier if GROWTH * frontier[f] <= budget["bank"]]
        if not covered:
            continue
        pick = max(covered, key=lambda f: (priority(f), -idx[f].index))
        units = GROWTH * frontier[pick]
        ok, used, bits = go(pick, units, earlier(lib, idx[pick].index))
        frontier[pick] = units if not ok else frontier.get(pick, units)
        rows[pick]["retries"].append({"units": units, "used": used, "proved": ok, "at": label})
        retries.append({"label": pick, "units": units, "used": used, "proved": ok, "at": label})
        if not ok:
            continue
        mark_proved(pick, "retry", bits)
        consec = 0
        for g in sorted((f for f in frontier if idx[f].index > idx[pick].index), key=lambda f: idx[f].index):
            if budget["bank"] < first:
                break
            ok, used, bits = go(g, first, earlier(lib, idx[g].index))
            rows[g]["retries"].append({"units": first, "used": used, "proved": ok, "at": label, "catch_up": True})
            if ok:
                mark_proved(g, "catch-up", bits)
    assert budget["spent"] <= budget["allowance"] + 1e-6, "spent more than the allowance"
    order = [l for l in db.order if l in rows]
    rec = {"allowance_per_theorem": allowance, "first": first, "stall": STALL, "growth": GROWTH,
           "theorems": len(order), "proved": sum(1 for l in order if rows[l]["proved"]),
           "allowance_total": budget["allowance"], "spent_total": budget["spent"], "bank_left": budget["bank"],
           "seconds": round(time.time() - t0, 1), "cpu_seconds": round(time.process_time() - c0, 1),
           "rejected": attempt.rejected, "kernel_refusals_before_acceptance": attempt.refused,
           "events": len(attempt.events), "retries": retries, "rows": [rows[l] for l in order]}
    return rec, attempt.events, attempt.proofs


def run_test(db, r, model, budget: float) -> dict:
    attempt = Attempts(db, model, record=False)
    t_lo, t_hi = r["section_starts"][1], r["dev"][1]
    lib = base_library(db, r)
    rows, t0, c0 = [], time.time(), time.process_time()
    for label, a, e in typed_theorems(db, r["dev"][0], t_hi):
        if e is None:
            continue
        if a.kind == "p" and a.index >= t_lo:
            ok, used, bits = attempt(label, budget, lib)
            rows.append({"label": label, "proved": ok, "units": used, "bits": bits})
        lib.add(e)
    return {"budget": budget, "of": len(rows), "proved": sum(1 for x in rows if x["proved"]),
            "units": sum(x["units"] for x in rows), "rejected": attempt.rejected,
            "kernel_refusals_before_acceptance": attempt.refused,
            "seconds": round(time.time() - t0, 1), "cpu_seconds": round(time.process_time() - c0, 1), "rows": rows}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("train", "control", "test"))
    ap.add_argument("--generations", type=int, default=3)
    ap.add_argument("--times", type=float, default=3.0)
    ap.add_argument("--budget", type=float, default=20000)
    ap.add_argument("--chain", default=None)
    ap.add_argument("--key", default="none", help="test: M1, M2, ..., Q, or none")
    ap.add_argument("--out", required=True)
    ap.add_argument("--proofs", default=None)
    args = ap.parse_args()
    sys.setrecursionlimit(20000)
    raw = open(SETMM, "rb").read()
    text = raw.decode()
    r = ranges(text)
    db = Database.read(dev_text(text))
    for path in (args.out, args.proofs):
        if path and os.path.dirname(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
    out = {"stage": args.stage, "design": "x in predicate calculus", "set.mm sha256": hashlib.sha256(raw).hexdigest(),
           "ranges": r}
    log = lambda s: print(s, flush=True)
    if args.stage in ("train", "control"):
        out["generations"], proofs = {}, {}
        plan = ([(f"M{g}", ALLOWANCE) for g in range(1, args.generations + 1)] if args.stage == "train"
                else [("Q", ALLOWANCE * args.times)])
        guide = XModel()
        for key, allowance in plan:
            rec, events, pr = bank(db, r, guide, allowance, FIRST)
            t = time.time()
            made = make(events, start=guide.specs, log=log)
            rec["improver_seconds"] = round(time.time() - t, 1)
            rec["model_state"] = made.state()
            out["generations"][key] = rec
            proofs[key] = pr
            log(f"{key}: {rec['proved']} of {rec['theorems']}; {rec['spent_total']:.0f} units, {rec['cpu_seconds']} CPU s; "
                f"{rec['events']} events; model with {len(made.specs)} observers, l2 {made.l2}")
            json.dump(out, open(args.out, "w"), indent=0)
            if args.proofs:
                json.dump({"set.mm sha256": out["set.mm sha256"], "proofs": proofs}, open(args.proofs, "w"), indent=0)
            guide = XModel.from_state(made.state())
    else:
        model = XModel() if args.key == "none" else XModel.from_state(
            json.load(open(args.chain))["generations"][args.key]["model_state"])
        out["key"] = args.key
        out.update(run_test(db, r, model, args.budget))
        log(f"test with {args.key} at {args.budget:.0f}: {out['proved']} of {out['of']}, {out['units']:.0f} units, "
            f"{out['cpu_seconds']} CPU s")
        json.dump(out, open(args.out, "w"), indent=0)


if __name__ == "__main__":
    main()
