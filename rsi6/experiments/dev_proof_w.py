"""Development: design w in the proof form (2026-11-29).

The search of the proof form with a model of its own proofs (``rsi6/learner/design_w.py``): what it
learns, how it is bounded, and what it is compared with are in
``rsi6/results/design_w_20261129/DESIGN.md``; the rules that read a run are in ``PLAN.md`` beside
it, committed before the runs they read.

Two ways to spend, each with three searches:

* ``single``: one attempt per theorem with the whole allowance, the theorems in the database's
  order, the library the axioms and what the run proved itself. This is arm B of the depth
  measurement (``dev_proof_depth.py``) with the search replaced.
* ``bank``: arm D's rule (``dev_proof_gate.py``) with its choice of the retry changed. Every
  theorem brings the same allowance, is tried once with half of it and leaves the rest in a bank;
  after ten first attempts in a row have failed, one failed theorem is tried again with four
  times its last units; a retry that proves a theorem is followed by one more attempt of the
  failures after it. Arm D retried the failure whose constructs are most blocked and, among
  equals, the one tried with the fewest units, if the bank covered it. Here the retry goes to the
  most blocked failure *whose retry the bank covers* and, among equals, to the *earliest* in the
  database, so that the rule goes deeper on one failure instead of once round all of them (the
  reason arm D stopped, ``rsi6/results/dev_proof_gate_20261128/README.md``).

The searches (``--model``):

* ``observers``: design w. The model starts empty and learns from every accepted proof.
* ``none``: the same search with a model that never learns: every candidate of a goal costs the
  same. The control for what is learned.
* ``depth``: the prover of the form unchanged (depth-bounded, fixed order). With ``bank`` it is
  the control for the changed line of the rule alone.

    python -m rsi6.experiments.dev_proof_w single --model observers --out W.json
    python -m rsi6.experiments.dev_proof_w bank --model observers --out WD.json --proofs WD-proofs.json

``--proofs`` writes every accepted proof; ``check_proofs_w.py`` runs the kernel's checker over such a file
without any search.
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
from rsi6.kernel.metamath import Database, Rejected
from rsi6.kernel.problem import Meter
from rsi6.learner.design_w import GuidedProver, Model
from rsi6.learner.prover import Entry, Library, Prover


def new_model(kind: str, state: dict | None = None):
    if kind == "depth":
        return None
    if state is not None:
        return Model.from_state(state)
    return Model() if kind == "observers" else Model(use=())


class Attempts:
    """One attempt of the search at one theorem, checked by the kernel; the model learns from an accepted proof."""

    def __init__(self, db, model, learn: bool):
        self.db, self.model = db, model
        self.learn = bool(learn and model is not None and model.use)     # a model without observers never learns
        self.rejected = []
        self.proofs = {}                                                  # label -> the accepted proof

    def __call__(self, label: str, units: float, library: Library):
        meter = Meter(units)
        prover = (Prover(self.db, library) if self.model is None
                  else GuidedProver(self.db, library, self.model, record=self.learn))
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
                if self.learn:
                    self.model.learn(prover.events)
        return ok, meter.used, lemmas, bits


def theorems(db):
    """(label, assertion, entry or None) of every assertion about truth, in the database's order."""
    for label in db.order:
        a = db.assertions[label]
        if a.typecode != "|-":
            continue
        try:
            e = Entry(db, label)
        except Exception:
            e = None
        yield label, a, e


def head(args, raw) -> dict:
    return {"way": args.way, "model": args.model, "set.mm sha256": hashlib.sha256(raw).hexdigest(),
            "limit": args.limit}


def run_single(db, model, budget: float, limit: int | None) -> dict:
    attempt = Attempts(db, model, learn=True)
    lib, rows, t0, c0 = Library(), [], time.time(), time.process_time()
    for label, a, e in theorems(db):
        if a.kind == "a":
            if e is not None:
                lib.add(e)
            continue
        if e is None:
            rows.append({"label": label, "readable": False})
            continue
        if limit is not None and sum(1 for r in rows if r["readable"]) >= limit:
            break
        ok, used, lemmas, bits = attempt(label, budget, lib)
        rows.append({"label": label, "readable": True, "proved": ok, "units": used, "lemmas": lemmas, "bits": bits})
        if ok:
            lib.add(e)
    return {"budget": budget, "seconds": round(time.time() - t0, 1), "cpu_seconds": round(time.process_time() - c0, 1),
            "rejected": attempt.rejected, "events": model.events if model is not None else None,
            "model_state": model.state() if model is not None else None, "rows": rows}, attempt.proofs


def run_bank(db, model, limit: int | None) -> dict:
    attempt = Attempts(db, model, learn=True)
    idx = db.assertions
    lib = Library()
    entries, rows, syms = {}, {}, {}
    bank = spent = allowance = 0.0
    proved_with, unproved_with, frontier = {}, {}, {}
    retries, consec, n, t0, c0 = [], 0, 0, time.time(), time.process_time()

    def go(label, units, library):
        nonlocal bank, spent
        ok, used, lemmas, bits = attempt(label, units, library)
        bank -= used
        spent += used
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
        if e is None:
            if a.kind == "p":
                rows[label] = {"label": label, "readable": False}
            continue
        if a.kind == "a":
            lib.add(e)
            continue
        if limit is not None and n >= limit:
            break
        n += 1
        entries[label] = e
        syms[label] = constructors(e.concl, set())
        for h in e.hyps:
            constructors(h, syms[label])
        rows[label] = {"label": label, "readable": True, "proved": False, "first_units": None, "retries": []}
        allowance += ALLOWANCE
        bank += ALLOWANCE
        ok, used, lemmas, bits = go(label, FIRST, lib)
        rows[label]["first_units"] = used
        if ok:
            mark_proved(label, "first", lemmas, bits)
            consec = 0
            continue
        frontier[label] = FIRST
        for s in syms[label]:
            unproved_with.setdefault(s, set()).add(label)
        consec += 1
        if consec < STALL or not frontier:
            continue
        # stalled: one retry, of the most blocked failure whose retry the bank covers; among equals the EARLIEST
        # (arm D: the most blocked failure, among equals the one tried with the fewest units, if the bank covers it)
        covered = [f for f in frontier if GROWTH * frontier[f] <= bank]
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
            if bank < FIRST:
                break
            ok, used, lemmas, bits = go(g, FIRST, earlier(lib, idx[g].index))
            rows[g]["retries"].append({"units": FIRST, "used": used, "proved": ok, "at": label, "catch_up": True})
            if ok:
                mark_proved(g, "catch-up", lemmas, bits)
    assert spent <= allowance + 1e-6, "spent more than the allowance"
    return {"allowance_per_theorem": ALLOWANCE, "first": FIRST, "stall": STALL, "growth": GROWTH,
            "retry_choice": "most blocked among those the bank covers; among equals the earliest", "allowance_total": allowance, "spent_total": spent, "bank_left": bank,
            "seconds": round(time.time() - t0, 1), "cpu_seconds": round(time.process_time() - c0, 1),
            "rejected": attempt.rejected, "events": model.events if model is not None else None,
            "model_state": model.state() if model is not None else None, "retries": retries,
            "rows": [rows[l] for l in db.order if l in rows]}, attempt.proofs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("way", choices=("single", "bank"))
    ap.add_argument("--model", choices=("observers", "none", "depth"), required=True)
    ap.add_argument("--budget", type=float, default=ALLOWANCE, help="single: units per theorem")
    ap.add_argument("--limit", type=int, default=None, help="only the first so many readable theorems")
    ap.add_argument("--out", required=True)
    ap.add_argument("--proofs", default=None, help="also write every accepted proof (label -> steps) to this file")
    args = ap.parse_args()
    sys.setrecursionlimit(20000)
    raw = open(SETMM, "rb").read()
    db = Database.read(pool_text(raw.decode()))
    model = new_model(args.model)
    out = head(args, raw)
    res, proofs = run_single(db, model, args.budget, args.limit) if args.way == "single" else run_bank(db, model, args.limit)
    out.update(res)
    for path in (args.out, args.proofs):
        if path and os.path.dirname(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(out, open(args.out, "w"), indent=0)
    if args.proofs:
        json.dump({"set.mm sha256": out["set.mm sha256"], "way": args.way, "model": args.model, "proofs": proofs},
                  open(args.proofs, "w"), indent=0)
    rows = [r for r in out["rows"] if r.get("readable")]
    proved = {r["label"] for r in rows if r.get("proved")}
    print(f"{args.way}, model {args.model}: {len(proved)} of {len(rows)} proved; impbi {'impbi' in proved}, "
          f"biimp {'biimp' in proved}; {out['seconds']} s ({out['cpu_seconds']} CPU); rejected {len(out['rejected'])}")


if __name__ == "__main__":
    main()
