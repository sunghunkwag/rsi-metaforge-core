"""Development: does what design w learns carry to sections it never read, and does it compound? (2026-11-29)

The two halves of the hypothesis of the README, asked in development of the model of design w
(``rsi6/learner/design_w.py``). The rules that read the result are in
``rsi6/results/design_w_20261129/PLAN.md``, committed before the runs.

**Train part**: the first section of the pool (implication and negation: every theorem before the
section "Logical equivalence"). **Test part**: the rest of the pool. No model is made from the test
part.

A *generation* searches the train part with the model it is handed, frozen, one attempt per
theorem, its library the axioms and what it proved itself; the model it hands on is made from its
own accepted proofs and nothing else.

* generation 1 searches with nothing learned (every candidate of a goal costs the same);
  ``M1`` is made from its proofs.
* generation 2 searches with ``M1``; ``M2`` is made from its proofs. Generation 3 likewise.
* the control ``Q`` is generation 1 with the budget of the three generations together.

A *test* runs a frozen model over the test part, one attempt per theorem, with the library of arm C
of the depth measurement (the axioms and every earlier theorem of the database, statements only):
what is measured is the search with its model, not a library it built.

    python -m rsi6.experiments.dev_proof_w_gen train --out chain.json
    python -m rsi6.experiments.dev_proof_w_gen test --chain chain.json --key M1 --out t1.json
    python -m rsi6.experiments.dev_proof_w_gen test --key none --out t0.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time

from rsi6.experiments.dev_proof_depth import SETMM, pool_text
from rsi6.experiments.dev_proof_w import Attempts, theorems
from rsi6.kernel.metamath import Database, Rejected
from rsi6.kernel.problem import Meter
from rsi6.learner.design_w import GuidedProver, Model
from rsi6.learner.prover import Library

TEST_FROM = "\n  Logical equivalence\n"


def split(text: str) -> int:
    """How many assertions of the pool belong to the train part."""
    k = text.find(TEST_FROM)
    if k < 0:
        raise RuntimeError("the start of the test part is not where the plan says it is")
    return len(Database.read(text[:text.rfind("$(", 0, k)]).order)


def generation(db, cut: int, guide: Model, budget: float) -> dict:
    """One generation on the train part: search with ``guide`` (frozen); a new model from its own proofs."""
    made = Model()
    lib, proved, rejected, units, t0, c0 = Library(), [], [], 0.0, time.time(), time.process_time()
    n = 0
    for label, a, e in theorems(db):
        if a.index >= cut:
            break
        if e is None:
            continue
        if a.kind == "a":
            lib.add(e)
            continue
        n += 1
        meter = Meter(budget)
        prover = GuidedProver(db, lib, guide)
        proof = prover.prove(label, meter)
        units += meter.used
        ok = False
        if proof is not None:
            try:
                ok = db.verify(label, proof)
            except Rejected as x:
                rejected.append({"label": label, "reason": str(x)})
        if ok:
            made.learn(prover.events)
            proved.append(label)
            lib.add(e)
    return {"theorems": n, "proved": len(proved), "labels": proved, "units": units, "rejected": rejected,
            "seconds": round(time.time() - t0, 1), "cpu_seconds": round(time.process_time() - c0, 1),
            "events": made.events, "model_state": made.state()}


def run_test(db, cut: int, model, budget: float, limit: int | None) -> dict:
    attempt = Attempts(db, model, learn=False)
    lib, rows, t0, c0 = Library(), [], time.time(), time.process_time()
    for label, a, e in theorems(db):
        if e is None:
            continue
        if a.kind == "p" and a.index >= cut:
            if limit is not None and len(rows) >= limit:
                break
            ok, used, _, bits = attempt(label, budget, lib)
            rows.append({"label": label, "proved": ok, "units": used, "bits": bits})
        lib.add(e)
    return {"budget": budget, "of": len(rows), "proved": sum(1 for r in rows if r["proved"]),
            "units": sum(r["units"] for r in rows), "rejected": attempt.rejected,
            "seconds": round(time.time() - t0, 1), "cpu_seconds": round(time.process_time() - c0, 1), "rows": rows}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("train", "control", "test"))
    ap.add_argument("--budget", type=float, default=50000)
    ap.add_argument("--generations", type=int, default=3)
    ap.add_argument("--chain", default=None, help="test: a file written by train or control")
    ap.add_argument("--key", default="none", help="test: M1, M2, ..., Q; none: nothing learned; depth: the prover unchanged")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    sys.setrecursionlimit(20000)
    raw = open(SETMM, "rb").read()
    text = pool_text(raw.decode())
    db = Database.read(text)
    cut = split(text)
    out = {"stage": args.stage, "budget": args.budget, "set.mm sha256": hashlib.sha256(raw).hexdigest(),
           "test_from": TEST_FROM.strip(), "train_assertions": cut}
    if args.stage == "train":
        guide, out["generations"] = Model(use=()), {}
        for g in range(1, args.generations + 1):
            res = generation(db, cut, guide, args.budget)
            out["generations"][f"M{g}"] = res
            print(f"generation {g}: {res['proved']} of {res['theorems']} proved, {res['units']:.0f} units, "
                  f"{res['events']} events, {res['seconds']} s", flush=True)
            guide = Model.from_state(res["model_state"])
            json.dump(out, open(args.out, "w"), indent=0)
    elif args.stage == "control":
        res = generation(db, cut, Model(use=()), args.budget * args.generations)
        out["generations"] = {"Q": res}
        print(f"control Q: {res['proved']} of {res['theorems']} proved, {res['units']:.0f} units, {res['events']} events, "
              f"{res['seconds']} s", flush=True)
        json.dump(out, open(args.out, "w"), indent=0)
    else:
        if args.key == "depth":
            model = None
        elif args.key == "none":
            model = Model(use=())
        else:
            model = Model.from_state(json.load(open(args.chain))["generations"][args.key]["model_state"])
        out.update({"key": args.key})
        out.update(run_test(db, cut, model, args.budget, args.limit))
        print(f"test with {args.key}: {out['proved']} of {out['of']}, {out['units']:.0f} units, {out['seconds']} s "
              f"({out['cpu_seconds']} CPU)", flush=True)
        json.dump(out, open(args.out, "w"), indent=0)


if __name__ == "__main__":
    main()
