"""Development: design z, design x's generations with design y's improver where the record represents its kinds
(2026-11-29).

Everything is design x's (``dev_proof_x.py``) except the improver, which is design z's
(``rsi6/learner/design_z.py``): a kind (a section of the train part) counts when the generation proved at least
half of its theorems. The plan is ``rsi6/results/design_z_20261129/PLAN.md``, committed before the runs.

The model a generation hands on is the one its record stores (``XModel.from_state``), so that a chain can be
taken up again from its record. ``--reuse G=PATH`` takes generation G's search from a file written by an earlier
run of the same search (its record, events and proofs, and the state of the model it was searched with); it is
used only if that model is the one this chain hands to generation G, and refused otherwise.

    python -m rsi6.experiments.dev_proof_z train --out z-chain.json --proofs z-chain-proofs.json
    python -m rsi6.experiments.dev_proof_x test --chain y-chain.json --key M2 --budget 20000 --out t2.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pickle
import sys
import time

from rsi6.experiments.dev_proof_depth import SETMM, pool_text
from rsi6.experiments.dev_proof_gate import ALLOWANCE, FIRST
from rsi6.experiments.dev_proof_w import theorems
from rsi6.experiments.dev_proof_x import SECTIONS, TEST_FROM, bank, split
from rsi6.kernel.metamath import Database
from rsi6.learner.design_x import XModel
from rsi6.learner.design_y import MIN_EVENTS
from rsi6.learner.design_z import COVER, make


def same(a: dict, b: dict) -> bool:
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("train",))
    ap.add_argument("--generations", type=int, default=3)
    ap.add_argument("--out", required=True)
    ap.add_argument("--proofs", default=None)
    ap.add_argument("--reuse", action="append", default=[], help="G=PATH: generation G's search from PATH")
    ap.add_argument("--keep", default=None, help="a directory to write every generation's search to (for --reuse)")
    args = ap.parse_args()
    sys.setrecursionlimit(20000)
    raw = open(SETMM, "rb").read()
    text = pool_text(raw.decode())
    db = Database.read(text)
    cut = split(text)
    readable = [label for label, a, e in theorems(db) if e is not None and a.kind == "p" and a.index < cut]
    kind_of = {}
    for k, (_, lo, hi) in enumerate(SECTIONS):
        for label in readable[lo:hi]:
            kind_of[label] = k
    reuse = dict(x.split("=", 1) for x in args.reuse)
    for path in (args.out, args.proofs):
        if path and os.path.dirname(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
    out = {"stage": args.stage, "design": "z", "cover": COVER, "set.mm sha256": hashlib.sha256(raw).hexdigest(),
           "test_from": TEST_FROM.strip(), "train_assertions": cut, "min_events_per_kind": MIN_EVENTS,
           "generations": {}}
    proofs, log = {}, (lambda s: print(s, flush=True))
    guide = XModel()
    for g in range(1, args.generations + 1):
        key = f"M{g}"
        taken = None
        if str(g) in reuse:
            saved = pickle.load(open(reuse[str(g)], "rb"))
            if same(saved["guide_state"], guide.state()):
                taken = saved
                log(f"{key}: the search is taken from {reuse[str(g)]} (searched with the same model)")
            else:
                log(f"{key}: {reuse[str(g)]} was searched with another model; searching")
        if taken is None:
            rec, events, pr = bank(db, cut, guide, ALLOWANCE, FIRST)
            if args.keep:
                os.makedirs(args.keep, exist_ok=True)
                pickle.dump({"record": rec, "events": events, "proofs": pr, "guide_state": guide.state()},
                            open(os.path.join(args.keep, f"z-gen{g}.pkl"), "wb"), protocol=5)
        else:
            rec, events, pr = taken["record"], taken["events"], taken["proofs"]
        rec["search_taken_from_an_earlier_run"] = taken is not None
        kinds = [kind_of[t] for _, _, t in events]
        rec["events_per_kind"] = [kinds.count(k) for k in range(len(SECTIONS))]
        coverage = {k: rec["per_section"][name] / (hi - lo) for k, (name, lo, hi) in enumerate(SECTIONS)}
        rec["coverage_per_kind"] = [round(coverage[k], 4) for k in range(len(SECTIONS))]
        t = time.time()
        made = make(events, kinds, coverage, start=guide.specs, log=log)
        rec["improver_seconds"] = round(time.time() - t, 1)
        rec["model_state"] = made.state()
        out["generations"][key] = rec
        proofs[key] = pr
        log(f"{key}: {rec['proved']} of {rec['theorems']} {rec['per_section']}, impbi {rec['impbi']}, biimp "
            f"{rec['biimp']}; {rec['spent_total']:.0f} units; events per kind {rec['events_per_kind']}; "
            f"model with {len(made.specs)} observers, l2 {made.l2}")
        json.dump(out, open(args.out, "w"), indent=0)
        if args.proofs:
            json.dump({"set.mm sha256": out["set.mm sha256"], "proofs": proofs}, open(args.proofs, "w"), indent=0)
        guide = XModel.from_state(made.state())


if __name__ == "__main__":
    main()
