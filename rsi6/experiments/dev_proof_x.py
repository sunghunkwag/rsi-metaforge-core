"""Development: design x, generations that each reach further into the train part (2026-11-29).

The two halves of the hypothesis of the README, asked in development of design x
(``rsi6/learner/design_x.py``). Why this shape, what was looked at before it was fixed, and the
rules that read it are in ``rsi6/results/design_x_20261129/PLAN.md``, committed before the runs.

**Train part**: the first three sections of the pool (implication and negation, equivalence,
conjunction: every theorem before the section "Logical disjunction"). **Test part**: the rest of the
pool (disjunction onward). No model is made from the test part.

A *generation* goes through the train part with the model it is handed, frozen, by arm D's way to
spend as design w changed it (``dev_proof_w.py``, ``bank``): every theorem brings 200,000 units, a
first attempt has 100,000, the rest goes to a bank for retries; its library is the axioms and what
it proved itself. So how far a generation gets into the train part (past the gate of ``impbi`` and
``biimp``, and past what follows) depends on the model it was handed. The model it hands on is
made by design x's improver from its own accepted proofs and nothing else, starting from the
observers of the model it was handed.

* generation 1 searches with nothing learned; ``M1`` is made from its proofs.
* generation 2 searches with ``M1``; ``M2`` from its proofs. Generation 3 likewise.
* the control ``Q``: generation 1 with three times the allowance (the train budget of the three
  generations together), the same first attempt; ``MQ`` from its proofs.

A *test* runs a frozen model over the test part, one attempt per theorem, with the library of arm C
(the axioms and every earlier theorem of the database, statements only).

    python -m rsi6.experiments.dev_proof_x train --out chain.json --proofs chain-proofs.json
    python -m rsi6.experiments.dev_proof_x control --out control.json
    python -m rsi6.experiments.dev_proof_x test --chain chain.json --key M1 --budget 20000 --out t1.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time

from rsi6.experiments.dev_proof_depth import SETMM, pool_text
from rsi6.experiments.dev_proof_gate import ALLOWANCE, FIRST, GROWTH, STALL, constructors, earlier
from rsi6.experiments.dev_proof_w import theorems
from rsi6.kernel.metamath import Database, Rejected
from rsi6.kernel.problem import Meter
from rsi6.learner.design_x import XModel, XProver, make
from rsi6.learner.prover import Library, Prover

TEST_FROM = "\n  Logical disjunction\n"
SECTIONS = (("implication and negation", 0, 202), ("logical equivalence", 202, 392), ("conjunction", 392, 850))


def split(text: str) -> int:
    """How many assertions of the pool come before the test part."""
    k = text.find(TEST_FROM)
    if k < 0:
        raise RuntimeError("the start of the test part is not where the plan says it is")
    return len(Database.read(text[:text.rfind("$(", 0, k)]).order)


class Attempts:
    """One attempt at one theorem with a frozen model, checked by the kernel; the events of an accepted proof are
    kept for the improver when ``record``."""

    def __init__(self, db, model, record: bool):
        self.db, self.model, self.record = db, model, record
        self.rejected, self.proofs, self.events = [], {}, []

    def __call__(self, label: str, units: float, library: Library):
        meter = Meter(units)
        prover = (Prover(self.db, library) if self.model is None
                  else XProver(self.db, library, self.model, record=self.record))
        proof = prover.prove(label, meter)
        ok = False
        if proof is not None:
            try:
                ok = self.db.verify(label, proof)
            except Rejected as e:
                self.rejected.append({"label": label, "reason": str(e)})
        lemmas, bits = [], None
        if ok:
            self.proofs[label] = list(proof)
            idx = self.db.assertions
            lemmas = sorted({s for s in proof if s in idx and idx[s].kind == "p"})
            if self.model is not None:
                bits = round(prover.bits, 3)
                if self.record:
                    self.events.extend((c, k, label) for c, k in prover.events)
        return ok, meter.used, lemmas, bits


def bank(db, cut: int, model, allowance: float, first: float) -> tuple:
    """Arm D's way to spend with design w's choice of the retry, over the train part, with a frozen ``model``."""
    attempt = Attempts(db, model, record=True)
    idx = db.assertions
    lib = Library()
    entries, rows, syms = {}, {}, {}
    budget = {"bank": 0.0, "spent": 0.0, "allowance": 0.0}
    proved_with, unproved_with, frontier = {}, {}, {}
    retries, consec, t0, c0 = [], 0, time.time(), time.process_time()

    def go(label, units, library):
        ok, used, lemmas, bits = attempt(label, units, library)
        budget["bank"] -= used
        budget["spent"] += used
        return ok, used, lemmas, bits

    def mark_proved(label, how, lemmas, bits):
        rows[label].update({"proved": True, "how": how, "lemmas": lemmas, "bits": bits})
        lib.add(entries[label])
        frontier.pop(label, None)
        for s in syms[label]:
            proved_with[s] = proved_with.get(s, 0) + 1
            unproved_with.get(s, set()).discard(label)

    def priority(label):
        return max((len(unproved_with.get(s, ())) / (proved_with.get(s, 0) + 1.0) for s in syms[label]), default=0.0)

    for label, a, e in theorems(db):
        if a.index >= cut:
            break
        if e is None:
            if a.kind == "p":
                rows[label] = {"label": label, "readable": False}
            continue
        if a.kind == "a":
            lib.add(e)
            continue
        entries[label] = e
        syms[label] = constructors(e.concl, set())
        for h in e.hyps:
            constructors(h, syms[label])
        rows[label] = {"label": label, "readable": True, "proved": False, "first_units": None, "retries": []}
        budget["allowance"] += allowance
        budget["bank"] += allowance
        ok, used, lemmas, bits = go(label, first, lib)
        rows[label]["first_units"] = used
        if ok:
            mark_proved(label, "first", lemmas, bits)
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
        ok, used, lemmas, bits = go(pick, units, earlier(lib, idx[pick].index))
        frontier[pick] = units if not ok else frontier.get(pick, units)
        rows[pick]["retries"].append({"units": units, "used": used, "proved": ok, "at": label})
        retries.append({"label": pick, "units": units, "used": used, "proved": ok, "at": label,
                        "priority": round(priority(pick), 3)})
        if not ok:
            continue
        mark_proved(pick, "retry", lemmas, bits)
        consec = 0
        for g in sorted((f for f in frontier if idx[f].index > idx[pick].index), key=lambda f: idx[f].index):
            if budget["bank"] < first:
                break
            ok, used, lemmas, bits = go(g, first, earlier(lib, idx[g].index))
            rows[g]["retries"].append({"units": first, "used": used, "proved": ok, "at": label, "catch_up": True})
            if ok:
                mark_proved(g, "catch-up", lemmas, bits)
    assert budget["spent"] <= budget["allowance"] + 1e-6, "spent more than the allowance"
    readable = [rows[l] for l in db.order if l in rows and rows[l].get("readable")]
    per = {name: sum(1 for r in readable[lo:hi] if r.get("proved")) for name, lo, hi in SECTIONS}
    rec = {"allowance_per_theorem": allowance, "first": first, "stall": STALL, "growth": GROWTH,
           "theorems": len(readable), "proved": sum(1 for r in readable if r.get("proved")), "per_section": per,
           "impbi": rows.get("impbi", {}).get("proved", False), "biimp": rows.get("biimp", {}).get("proved", False),
           "allowance_total": budget["allowance"], "spent_total": budget["spent"], "bank_left": budget["bank"],
           "seconds": round(time.time() - t0, 1), "cpu_seconds": round(time.process_time() - c0, 1),
           "rejected": attempt.rejected, "events": len(attempt.events), "retries": retries,
           "rows": [rows[l] for l in db.order if l in rows]}
    return rec, attempt.events, attempt.proofs


def run_test(db, cut: int, model, budget: float) -> dict:
    attempt = Attempts(db, model, record=False)
    lib, rows, t0, c0 = Library(), [], time.time(), time.process_time()
    for label, a, e in theorems(db):
        if e is None:
            continue
        if a.kind == "p" and a.index >= cut:
            ok, used, _, bits = attempt(label, budget, lib)
            rows.append({"label": label, "proved": ok, "units": used, "bits": bits})
        lib.add(e)
    return {"budget": budget, "of": len(rows), "proved": sum(1 for r in rows if r["proved"]),
            "units": sum(r["units"] for r in rows), "rejected": attempt.rejected,
            "seconds": round(time.time() - t0, 1), "cpu_seconds": round(time.process_time() - c0, 1), "rows": rows}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("train", "control", "test"))
    ap.add_argument("--generations", type=int, default=3)
    ap.add_argument("--times", type=float, default=3.0, help="control: the allowance of so many generations")
    ap.add_argument("--budget", type=float, default=20000, help="test: units per theorem")
    ap.add_argument("--chain", default=None, help="test: a file written by train or control")
    ap.add_argument("--key", default="none", help="test: M1, M2, ..., Q; none: nothing learned; depth: the prover unchanged")
    ap.add_argument("--out", required=True)
    ap.add_argument("--proofs", default=None, help="train, control: also write every accepted proof")
    args = ap.parse_args()
    sys.setrecursionlimit(20000)
    raw = open(SETMM, "rb").read()
    text = pool_text(raw.decode())
    db = Database.read(text)
    cut = split(text)
    for path in (args.out, args.proofs):
        if path and os.path.dirname(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
    out = {"stage": args.stage, "set.mm sha256": hashlib.sha256(raw).hexdigest(), "test_from": TEST_FROM.strip(),
           "train_assertions": cut}
    log = lambda s: print(s, flush=True)
    if args.stage in ("train", "control"):
        out["generations"], proofs = {}, {}
        plan = ([(f"M{g}", ALLOWANCE) for g in range(1, args.generations + 1)] if args.stage == "train"
                else [("Q", ALLOWANCE * args.times)])
        guide = XModel()
        for key, allowance in plan:
            rec, events, pr = bank(db, cut, guide, allowance, FIRST)
            t = time.time()
            made = make(events, start=guide.specs, log=log)
            rec["improver_seconds"] = round(time.time() - t, 1)
            rec["model_state"] = made.state()
            out["generations"][key] = rec
            proofs[key] = pr
            log(f"{key}: {rec['proved']} of {rec['theorems']} {rec['per_section']}, impbi {rec['impbi']}, biimp "
                f"{rec['biimp']}; {rec['spent_total']:.0f} units, {rec['cpu_seconds']} CPU s; {rec['events']} events; "
                f"model with {len(made.specs)} observers, l2 {made.l2}")
            json.dump(out, open(args.out, "w"), indent=0)
            if args.proofs:
                json.dump({"set.mm sha256": out["set.mm sha256"], "proofs": proofs}, open(args.proofs, "w"), indent=0)
            guide = made
    else:
        if args.key == "depth":
            model = None
        elif args.key == "none":
            model = XModel()
        else:
            model = XModel.from_state(json.load(open(args.chain))["generations"][args.key]["model_state"])
        out.update({"key": args.key})
        out.update(run_test(db, cut, model, args.budget))
        log(f"test with {args.key} at {args.budget:.0f}: {out['proved']} of {out['of']}, {out['units']:.0f} units, "
            f"{out['seconds']} s ({out['cpu_seconds']} CPU)")
        json.dump(out, open(args.out, "w"), indent=0)


if __name__ == "__main__":
    main()
