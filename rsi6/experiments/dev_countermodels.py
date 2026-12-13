"""Track A, mechanism 2, attempt 1: countermodels the system invents for its own library, used as a filter by the chain
(development; instruction 34).

The plan is ``rsi6/results/countermodels_20261213/PLAN.md``, committed with ``FROZEN.sha256`` before any arm runs.
The lemma-invention line was abandoned on 2026-12-13 (``rsi6/results/lemma_invention_4_20261213/README.md``); this is
the new mechanism instruction 34 (change C) then asks for.

* ``invent``: the interpretations (``rsi6/learner/countermodels.py``): every constructor of the development text gets a
  table, found by search so that every statement of the pool and of the train part (Tarski's system S2) is valid;
  the first ``CAP`` in the search's order are kept (``interpretations.json``). The control's ``CAP`` random
  interpretations, never checked (``random.json``). Both are frozen before any arm runs.
* ``gen --arm A``: generation 7 on the train part, one attempt per theorem at ``GEN_ALLOWANCE`` units, guided by M6
  frozen; arm S's search drops a goal that one of its interpretations refutes (``countermodels_mm.CMProver``), arm I's
  is design x's typed search. The model it hands on is made by design x's improver from the pass's accepted proofs,
  starting from M6's observers (attempt 4's ``gen``).
* ``test --arm A``: the development panel at ``TEST_BUDGET`` units a theorem: T0 (nothing learned), I (M7I), S (M7S with
  the filter), IS (M7I with the filter: the filter with the model held fixed), R (M7I with the random interpretations).
* ``read``: the reading (``read_countermodels.py``).

In every arm with interpretations, they are kept in step with the library (``countermodels_mm.Filter``): when a
statement joins it, an interpretation that does not make it valid is dropped, and one that lacks one of its
constructors is extended (the random control's are extended at random and never checked).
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
from rsi6.learner import countermodels as CM
from rsi6.learner import countermodels_mm as CMM
from rsi6.learner import design_x as X

OUT = os.path.join(PACKAGE, "results", "countermodels_20261213")
SCRATCH = os.path.join(PACKAGE, "data", "countermodels")
CAP = 8                      # interpretations kept (the first in the finder's order)
RANDOM_SEED = 20261213
MAX_OPEN = 4                 # a goal with more open two-valued variables is not checked
ARMS_GEN = ("I", "S")
ARMS_TEST = ("T0", "I", "S", "IS", "R")
FILTER_OF = {"S": "invented", "IS": "invented", "R": "random"}     # test arms with interpretations
MODEL_OF = {"S": "S", "I": "I", "IS": "I", "R": "I"}
RAW = os.path.join(OUT, "raw")


def raw_dir() -> str:
    return os.environ.get("CM_RAW", RAW)


def database():
    text, digest = setmm_text()
    dt = dev_text(text)
    return Database.read(dt), ranges(text), digest, sha(dt.encode())


def invention_labels(db, r) -> list:
    """The statements the interpretations must make valid: the pool (before the kept section) and the train part;
    never the kept section's, never the panel's sections."""
    lo, hi = r["dev"][0], r["section_starts"][1]
    return [label for label in db.order
            if db.assertions[label].index < r["kept"][0] or lo <= db.assertions[label].index < hi]


def stage_invent(args) -> None:
    db, r, digest, dsha = database()
    sig = CMM.signature(db)
    labels = invention_labels(db, r)
    sts = CMM.statements(db, labels)
    c0, t0 = time.process_time(), time.time()
    found, tried = CM.find(sig, sts, cap=CAP)
    cpu = time.process_time() - c0
    used = sorted(set().union(*[s.constructors for s in sts]))
    rnd = CMM.random_interps(sig, used, CAP, RANDOM_SEED)
    out = {"set.mm sha256": digest, "dev_text_sha256": dsha, "statements": len(sts), "constructors": used,
           "signature": {c: [list(a), t] for c, (a, t) in sorted(sig.constructors.items())}, "sizes": CMM.SIZES,
           "cap": CAP, "tables_tried": tried, "cpu_seconds": round(cpu, 3), "seconds": round(time.time() - t0, 3),
           "interpretations": [it.state() for it in found]}
    os.makedirs(OUT, exist_ok=True)
    dump(out, os.path.join(OUT, "interpretations.json"))
    dump({"seed": RANDOM_SEED, "interpretations": [it.state() for it in rnd]}, os.path.join(OUT, "random.json"))
    print(f"invent: {len(found)} interpretations of {len(used)} constructors, valid for {len(sts)} statements "
          f"({tried} tables tried, {cpu:.2f} CPU s)", flush=True)


def interpretations(db, which: str) -> list:
    sig = CMM.signature(db)
    name = "interpretations.json" if which == "invented" else "random.json"
    st = json.load(open(os.path.join(OUT, name)))["interpretations"]
    return [CMM.load(sig, s) for s in st]


class FilterAttempts(Attempts):
    """``Attempts`` whose search is ``CMProver`` with the interpretations of ``filt`` (``None``: design x's)."""

    def __init__(self, db, model, record: bool, filt=None):
        super().__init__(db, model, record)
        self.filt = filt
        self.dropped = {}

    def __call__(self, label, units, library):
        if self.filt is None:
            ok, used, bits = super().__call__(label, units, library)
            self.dropped[label] = 0
            return ok, used, bits
        meter = Meter(units)
        prover = CMM.CMProver(self.db, library, self.model, interps=self.filt.interps, record=self.record,
                              max_open=MAX_OPEN, check_new=False)
        proof = prover.prove(label, meter)
        self.refused += prover.rejected
        self.dropped[label] = prover.goals_dropped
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


def add(lib, e, filt) -> None:
    lib.add(e)
    if filt is not None:
        filt.add(e.label)


def stage_gen(args) -> None:
    arm = args.arm
    db, r, digest, dsha = database()
    guide = X.XModel.from_state(m6_state())
    filt = CMM.Filter(db, interpretations(db, "invented")) if arm == "S" else None
    attempt = FilterAttempts(db, guide, record=True, filt=filt)
    lib = base_library(db, r)
    if filt is not None:
        for label in lib.entries:
            filt.add(label)
    lo, hi = r["dev"][0], r["section_starts"][1]
    rows, t0, c0 = [], time.time(), time.process_time()
    for label, a, e in typed_theorems(db, lo, hi):
        if e is None:
            continue
        if a.kind == "a":
            add(lib, e, filt)
            continue
        ok, used, bits = attempt(label, args.budget or GEN_ALLOWANCE, lib)
        rows.append({"label": label, "proved": ok, "units": used, "bits": bits, "dropped": attempt.dropped[label]})
        if ok:
            add(lib, e, filt)
    cpu, seconds = time.process_time() - c0, time.time() - t0
    t, c = time.time(), time.process_time()
    made = X.make(attempt.events, start=guide.specs)
    out = {"stage": "gen", "arm": arm, "set.mm sha256": digest, "dev_text_sha256": dsha, "allowance": args.budget or GEN_ALLOWANCE,
           "theorems": len(rows), "proved": sum(x["proved"] for x in rows), "units": sum(x["units"] for x in rows),
           "cpu_seconds": round(cpu, 2), "seconds": round(seconds, 1), "events": len(attempt.events),
           "kernel_refusals_before_acceptance": attempt.refused, "rejected": attempt.rejected,
           "improver_seconds": round(time.time() - t, 1), "improver_cpu_seconds": round(time.process_time() - c, 2),
           "goals_dropped": sum(x["dropped"] for x in rows),
           "filter": None if filt is None else {"interpretations_at_end": len(filt.interps), "log": filt.log},
           "rows": rows, "model_state": made.state(), "proofs": attempt.proofs}
    os.makedirs(raw_dir(), exist_ok=True)
    dump(out, os.path.join(raw_dir(), f"gen_{arm}.json"))
    print(f"gen {arm}: {out['proved']} of {out['theorems']}, {out['units']:.0f} units, {out['cpu_seconds']} CPU s, "
          f"{out['events']} events, {out['goals_dropped']} goals dropped; model {len(made.specs)} observers", flush=True)


def stage_test(args) -> None:
    arm = args.arm
    budget = args.budget or TEST_BUDGET
    db, r, digest, dsha = database()
    if arm == "T0":
        model = X.XModel()
    else:
        model = X.XModel.from_state(json.load(open(os.path.join(raw_dir(), f"gen_{MODEL_OF[arm]}.json")))["model_state"])
    filt = None
    if arm in FILTER_OF:
        which = FILTER_OF[arm]
        filt = CMM.Filter(db, interpretations(db, which), validated=(which == "invented"), seed=RANDOM_SEED)
    attempt = FilterAttempts(db, model, record=False, filt=filt)
    fixed = panel()
    lib = base_library(db, r)
    if filt is not None:
        for label in lib.entries:
            filt.add(label)
    t_lo = r["section_starts"][1]
    rows, t0, c0 = [], time.time(), time.process_time()
    for label, a, e in typed_theorems(db, r["dev"][0], r["dev"][1]):
        if e is None:
            continue
        if a.kind == "p" and a.index >= t_lo:
            n_interps = len(filt.interps) if filt is not None else 0
            ok, used, bits = attempt(label, budget, lib)
            rows.append({"label": label, "proved": ok, "units": used, "bits": bits,
                         "dropped": attempt.dropped[label], "interpretations": n_interps})
        add(lib, e, filt)
    cpu, seconds = time.process_time() - c0, time.time() - t0
    if not os.environ.get("CM_RAW"):
        assert [x["label"] for x in rows] == fixed, "the panel is not the one fixed in the plan"
    out = {"stage": "test", "arm": arm, "budget": budget, "set.mm sha256": digest, "dev_text_sha256": dsha,
           "model": "none" if arm == "T0" else f"M7{MODEL_OF[arm]}", "filter": FILTER_OF.get(arm),
           "of": len(rows), "proved": sum(x["proved"] for x in rows), "units": sum(x["units"] for x in rows),
           "cpu_seconds": round(cpu, 2), "seconds": round(seconds, 1),
           "kernel_refusals_before_acceptance": attempt.refused, "rejected": attempt.rejected,
           "goals_dropped": sum(x["dropped"] for x in rows),
           "filter_log": None if filt is None else {"interpretations_at_end": len(filt.interps), "log": filt.log},
           "rows": rows, "proofs": attempt.proofs}
    os.makedirs(raw_dir(), exist_ok=True)
    name = f"test_{arm}" + ("" if budget == TEST_BUDGET else f"_{int(budget)}") + ("_replay" if args.replay else "")
    dump(out, os.path.join(raw_dir(), f"{name}.json"))
    print(f"test {arm} at {budget:.0f}: {out['proved']} of {out['of']}, {out['units']:.0f} units, "
          f"{out['cpu_seconds']} CPU s, {out['goals_dropped']} goals dropped", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("invent", "gen", "test", "read"))
    ap.add_argument("--arm", default=None)
    ap.add_argument("--budget", type=float, default=None)
    ap.add_argument("--replay", action="store_true", help="test: write the record under a replay name")
    args = ap.parse_args()
    sys.setrecursionlimit(20000)
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(SCRATCH, exist_ok=True)
    if args.stage == "invent":
        stage_invent(args)
    elif args.stage == "gen":
        if args.arm not in ARMS_GEN:
            raise SystemExit(f"gen: an arm of {ARMS_GEN}")
        stage_gen(args)
    elif args.stage == "test":
        if args.arm not in ARMS_TEST:
            raise SystemExit(f"test: an arm of {ARMS_TEST}")
        stage_test(args)
    else:
        from rsi6.experiments.read_countermodels import read
        read()


if __name__ == "__main__":
    main()
