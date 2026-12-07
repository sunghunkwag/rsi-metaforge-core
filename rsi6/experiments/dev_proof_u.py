"""Design u in development: design m's walk with a memory of what the chain's own proofs used (2026-12-01).

The walk is design m's (``dev_proof_m.py``: first sight in blocks of ``K`` with ``B`` units, the model made again
after every block from every proof the chain holds, coming back at the end of a section up to ``G`` times; the
control whose search uses nothing it learned). The learner is ``rsi6/learner/design_u.py``: design x with one more
candidate primitive, ``used``, read from the chain's own proofs so far. The plan is
``rsi6/results/design_u_20261201/PLAN.md``, committed before the runs.

``--kit x`` runs the same code with design x itself (no memory): it must give design m's walk, row for row
(``rsi6/tests/test_design_u.py``), so that what differs between the two designs is the learner and nothing else.

A search that uses nothing it learned (the control's own attempts, and a chain's first block) still *records* the
levels of ``used`` its memory gives the candidates: it has no observers, so its order does not depend on them, and
the model made from its proofs can then choose ``used`` like any other observer.

    python -m rsi6.experiments.dev_proof_u chain --out run_out/u-chain.json --state run_out/u-chain-state.json.gz \
        --tests 1:2:20000,1:3:20000,2:3:20000,2:2:100000,3:3:100000
    python -m rsi6.experiments.dev_proof_u control --out run_out/u-control.json --state run_out/u-control-state.json.gz
"""
from __future__ import annotations

import argparse
import json
import multiprocessing
import os
import sys
import time

from rsi6.experiments import dev_proof_m as M
from rsi6.experiments.dev_proof_g import _plain
from rsi6.kernel.metamath import Rejected
from rsi6.kernel.problem import Meter
from rsi6.learner import design_u as U
from rsi6.learner.design_x import XModel, make
from rsi6.learner.typed import TypedXProver

K, B, G = M.K, M.B, M.G


class KitX:
    """Design x, as design m walks with it."""
    name = "x"

    def model(self, state: dict):
        return XModel.from_state(state["model_state"])

    def nothing(self, state: dict):
        return XModel()

    def prover(self, db, library, model):
        return TypedXProver(db, library, model, record=True)

    def made(self, world, events: list, state: dict) -> dict:
        return make(events).state()

    def first(self) -> dict:
        return XModel().state()


class KitU:
    """Design u: the larger grammar, and the memory of what the chain's proofs used."""
    name = "u"

    def model(self, state: dict):
        return U.UModel.from_state(state["model_state"])

    def nothing(self, state: dict):
        return U.UModel(usage=state["model_state"].get("usage"))

    def prover(self, db, library, model):
        return U.UProver(db, library, model, record=True)

    def made(self, world, events: list, state: dict) -> dict:
        return U.make(events, U.usage(world.db, state["proofs"])).state()

    def first(self) -> dict:
        return U.UModel().state()


KITS = {"x": KitX, "u": KitU}
_JOB = None        # (world, kit, model, budget) of the pass in hand; set before the workers are forked


def _attempt(label: str) -> dict:
    world, kit, model, budget = _JOB
    prover = kit.prover(world.db, world.library(label), model)
    meter = Meter(budget)
    proof = prover.prove(label, meter)
    ok = False
    if proof is not None:
        try:
            ok = world.db.verify(label, proof)
        except Rejected:
            ok = False
    return {"label": label, "proved": ok, "units": meter.used, "refused": prover.rejected,
            "bits": round(prover.bits, 3) if ok else None, "proof": list(proof) if ok else None,
            "events": [[_plain(c), int(k)] for c, k in prover.events] if ok else []}


def attempts(world, kit, labels: list, model, budget: float, workers: int) -> list:
    global _JOB
    _JOB = (world, kit, model, budget)
    try:
        if workers > 1 and len(labels) > 1:
            with multiprocessing.get_context("fork").Pool(workers) as pool:
                return pool.map(_attempt, labels, chunksize=1)
        return [_attempt(l) for l in labels]
    finally:
        _JOB = None


def fresh(kit, mode: str, k: int, budget: float, revisits: int) -> dict:
    return dict(M.fresh(mode, k, budget, revisits), model_state=kit.first(), kit=kit.name)


def _made(world, kit, state: dict) -> dict:
    index = world.db.assertions
    events = [(c, k, l) for l in sorted(state["events"], key=lambda x: index[x].index) for c, k in state["events"][l]]
    return kit.made(world, events, state)


def walk(world, kit, state: dict, workers: int = 1, save=None, say=None, stop_after: int | None = None) -> dict:
    """``dev_proof_m.walk``, statement for statement, with the learner taken from ``kit``."""
    k, budget, revisits, guided = state["K"], state["B"], state["G"], state["mode"] == "chain"
    made = 0
    while state["cursor"][0] < len(world.sections) and (stop_after is None or made < stop_after):
        s, phase, i = state["cursor"]
        labels = world.theorems[s]
        if phase == "first" and i == 0 and len(state["snapshots"]) == s:
            state["snapshots"].append({"before": world.sections[s][0], "model_state": state["model_state"],
                                       "proofs": len(state["proofs"]), "units": state["units"]})
        model = kit.model(state)
        t0, c0 = time.time(), M._cpu()
        row = {"section": s, "phase": phase, "i": i, "observers": len(model.specs)}
        if phase == "first":
            block = labels[i * k:(i + 1) * k]
            rows = attempts(world, kit, block, model, budget, workers)
            for x in rows:
                state["first"][x["label"]] = {"proved": x["proved"], "units": x["units"], "bits": x["bits"],
                                              "refused": x["refused"], "proof": x["proof"]}
            units = sum(x["units"] for x in rows)
            row.update(attempted=len(block), first_sight=sum(x["proved"] for x in rows))
            if not guided:
                rows = attempts(world, kit, block, kit.nothing(state), (1 + revisits) * budget, workers)
                units += sum(x["units"] for x in rows)
            state["cursor"] = [s, "first", i + 1] if (i + 1) * k < len(labels) else [s, "revisit", 0]
        else:
            todo = [l for l in labels if l not in state["proofs"]]
            if not guided or i >= revisits or not todo:
                state["cursor"] = [s + 1, "first", 0]
                continue
            rows = attempts(world, kit, todo, model, budget, workers)
            units = sum(x["units"] for x in rows)
            row.update(attempted=len(todo))
            state["cursor"] = [s, "revisit", i + 1] if any(x["proved"] for x in rows) else [s + 1, "first", 0]
        new = [x for x in rows if x["proved"] and x["label"] not in state["proofs"]]
        for x in new:
            state["proofs"][x["label"]] = x["proof"]
            state["events"][x["label"]] = x["events"]
        state["units"] += units
        row.update(new=len(new), proofs=len(state["proofs"]), units=units, units_so_far=state["units"])
        if new:
            t = time.time()
            state["model_state"] = _made(world, kit, state)
            row.update(improver_seconds=round(time.time() - t, 1), observers_after=len(state["model_state"]["specs"]),
                       events=sum(len(v) for v in state["events"].values()))
        row.update(seconds=round(time.time() - t0, 1), cpu_seconds=round(M._cpu() - c0, 1))
        state["passes"].append(row)
        made += 1
        if say:
            say(json.dumps(row))
        if save:
            save(state)
    return state


def frozen_test(world, kit, state: dict, before: int, section: int, budget: float, workers: int) -> dict:
    model = kit.model({"model_state": state["snapshots"][before]["model_state"]})
    t0, c0 = time.time(), M._cpu()
    rows = attempts(world, kit, world.theorems[section], model, budget, workers)
    return {"model_before": world.sections[before][0], "section": world.sections[section][0], "budget": budget,
            "of": len(rows), "proved": sum(x["proved"] for x in rows), "units": sum(x["units"] for x in rows),
            "seconds": round(time.time() - t0, 1), "cpu_seconds": round(M._cpu() - c0, 1),
            "rows": [{"label": x["label"], "proved": x["proved"], "units": x["units"], "bits": x["bits"],
                      "refused": x["refused"], "proof": x["proof"]} for x in rows]}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("chain", "control"))
    ap.add_argument("--kit", choices=sorted(KITS), default="u")
    ap.add_argument("--out", required=True)
    ap.add_argument("--state", default=None, help="where the walk is written after every pass (resumed from if it exists)")
    ap.add_argument("--tests", default="", help="chain: frozen tests after the walk, i:j:budget separated by commas")
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    args = ap.parse_args()
    sys.setrecursionlimit(20000)
    for path in (args.out, args.state):
        if path and os.path.dirname(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
    world, kit = M.World(), KITS[args.kit]()
    say = lambda s: print(s, flush=True)
    if args.state and os.path.exists(args.state):
        state = M.load_state(args.state)
        if (state["mode"], state["K"], state["B"], state["G"], state["kit"]) != (args.stage, K, B, G, kit.name):
            raise SystemExit("the state is of another walk")
        say(f"resumed at {state['cursor']} with {len(state['proofs'])} proofs")
    else:
        state = fresh(kit, args.stage, K, B, G)
    walk(world, kit, state, args.workers, (lambda st: M.save_state(args.state, st)) if args.state else None, say)
    usage = state["model_state"].get("usage", {})
    out = {"stage": args.stage, "design": {"x": "m: a train part that moves on", "u": "u: design m with a memory of what its proofs used"}[kit.name],
           "set.mm sha256": world.sha,
           "sections": [{"name": n, "span": list(sp), "theorems": len(t)} for (n, sp), t in zip(world.sections, world.theorems)],
           "kept": [list(x) for x in world.kept], "K": state["K"], "B": state["B"], "G": state["G"], "workers": args.workers,
           "report": M.report(world, state), "passes": state["passes"], "snapshots": state["snapshots"],
           "model_state": state["model_state"], "first": state["first"], "proofs": state["proofs"], "tests": [],
           "memory": {"statements_used": len(usage), "most_used": sorted(usage.items(), key=lambda x: (-x[1], x[0]))[:20]}}
    json.dump(out, open(args.out, "w"), indent=0)
    say(json.dumps(out["report"]))
    for spec in filter(None, args.tests.split(",")):
        i, j, budget = spec.split(":")
        t = frozen_test(world, kit, state, int(i), int(j), float(budget), args.workers)
        out["tests"].append(t)
        say(f"the model before {t['model_before']} on {t['section']} at {t['budget']:.0f}: {t['proved']} of {t['of']}")
        json.dump(out, open(args.out, "w"), indent=0)


if __name__ == "__main__":
    main()
