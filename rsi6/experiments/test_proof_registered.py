"""Amendment 7: a registered test of design x's chain made in predicate calculus, on sections no search had read.

Instructions 24 and 25 (``rsi6/OWNER_DIRECTIVE.md``): the proof form was extended to predicate calculus; design x,
moved there unchanged, showed both halves of the hypothesis in development (``rsi6/results/design_p_20261129/``);
the start of set theory was moved to development to check class variables (``rsi6/results/zf_class_check_20261130/``);
the rest of the kept sections are tested here, once, by rules registered before any of them is opened.

What is registered is ``rsi6/registry/amendment_7.json``; this driver states the same test (``spec``) and refuses to
run if the two differ, or if the ledger does not hold the amendment's record.

    python -m rsi6.experiments.test_proof_registered spec                      # what this driver states
    python -m rsi6.experiments.test_proof_registered register                  # the amendment's record in the ledger
    python -m rsi6.experiments.test_proof_registered run --test T2 --budget 20000 --part 0 --out run_out/T2-20000-0.json
    python -m rsi6.experiments.test_proof_registered record --dir <outputs>    # checks every output; reading; ledger

A test runs one frozen model (or nothing learned) once over every theorem of the registered sections that the typed
search can read, one attempt each, with every earlier statement of ``set.mm`` as its library (arm C). A test is run in
``PARTS`` parts (the first and the second half of the theorems, in the database's order; a part's library is still
everything before each of its theorems), so that no machine runs for longer than a hosted runner allows. ``run``
writes nothing to the ledger, so that the parts can go on separate machines; ``record`` checks them all (every proof
again by the kernel alone), joins the parts of each test, and writes the counts and the reading to the ledger.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import time

from rsi6.experiments import guard
from rsi6.experiments.dev_proof_depth import POOL_END_MARK, SETMM
from rsi6.experiments.pred_sections import DEV_END, PRED_START, REG_END, ZF_DEV_END, ZF_START, _cut
from rsi6.kernel import ledger as ledgers
from rsi6.kernel.metamath import Database, Rejected
from rsi6.kernel.problem import Meter
from rsi6.learner.design_x import XModel
from rsi6.learner.prover import Library
from rsi6.learner.typed import TypedXProver, entry

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
RUNS = os.path.join(os.path.dirname(HERE), "runs")
AMENDMENT = os.path.join(guard.REGISTRY, "amendment_7.json")
NUMBER = 7
BLOCKS = ((POOL_END_MARK, PRED_START), (DEV_END, ZF_START), (ZF_DEV_END, REG_END))
BUDGETS = (20000, 100000)
PARTS = 2
TESTS = {"T0": None, "T1": ("dev-proof-p-chain.json", "M1"), "T2": ("dev-proof-p-chain.json", "M2"),
         "T3": ("dev-proof-p-chain.json", "M3"), "TQ": ("dev-proof-p-control.json", "Q")}
CODE = ("rsi6/experiments/test_proof_registered.py", "rsi6/experiments/pred_sections.py", "rsi6/learner/typed.py",
        "rsi6/learner/design_x.py", "rsi6/learner/design_w.py", "rsi6/learner/prover.py", "rsi6/kernel/metamath.py",
        "rsi6/kernel/problem.py", "rsi6/experiments/dev_proof_depth.py")
RULES = {"first_half": "at each budget, T1 proves at least ceil(2% of n) more test theorems than T0, and of the theorems "
                       "where they differ T1 proves more than it loses",
         "second_half": "at each budget, T2 proves at least ceil(1% of n) more than T1 with more gained than lost; T3 is not "
                        "below T2; T3 proves at least ceil(1% of n) more than TQ with more gained than lost",
         "hypothesis": "both halves hold at both budgets",
         "validity": "every proof is accepted by the kernel's checker alone; every test has the same n theorems",
         "n": "the theorems of the registered sections the typed search can read, counted when they are opened"}
WHAT = ("a registered test of design x's chain made in predicate calculus (instructions 24 and 25): its four models, "
        "frozen, and the same search with nothing learned, on 'Other axiomatizations related to classical propositional "
        "calculus', 'Other axiomatizations related to classical predicate calculus' and set theory from 'Elementary "
        "properties of class abstractions' through 'Proper substitution of classes for sets into classes', which no "
        "search had read, at 20,000 and 100,000 units a theorem")


def _sha(path: str) -> str:
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def model_state(test: str):
    if TESTS[test] is None:
        return None
    f, key = TESTS[test]
    return json.load(open(os.path.join(RUNS, f)))["generations"][key]["model_state"]


def spec() -> dict:
    """The test this driver runs, as the amendment must state it."""
    return {"what": WHAT, "set.mm sha256": _sha(SETMM),
            "sections": [{"from": a.strip(), "to (not included)": b.strip()} for a, b in BLOCKS],
            "library": "every earlier statement of set.mm the typed search can read (arm C)",
            "budgets": list(BUDGETS),
            "tests": {t: (None if v is None else {"record": f"rsi6/runs/{v[0]}", "key": v[1], "state_digest": ledgers.digest(model_state(t))})
                      for t, v in TESTS.items()},
            "code": {p: _sha(os.path.join(ROOT, p)) for p in CODE},
            "rules": RULES}


def registered(ledger) -> dict:
    """The amendment, checked against this driver and against its record in the ledger."""
    amendment = json.load(open(AMENDMENT))
    if amendment["registered"] != spec():
        raise SystemExit("amendment_7.json and this driver do not state the same test")
    rec = ledger.select(type="amendment", amendment=NUMBER)
    if not rec or rec[-1]["record_sha256"] != _sha(AMENDMENT):
        raise SystemExit("the ledger does not hold amendment 7's record, or the file differs from the recorded one")
    return amendment


def database():
    text = open(SETMM, "rb").read().decode()
    db = Database.read(text[:_cut(text, REG_END)])
    spans = []
    for a, b in BLOCKS:
        lo = len(Database.read(text[:_cut(text, a)]).order)
        hi = len(Database.read(text[:_cut(text, b)]).order)
        spans.append((lo, hi))
    return db, spans


def test_theorems(db, spans):
    return [l for l in db.order if db.assertions[l].kind == "p" and db.assertions[l].typecode == "|-"
            and any(lo <= db.assertions[l].index < hi for lo, hi in spans) and entry(db, l) is not None]


def part_of(targets: list, part: int) -> list:
    k = len(targets)
    return targets[part * k // PARTS:(part + 1) * k // PARTS]


def run(test: str, budget: float, part: int, out: str) -> None:
    ledger = ledgers.Ledger(guard.MAIN)
    amendment = registered(ledger)
    if test not in TESTS or budget not in BUDGETS or part not in range(PARTS):
        raise SystemExit("not a registered test, budget or part")
    st = model_state(test)
    model = XModel() if st is None else XModel.from_state(st)
    db, spans = database()
    targets = set(part_of(test_theorems(db, spans), part))
    lib, rows, proofs, t0, c0 = Library(), [], {}, time.time(), time.process_time()
    for label in db.order:
        a = db.assertions[label]
        if a.typecode != "|-":
            continue
        e = entry(db, label)
        if label in targets:
            prover = TypedXProver(db, lib, model, record=False)
            meter = Meter(budget)
            proof = prover.prove(label, meter)
            ok = False
            if proof is not None:
                try:
                    ok = db.verify(label, proof)
                except Rejected:
                    ok = False
            rows.append({"label": label, "proved": ok, "units": meter.used, "refused": prover.rejected,
                         "bits": round(prover.bits, 3) if ok else None})
            if ok:
                proofs[label] = list(proof)
            print(f"{len(rows)}/{len(targets)} {label}: {'proved' if ok else '-'} ({sum(r['proved'] for r in rows)} so far)",
                  flush=True)
        if e is not None:
            lib.add(e)
    record = {"amendment": NUMBER, "amendment_sha256": _sha(AMENDMENT), "spec_digest": ledgers.digest(amendment["registered"]),
              "test": test, "budget": budget, "part": part, "model_digest": None if st is None else ledgers.digest(st),
              "n": len(rows), "proved": sum(r["proved"] for r in rows), "units": sum(r["units"] for r in rows),
              "seconds": round(time.time() - t0, 1), "cpu_seconds": round(time.process_time() - c0, 1),
              "rows": rows, "proofs": proofs}
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    json.dump(record, open(out, "w"), indent=0)
    print(f"{test} at {budget}, part {part}: {record['proved']} of {record['n']}", flush=True)


def reading(results: dict, n: int) -> dict:
    need2, need1 = math.ceil(0.02 * n), math.ceil(0.01 * n)
    out = {"n": n, "needed": {"first_half": need2, "second_half": need1}, "budgets": {}}
    for b in BUDGETS:
        got = {t: {r["label"] for r in results[(t, b)]["rows"] if r["proved"]} for t in TESTS}

        def vs(x, y):
            return {"difference": len(got[x]) - len(got[y]), "gained": len(got[x] - got[y]), "lost": len(got[y] - got[x])}

        v10, v21, v32, v3q = vs("T1", "T0"), vs("T2", "T1"), vs("T3", "T2"), vs("T3", "TQ")
        first = v10["difference"] >= need2 and v10["gained"] > v10["lost"]
        parts = {"T2 at least T1 + 1%, gained > lost": v21["difference"] >= need1 and v21["gained"] > v21["lost"],
                 "T3 not below T2": v32["difference"] >= 0,
                 "T3 at least TQ + 1%, gained > lost": v3q["difference"] >= need1 and v3q["gained"] > v3q["lost"]}
        out["budgets"][str(b)] = {"proved": {t: len(got[t]) for t in TESTS}, "T1_vs_T0": v10, "T2_vs_T1": v21,
                                  "T3_vs_T2": v32, "T3_vs_TQ": v3q, "first_half": first, "second_half_parts": parts,
                                  "second_half": all(parts.values())}
    out["first_half_holds"] = all(x["first_half"] for x in out["budgets"].values())
    out["second_half_holds"] = all(x["second_half"] for x in out["budgets"].values())
    out["hypothesis_holds"] = out["first_half_holds"] and out["second_half_holds"]
    return out


def record(folder: str) -> None:
    ledger = ledgers.Ledger(guard.MAIN)
    guard.single_writer(guard.MAIN)
    amendment = registered(ledger)
    sd = ledgers.digest(amendment["registered"])
    db, spans = database()
    targets = test_theorems(db, spans)
    results, shas = {}, {}
    for t in TESTS:
        for b in BUDGETS:
            joined = {"rows": [], "proofs": {}, "units": 0.0, "cpu_seconds": 0.0, "model_digest": None}
            for part in range(PARTS):
                path = os.path.join(folder, f"{t}-{b}-{part}.json")
                r = json.load(open(path))
                if r["spec_digest"] != sd or r["test"] != t or r["budget"] != b or r["part"] != part:
                    raise SystemExit(f"{path}: not this registered test")
                if [x["label"] for x in r["rows"]] != part_of(targets, part):
                    raise SystemExit(f"{path}: not the registered theorems")
                for x in r["rows"]:
                    if x["proved"]:
                        try:
                            db.verify(x["label"], r["proofs"][x["label"]])
                        except (Rejected, KeyError) as e:
                            raise SystemExit(f"{path}: the proof of {x['label']} is not accepted: {e}")
                joined["rows"] += r["rows"]
                joined["proofs"].update(r["proofs"])
                joined["units"] += r["units"]
                joined["cpu_seconds"] += r["cpu_seconds"]
                joined["model_digest"] = r["model_digest"]
                shas[(t, b, part)] = _sha(path)
            joined["n"] = len(joined["rows"])
            joined["proved"] = sum(x["proved"] for x in joined["rows"])
            results[(t, b)] = joined
    if ledger.select(type="proof_reading", amendment=NUMBER):
        raise SystemExit("the reading of amendment 7 is already recorded")
    for (t, b), r in sorted(results.items()):
        ledger.append({"type": "proof_test", "amendment": NUMBER, "test": t, "budget": b, "n": r["n"], "proved": r["proved"],
                       "units": r["units"], "cpu_seconds": r["cpu_seconds"], "model_digest": r["model_digest"],
                       "outputs_sha256": [shas[(t, b, k)] for k in range(PARTS)],
                       "labels_proved_digest": ledgers.digest(sorted(x["label"] for x in r["rows"] if x["proved"]))})
    out = reading(results, len(targets))
    ledger.append(dict({"type": "proof_reading", "amendment": NUMBER}, **out))
    print(json.dumps(out, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("spec", "register", "run", "record"))
    ap.add_argument("--test", default=None)
    ap.add_argument("--budget", type=float, default=None)
    ap.add_argument("--part", type=int, default=0)
    ap.add_argument("--out", default=None)
    ap.add_argument("--dir", default=None)
    args = ap.parse_args()
    sys.setrecursionlimit(20000)
    if args.stage == "spec":
        print(json.dumps(spec(), indent=1))
    elif args.stage == "register":
        guard.single_writer(guard.MAIN)
        ledger = ledgers.Ledger(guard.MAIN)
        amendment = json.load(open(AMENDMENT))
        if amendment["registered"] != spec():
            raise SystemExit("amendment_7.json and this driver do not state the same test")
        rec = guard.amendment(ledger, NUMBER, WHAT)
        print("amendment 7 recorded:", rec["idx"], rec["record_sha256"])
    elif args.stage == "run":
        run(args.test, float(args.budget), args.part, args.out)
    else:
        record(args.dir)


if __name__ == "__main__":
    main()
