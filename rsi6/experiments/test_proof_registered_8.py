"""Amendment 8: a registered test of the further generations of design x's chain, on the theorems of amendment 7.

Instructions 26 and 27 (``rsi6/OWNER_DIRECTIVE.md``); the plan is ``rsi6/results/generations_20261201/PLAN.md``. The
chain of amendment 7 was taken past its third generation, unchanged (``dev_proof_g.py``): M4, M5, M6; and two
controls matched in compute: MQ6 (one generation with nothing learned and six times the allowance) and MR (one
generation handed M3 with three times the allowance). Each is tested here, frozen, as amendment 7 tested M1 to M3:
the same 1178 theorems, the same library, the same budgets, the same code of the search. No section of ``set.mm`` is
opened: no model has learned from these theorems; amendment 7's five tests were run on them once, and T3's recorded
rows are what the new tests are read against.

What is registered is ``rsi6/registry/amendment_8.json``; this driver states the same test (``spec``) and refuses to
run if the two differ, if the ledger does not hold the amendment's record, or if amendment 7's driver no longer
states amendment 7 (so the code of the search is the code amendment 7 ran).

    python -m rsi6.experiments.test_proof_registered_8 spec
    python -m rsi6.experiments.test_proof_registered_8 plan                     # the jobs of the hosted plan
    python -m rsi6.experiments.test_proof_registered_8 register
    python -m rsi6.experiments.test_proof_registered_8 run --test T4 --budget 20000 --part 0 --out run_out/T4-20000-0.json
    python -m rsi6.experiments.test_proof_registered_8 check --dir <outputs>    # every check and the reading; writes nothing
    python -m rsi6.experiments.test_proof_registered_8 record --dir <outputs>   # the same, then the ledger

Two models with the same state are one model: the test of the later one is the test of the earlier one and is not
run again (``same_as``). The order is amendment 7's T1, T2, T3, TQ, then T4, T5, T6, TQ6, TR.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

from rsi6.experiments import guard
from rsi6.experiments import test_proof_registered as R7
from rsi6.experiments.dev_proof_depth import SETMM
from rsi6.kernel import ledger as ledgers
from rsi6.kernel.metamath import Rejected
from rsi6.kernel.problem import Meter
from rsi6.learner.design_x import XModel
from rsi6.learner.prover import Library
from rsi6.learner.typed import TypedXProver, entry

ROOT, RUNS = R7.ROOT, R7.RUNS
AMENDMENT = os.path.join(guard.REGISTRY, "amendment_8.json")
NUMBER = 8
BUDGETS, PARTS = R7.BUDGETS, R7.PARTS
TESTS = {"T4": ("dev-proof-g-chain.json", "M4"), "T5": ("dev-proof-g-chain.json", "M5"),
         "T6": ("dev-proof-g-chain.json", "M6"), "TQ6": ("dev-proof-g-control-q6.json", "Q6"),
         "TR": ("dev-proof-g-control-r.json", "R")}
EARLIER = ("T1", "T2", "T3", "TQ")                      # amendment 7's tests of a model, in its order
OUTPUTS_7 = os.path.join(ROOT, "rsi6", "results", "registered_proof_7_20261130", "outputs")
CODE = ("rsi6/experiments/test_proof_registered_8.py",) + R7.CODE
RULES = {"a": "at each budget, T4 is not below T3, T5 is not below T4, and T6 is not below T5",
         "b": "at each budget, T6 proves at least ceil(1% of n) more test theorems than T3, and of the theorems where "
              "they differ T6 proves more than it loses",
         "c": "at each budget, T6 proves at least ceil(1% of n) more than TQ6 with more gained than lost",
         "d": "at each budget, T6 proves at least ceil(1% of n) more than TR with more gained than lost",
         "extension": "the second half extends to six generations if a, b, c and d hold at both budgets",
         "validity": "every proof is accepted by the kernel's checker alone; every test has the n theorems of amendment 7",
         "same_model": "two models with the same state are one model, and its test is run once",
         "T3": "T3 is amendment 7's test of M3: its recorded rows, the outputs the ledger holds the digests of"}
WHAT = ("a registered test of the further generations of design x's chain (instructions 26 and 27): its fourth, fifth "
        "and sixth models and two controls matched in compute, frozen, on the 1178 theorems of amendment 7 at 20,000 "
        "and 100,000 units a theorem; no section of set.mm is opened, no model has learned from these theorems, and "
        "amendment 7's five tests were run on them once")


def _sha(path: str) -> str:
    return R7._sha(path)


def model_state(test: str):
    if test in R7.TESTS:
        return R7.model_state(test)
    f, key = TESTS[test]
    with open(os.path.join(RUNS, f)) as fh:
        return json.load(fh)["generations"][key]["model_state"]


def same_as(test: str):
    """The earlier test of a model with the same state, or None."""
    mine = ledgers.digest(model_state(test))
    for other in EARLIER + tuple(TESTS):
        if other == test:
            return None
        if ledgers.digest(model_state(other)) == mine:
            return other
    return None


def spec() -> dict:
    """The test this driver runs, as the amendment must state it."""
    seven = json.load(open(R7.AMENDMENT))["registered"]
    return {"what": WHAT, "set.mm sha256": _sha(SETMM),
            "theorems": {"of": "amendment 7", "amendment_7_sha256": _sha(R7.AMENDMENT), "sections": seven["sections"]},
            "library": seven["library"], "budgets": list(BUDGETS),
            "tests": {t: {"record": f"rsi6/runs/{v[0]}", "key": v[1], "state_digest": ledgers.digest(model_state(t)),
                          "same_model_as": same_as(t)} for t, v in TESTS.items()},
            "T3": {"amendment": 7, "state_digest": ledgers.digest(R7.model_state("T3")),
                   "outputs_sha256": {str(b): [_sha(os.path.join(OUTPUTS_7, f"T3-{b}-{k}.json")) for k in range(PARTS)]
                                      for b in BUDGETS}},
            "code": {p: _sha(os.path.join(ROOT, p)) for p in CODE},
            "rules": RULES}


def registered(ledger) -> dict:
    """The amendment, checked against this driver, its record in the ledger, and amendment 7's driver and record."""
    R7.registered(ledger)
    amendment = json.load(open(AMENDMENT))
    if amendment["registered"] != spec():
        raise SystemExit("amendment_8.json and this driver do not state the same test")
    rec = ledger.select(type="amendment", amendment=NUMBER)
    if not rec or rec[-1]["record_sha256"] != _sha(AMENDMENT):
        raise SystemExit("the ledger does not hold amendment 8's record, or the file differs from the recorded one")
    return amendment


def search(db, model, budget: float, targets: list, say=None) -> tuple:
    """One attempt at each of ``targets`` with ``model`` frozen and every earlier statement as library: the loop of
    amendment 7's ``run``, statement for statement."""
    wanted = set(targets)
    lib, rows, proofs = Library(), [], {}
    for label in db.order:
        a = db.assertions[label]
        if a.typecode != "|-":
            continue
        e = entry(db, label)
        if label in wanted:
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
            if say:
                say(f"{len(rows)}/{len(wanted)} {label}: {'proved' if ok else '-'} ({sum(r['proved'] for r in rows)} so far)")
        if e is not None:
            lib.add(e)
    return rows, proofs


def run(test: str, budget: float, part: int, out: str) -> None:
    ledger = ledgers.Ledger(guard.MAIN)
    amendment = registered(ledger)
    if test not in TESTS or budget not in BUDGETS or part not in range(PARTS):
        raise SystemExit("not a registered test, budget or part")
    if same_as(test) is not None:
        raise SystemExit(f"{test} tests the model of {same_as(test)}: that test is its test")
    st = model_state(test)
    db, spans = R7.database()
    targets = R7.part_of(R7.test_theorems(db, spans), part)
    t0, c0 = time.time(), time.process_time()
    rows, proofs = search(db, XModel.from_state(st), budget, targets, lambda s: print(s, flush=True))
    record = {"amendment": NUMBER, "amendment_sha256": _sha(AMENDMENT), "spec_digest": ledgers.digest(amendment["registered"]),
              "test": test, "budget": budget, "part": part, "model_digest": ledgers.digest(st),
              "n": len(rows), "proved": sum(r["proved"] for r in rows), "units": sum(r["units"] for r in rows),
              "seconds": round(time.time() - t0, 1), "cpu_seconds": round(time.process_time() - c0, 1),
              "rows": rows, "proofs": proofs}
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    json.dump(record, open(out, "w"), indent=0)
    print(f"{test} at {budget}, part {part}: {record['proved']} of {record['n']}", flush=True)


def reading(got: dict, n: int) -> dict:
    """``got[(test, budget)]``: the set of theorems proved, for T3 and the five tests."""
    need = math.ceil(0.01 * n)
    out = {"n": n, "needed": need, "budgets": {}}
    for b in BUDGETS:
        def vs(x, y):
            return {"difference": len(got[(x, b)]) - len(got[(y, b)]), "gained": len(got[(x, b)] - got[(y, b)]),
                    "lost": len(got[(y, b)] - got[(x, b)])}

        def above(v):
            return v["difference"] >= need and v["gained"] > v["lost"]

        steps = {"T4_vs_T3": vs("T4", "T3"), "T5_vs_T4": vs("T5", "T4"), "T6_vs_T5": vs("T6", "T5")}
        v63, v6q, v6r = vs("T6", "T3"), vs("T6", "TQ6"), vs("T6", "TR")
        rules = {"a": all(v["difference"] >= 0 for v in steps.values()), "b": above(v63), "c": above(v6q), "d": above(v6r)}
        out["budgets"][str(b)] = dict({"proved": {t: len(got[(t, b)]) for t in ("T3",) + tuple(TESTS)}}, **steps,
                                      T6_vs_T3=v63, T6_vs_TQ6=v6q, T6_vs_TR=v6r, rules=rules, extension=all(rules.values()))
    for r in "abcd":
        out[f"{r}_holds"] = all(x["rules"][r] for x in out["budgets"].values())
    out["extension_holds"] = all(x["extension"] for x in out["budgets"].values())
    return out


def _joined(db, targets, folder: str, test: str, b: int, sd, check_spec: bool) -> tuple:
    """The parts of one test at one budget, checked: the registered theorems, and every proof by the kernel alone."""
    joined, shas = {"rows": [], "units": 0.0, "cpu_seconds": 0.0, "model_digest": None}, []
    for part in range(PARTS):
        path = os.path.join(folder, f"{test}-{b}-{part}.json")
        r = json.load(open(path))
        if check_spec and (r["spec_digest"] != sd or r["amendment"] != NUMBER):
            raise SystemExit(f"{path}: not this registered test")
        if r["test"] != test or r["budget"] != b or r["part"] != part:
            raise SystemExit(f"{path}: not this test, budget or part")
        if [x["label"] for x in r["rows"]] != R7.part_of(targets, part):
            raise SystemExit(f"{path}: not the registered theorems")
        for x in r["rows"]:
            if x["proved"]:
                try:
                    db.verify(x["label"], r["proofs"][x["label"]])
                except (Rejected, KeyError) as e:
                    raise SystemExit(f"{path}: the proof of {x['label']} is not accepted: {e}")
        joined["rows"] += r["rows"]
        joined["units"] += r["units"]
        joined["cpu_seconds"] += r["cpu_seconds"]
        joined["model_digest"] = r["model_digest"]
        shas.append(_sha(path))
    joined["n"] = len(joined["rows"])
    joined["proved"] = sum(x["proved"] for x in joined["rows"])
    return joined, shas


def record(folder: str, write: bool) -> None:
    ledger = ledgers.Ledger(guard.MAIN)
    if write:
        guard.single_writer(guard.MAIN)
    amendment = registered(ledger)
    sd = ledgers.digest(amendment["registered"])
    db, spans = R7.database()
    targets = R7.test_theorems(db, spans)
    results, shas, source = {}, {}, {}
    seven = {(r["test"], int(r["budget"])): r for r in ledger.select(type="proof_test", amendment=7)}
    for t in ("T3",) + tuple(TESTS):
        src = t if t == "T3" else (same_as(t) or t)
        source[t] = src
        for b in BUDGETS:
            if src in R7.TESTS:                      # a test amendment 7 ran: its outputs, as the ledger holds them
                joined, sh = _joined(db, targets, OUTPUTS_7, src, b, None, False)
                if sh != seven[(src, b)]["outputs_sha256"]:
                    raise SystemExit(f"{src} at {b}: the outputs of amendment 7 are not the ones its record holds")
            else:
                joined, sh = _joined(db, targets, folder, src, b, sd, True)
            if joined["model_digest"] != ledgers.digest(model_state(t)):
                raise SystemExit(f"{t} at {b}: the outputs are of another model")
            results[(t, b)], shas[(t, b)] = joined, sh
    out = reading({k: {x["label"] for x in r["rows"] if x["proved"]} for k, r in results.items()}, len(targets))
    out["same_model"] = {t: s for t, s in source.items() if s != t}
    print(json.dumps(out, indent=1))
    if not write:
        return
    if ledger.select(type="proof_reading", amendment=NUMBER):
        raise SystemExit("the reading of amendment 8 is already recorded")
    for (t, b), r in sorted(results.items()):
        if t == "T3":
            continue
        ledger.append({"type": "proof_test", "amendment": NUMBER, "test": t, "budget": b, "n": r["n"], "proved": r["proved"],
                       "units": r["units"], "cpu_seconds": r["cpu_seconds"], "model_digest": r["model_digest"],
                       "same_model_as": None if source[t] == t else source[t], "outputs_sha256": shas[(t, b)],
                       "labels_proved_digest": ledgers.digest(sorted(x["label"] for x in r["rows"] if x["proved"]))})
    ledger.append(dict({"type": "proof_reading", "amendment": NUMBER}, **out))


def plan() -> dict:
    jobs = [{"id": f"{t}-{b}-{k}", "module": "rsi6.experiments.test_proof_registered_8",
             "args": ["run", "--test", t, "--budget", str(b), "--part", str(k), "--out", f"run_out/{t}-{b}-{k}.json"]}
            for t in TESTS if same_as(t) is None for b in BUDGETS for k in range(PARTS)]
    return {"what": "Amendment 8 (rsi6/registry/amendment_8.json): the registered test of the further generations of design "
                    "x's chain, on the theorems of amendment 7. Each job runs one test at one budget on one half of the "
                    "test theorems and writes its output; nothing is written to the ledger on the runners. The outputs are "
                    "checked again (every proof by the kernel alone) and recorded in the ledger by `python -m "
                    "rsi6.experiments.test_proof_registered_8 record`. CPU is not compared across jobs.",
            "tests": ["rsi6.tests.test_typed", "rsi6.tests.test_registered_8"], "fetch": ["setmm"], "jobs": jobs}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("spec", "plan", "register", "run", "check", "record"))
    ap.add_argument("--test", default=None)
    ap.add_argument("--budget", type=float, default=None)
    ap.add_argument("--part", type=int, default=0)
    ap.add_argument("--out", default=None)
    ap.add_argument("--dir", default=None)
    args = ap.parse_args()
    sys.setrecursionlimit(20000)
    if args.stage == "spec":
        print(json.dumps(spec(), indent=1))
    elif args.stage == "plan":
        print(json.dumps(plan(), indent=1))
    elif args.stage == "register":
        guard.single_writer(guard.MAIN)
        ledger = ledgers.Ledger(guard.MAIN)
        R7.registered(ledger)
        amendment = json.load(open(AMENDMENT))
        if amendment["registered"] != spec():
            raise SystemExit("amendment_8.json and this driver do not state the same test")
        rec = guard.amendment(ledger, NUMBER, WHAT)
        print("amendment 8 recorded:", rec["idx"], rec["record_sha256"])
    elif args.stage == "run":
        run(args.test, float(args.budget), args.part, args.out)
    else:
        record(args.dir, write=args.stage == "record")


if __name__ == "__main__":
    main()
