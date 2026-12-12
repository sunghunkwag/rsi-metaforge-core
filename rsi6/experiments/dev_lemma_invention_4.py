"""Track A, attempt 4: the next generation's model can tell an invented lemma from a given statement (development;
instruction 34).

The plan is ``rsi6/results/lemma_invention_4_20261213/PLAN.md``, committed with ``FROZEN.sha256`` before any arm runs.
Attempt 3 (``rsi6/results/lemma_invention_3_20261212/``, ``dev_lemma_invention_3.py``) is the protocol this one fixes.
Its invention stages are not run again: the kept lemmas (arm L) and the random fragments (arm R) are attempt 3's own
files, checked here against attempt 3's ``FROZEN_INVENTION.sha256``. What changes is one thing, in the arms whose
library holds invented steps (L and R): the search records, and the improver may use, one more candidate primitive,
whether a candidate is one of the arm's invented steps (``rsi6/learner/design_xi.py``). The generation, the test, the
panel, the metric and the gate are attempt 3's (and so attempt 1's).

    python -m rsi6.experiments.dev_lemma_invention_4 gen --arm L
    python -m rsi6.experiments.dev_lemma_invention_4 test --arm L
    python -m rsi6.experiments.dev_lemma_invention_4 read
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

from rsi6.experiments.dev_lemma_invention import PACKAGE, dump, m6_state, setmm_text, sha
from rsi6.experiments.dev_lemma_invention_3 import GEN_ALLOWANCE, TEST_BUDGET, panel
from rsi6.experiments.dev_proof_p import Attempts, base_library, typed_theorems
from rsi6.experiments.pred_sections import dev_text, ranges
from rsi6.kernel.metamath import Database, Rejected
from rsi6.kernel.problem import Meter
from rsi6.learner import design_x as X
from rsi6.learner import design_xi as XI
from rsi6.learner.invention_mm import insert

OUT = os.path.join(PACKAGE, "results", "lemma_invention_4_20261213")
A1 = os.path.join(PACKAGE, "results", "lemma_invention_20261211")
A2 = os.path.join(PACKAGE, "results", "lemma_invention_20261212")
A3 = os.path.join(PACKAGE, "results", "lemma_invention_3_20261212")
SCRATCH = os.path.join(PACKAGE, "data", "lemma_invention_4")
# attempt 3's invention outputs, as its FROZEN_INVENTION.sha256 pins them (committed in 13b9549 before its arms ran)
LEMMA_FILES = {"L": ("lemmas_L.json", "77235cb90db686b88264f3548a0c634d31d44030828a266b39bc84be5cdb1be8"),
               "R": ("lemmas_R.json", "f5054cd452ca86f4b8577195a77992d2ea69526df821e27b96c0b4cba6d84413")}
ARMS_GEN = ("I", "L", "R", "H")
ARMS_TEST = ("T0", "I", "L", "R", "H", "IL")
LEMMAS_OF = {"L": "L", "R": "R", "IL": "L"}        # whose invented steps an arm's library holds
MODEL_OF = {"IL": "I"}                              # whose generation an arm's model comes from (default: its own)
AWARE = ("L", "R")                                  # arms whose search records ``inv`` and whose improver may use it


def lemmas(which: str) -> dict:
    name, digest = LEMMA_FILES[which]
    with open(os.path.join(A3, name), "rb") as handle:
        raw = handle.read()
    if sha(raw) != digest:
        raise RuntimeError(f"{name} of attempt 3 is not the file its FROZEN_INVENTION.sha256 pins")
    return json.loads(raw)


def arm_text(text: str, arm: str) -> str:
    """The text of ``set.mm`` an arm reads: with its invented steps inserted for L, R and IL (attempt 3's rule)."""
    if arm not in LEMMAS_OF:
        return text
    return insert(text, [(x["offset"], x["block"]) for x in lemmas(LEMMAS_OF[arm])["lemmas"]])


def lemma_labels(arm: str) -> list:
    if arm not in LEMMAS_OF:
        return []
    return [x["label"] for x in lemmas(LEMMAS_OF[arm])["lemmas"]]


class AwareAttempts(Attempts):
    """``Attempts`` whose search is design xi's (``inv`` in the codes, 1 for the arm's invented steps)."""

    def __init__(self, db, model, record: bool, invented):
        super().__init__(db, model, record)
        self.invented = frozenset(invented)

    def __call__(self, label, units, library):
        meter = Meter(units)
        prover = XI.TypedXIProver(self.db, library, self.model, invented=self.invented, record=self.record)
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


def attempts_for(arm: str, db, model, record: bool):
    if arm in AWARE:
        return AwareAttempts(db, model, record, lemma_labels(arm))
    return Attempts(db, model, record=record)


def library_pass(db, r, attempt, allowance: float, lemmas_: set, all_statements: bool):
    """Attempt 3's ``library_pass`` with the attempts object given."""
    lib = base_library(db, r)
    lo, hi = r["dev"][0], r["section_starts"][1]
    rows, t0, c0 = [], time.time(), time.process_time()
    for label, a, e in typed_theorems(db, lo, hi):
        if e is None:
            continue
        if label in lemmas_ or a.kind == "a":
            lib.add(e)
            continue
        ok, used, bits = attempt(label, allowance, lib)
        cited = sorted(set(attempt.proofs[label]) & lemmas_) if ok else []
        rows.append({"label": label, "proved": ok, "units": used, "bits": bits, "lemmas": cited})
        if ok or all_statements:
            lib.add(e)
    return rows, time.process_time() - c0, time.time() - t0


def inv_observers(state: dict) -> dict:
    """The observers of a model's state that hold ``inv``, with their weights."""
    return {k: v for k, v in state["weights"].items() if XI.INV in k.split("|")}


def stage_gen(args):
    arm = args.arm
    text, digest = setmm_text()
    full = arm_text(text, arm)
    dt = dev_text(full)
    db, r = Database.read(dt), ranges(full)
    guide = X.XModel.from_state(m6_state())
    attempt = attempts_for(arm, db, guide, record=True)
    rows, cpu, seconds = library_pass(db, r, attempt, GEN_ALLOWANCE, set(lemma_labels(arm)),
                                      all_statements=(arm == "H"))
    t, c = time.time(), time.process_time()
    made = (XI.make if arm in AWARE else X.make)(attempt.events, start=guide.specs)
    state = made.state()
    out = {"stage": "gen", "arm": arm, "set.mm sha256": digest, "dev_text_sha256": sha(dt.encode()),
           "allowance": GEN_ALLOWANCE, "theorems": len(rows), "proved": sum(x["proved"] for x in rows),
           "units": sum(x["units"] for x in rows), "cpu_seconds": round(cpu, 2), "seconds": round(seconds, 1),
           "events": len(attempt.events), "kernel_refusals_before_acceptance": attempt.refused,
           "rejected": attempt.rejected, "improver_seconds": round(time.time() - t, 1),
           "improver_cpu_seconds": round(time.process_time() - c, 2),
           "model_primitives": state.get("primitives", "x"), "inv_observers": inv_observers(state),
           "events_offering_invented": sum(1 for codes, _, _ in attempt.events
                                           if XI.INV in codes and int(sum(codes[XI.INV])) > 0),
           "events_choosing_invented": sum(1 for codes, k, _ in attempt.events
                                           if XI.INV in codes and int(codes[XI.INV][k]) == 1),
           "proofs_citing_lemmas": sum(1 for x in rows if x["lemmas"]), "rows": rows,
           "model_state": state, "proofs": attempt.proofs}
    os.makedirs(os.path.join(OUT, "raw"), exist_ok=True)
    dump(out, os.path.join(OUT, "raw", f"gen_{arm}.json"))
    print(f"gen {arm}: {out['proved']} of {out['theorems']}, {out['units']:.0f} units, {out['cpu_seconds']} CPU s, "
          f"{out['events']} events ({out['events_choosing_invented']} choose an invented step), "
          f"{out['proofs_citing_lemmas']} proofs cite a lemma; model {len(made.specs)} observers, "
          f"{len(out['inv_observers'])} hold inv: {sorted(out['inv_observers'])}", flush=True)


def stage_test(args):
    arm = args.arm
    budget = args.budget or TEST_BUDGET
    text, digest = setmm_text()
    full = arm_text(text, arm)
    dt = dev_text(full)
    db, r = Database.read(dt), ranges(full)
    lemmas_ = set(lemma_labels(arm))
    if arm == "T0":
        model = X.XModel()
    else:
        gen = MODEL_OF.get(arm, arm)
        model = XI.load_model(json.load(open(os.path.join(OUT, "raw", f"gen_{gen}.json")))["model_state"])
    attempt = attempts_for(arm, db, model, record=False)
    fixed = panel()
    lib = base_library(db, r)
    t_lo = r["section_starts"][1]
    rows, t0, c0 = [], time.time(), time.process_time()
    for label, a, e in typed_theorems(db, r["dev"][0], r["dev"][1]):
        if e is None:
            continue
        if a.kind == "p" and a.index >= t_lo:
            ok, used, bits = attempt(label, budget, lib)
            cited = sorted(set(attempt.proofs[label]) & lemmas_) if ok else []
            rows.append({"label": label, "proved": ok, "units": used, "bits": bits, "lemmas": cited})
        lib.add(e)
    cpu, seconds = time.process_time() - c0, time.time() - t0
    assert [x["label"] for x in rows] == fixed, "the panel is not the one fixed in the plan"
    out = {"stage": "test", "arm": arm, "budget": budget, "set.mm sha256": digest, "dev_text_sha256": sha(dt.encode()),
           "model_primitives": "none" if arm == "T0" else model.state().get("primitives", "x"),
           "search_records_inv": arm in AWARE,
           "of": len(rows), "proved": sum(x["proved"] for x in rows), "units": sum(x["units"] for x in rows),
           "cpu_seconds": round(cpu, 2), "seconds": round(seconds, 1),
           "kernel_refusals_before_acceptance": attempt.refused, "rejected": attempt.rejected,
           "proofs_citing_lemmas": sum(1 for x in rows if x["lemmas"]), "rows": rows, "proofs": attempt.proofs}
    os.makedirs(os.path.join(OUT, "raw"), exist_ok=True)
    name = f"test_{arm}" + ("" if budget == TEST_BUDGET else f"_{int(budget)}") + ("_replay" if args.replay else "")
    dump(out, os.path.join(OUT, "raw", f"{name}.json"))
    print(f"test {arm} at {budget:.0f}: {out['proved']} of {out['of']}, {out['units']:.0f} units, "
          f"{out['cpu_seconds']} CPU s, {out['proofs_citing_lemmas']} proofs cite a lemma", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("gen", "test", "read"))
    ap.add_argument("--arm", default=None)
    ap.add_argument("--budget", type=float, default=None)
    ap.add_argument("--replay", action="store_true", help="test: write the record under a replay name")
    args = ap.parse_args()
    sys.setrecursionlimit(20000)
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(SCRATCH, exist_ok=True)
    if args.stage == "gen":
        if args.arm not in ARMS_GEN:
            raise SystemExit(f"gen: an arm of {ARMS_GEN}")
        stage_gen(args)
    elif args.stage == "test":
        if args.arm not in ARMS_TEST:
            raise SystemExit(f"test: an arm of {ARMS_TEST}")
        stage_test(args)
    else:
        from rsi6.experiments.read_lemma_invention_4 import read
        read()


if __name__ == "__main__":
    main()
