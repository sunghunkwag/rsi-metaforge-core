"""A train part that moves on (design m), in development (2026-12-01, instructions 26 and 27).

Design x's search, model and improver, unchanged (``rsi6/learner/typed.py``, ``rsi6/learner/design_x.py``). What
changes is what a chain learns from and when. Design p's chain goes through one train part again and again and is
tested, frozen, elsewhere. This chain goes through the sections in the database's order once, and learns as it goes:

* **First sight.** The theorems of a section are taken in blocks of ``K``. Every theorem of a block gets one attempt of
  ``B`` units with the model frozen, the library every earlier statement (arm C; the kept sections excepted, as in
  design p's tests). The model was made from the chain's own proofs of everything before the block. What is proved
  at first sight is the measurement: no model has learned from a theorem when it is first met.
* **Learning.** After a block, the model is made again by design x's improver from every proof the chain has.
* **Coming back.** When a section ends, its theorems not yet proved get another attempt with the model as it then
  is, and the model is made again; up to ``G`` times, while a pass proves something.

``control`` is the same walk for a search that never uses what is learned: a block's theorems get one attempt with
nothing learned and ``(1 + G) * B`` units (what the chain may spend on a theorem), and a model is made from those
proofs. Before that, the model made from its earlier proofs is tested on the block, frozen, with ``B`` units: its
first sight. It asks whether a search that uses its model makes a better next model than one that does not.

``--tests`` lists frozen tests run after a chain: ``i:j:budget`` is the model as it was before section ``i`` on the
theorems of section ``j``. Sections: 0 Tarski's system S2, 1 the auxiliary axiom schemes, 2 uniqueness, 3 the start
of set theory.

The plan is ``rsi6/results/design_m_20261201/PLAN.md``, committed before the runs.

    python -m rsi6.experiments.dev_proof_m chain --out run_out/m-chain.json --state run_out/m-chain-state.json.gz \
        --tests 1:2:20000,1:3:20000,2:3:20000,2:2:100000,3:3:100000
    python -m rsi6.experiments.dev_proof_m control --out run_out/m-control.json --state run_out/m-control-state.json.gz
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import multiprocessing
import os
import sys
import time

from rsi6.experiments import dev_proof_p as P
from rsi6.experiments.dev_proof_depth import SETMM
from rsi6.experiments.dev_proof_g import _plain
from rsi6.experiments.pred_sections import ranges, zf_ranges, zf_text
from rsi6.kernel.metamath import Database, Rejected
from rsi6.kernel.problem import Meter
from rsi6.learner.design_x import XModel, make
from rsi6.learner.typed import TypedXProver, entry, library_c

K, B, G = 50, 20000.0, 2
NAMES = ("Tarski's system S2", "the auxiliary axiom schemes", "uniqueness and unique existence", "the start of set theory")


class World:
    """The development sections in the database's order, their theorems, and the statements a search may use."""

    def __init__(self, sections=None):
        with open(SETMM, "rb") as f:
            raw = f.read()
        text = raw.decode()
        r, zr = ranges(text), zf_ranges(text)
        self.sha = hashlib.sha256(raw).hexdigest()
        self.db = Database.read(zf_text(text))
        self.kept = [tuple(x) for x in zr["kept"]]
        s = r["section_starts"]
        spans = [(s[0], s[1]), (s[1], s[2]), (s[2], r["dev"][1]), tuple(zr["zf_dev"])]
        self.sections = sections if sections is not None else list(zip(NAMES, spans))
        self.full = library_c(self.db, len(self.db.order), skip=self.kept)
        self.theorems = []
        for _, (lo, hi) in self.sections:
            self.theorems.append([l for l in self.db.order[lo:hi] if self.db.assertions[l].kind == "p"
                                  and self.db.assertions[l].typecode == "|-" and entry(self.db, l) is not None])

    def library(self, label: str):
        """Every earlier statement the typed search can use, the kept sections excepted, as ``Library.add`` builds it."""
        return P.earlier(self.full, self.db.assertions[label].index)


_JOB = None        # (world, model, budget) of the pass in hand; set before the workers are forked


def _attempt(label: str) -> dict:
    world, model, budget = _JOB
    prover = TypedXProver(world.db, world.library(label), model, record=True)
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


def attempts(world: World, labels: list, model: XModel, budget: float, workers: int) -> list:
    """One attempt at each theorem with ``model`` frozen; the rows in the order of ``labels``. An attempt depends on
    nothing another attempt of the pass does, so the workers change the time and not the rows."""
    global _JOB
    _JOB = (world, model, budget)
    try:
        if workers > 1 and len(labels) > 1:
            with multiprocessing.get_context("fork").Pool(workers) as pool:
                return pool.map(_attempt, labels, chunksize=1)
        return [_attempt(l) for l in labels]
    finally:
        _JOB = None


def _cpu() -> float:
    t = os.times()
    return t.user + t.system + t.children_user + t.children_system


def _made(world: World, state: dict) -> dict:
    """Design x's improver on every proof the chain has, the theorems in the database's order."""
    index = world.db.assertions
    events = [(c, k, l) for l in sorted(state["events"], key=lambda x: index[x].index) for c, k in state["events"][l]]
    return make(events).state()


def fresh(mode: str, k: int, budget: float, revisits: int) -> dict:
    return {"mode": mode, "K": k, "B": budget, "G": revisits, "cursor": [0, "first", 0], "events": {}, "proofs": {},
            "first": {}, "model_state": XModel().state(), "snapshots": [], "passes": [], "units": 0.0}


def walk(world: World, state: dict, workers: int = 1, save=None, say=None, stop_after: int | None = None) -> dict:
    """Go on from ``state['cursor']`` to the end of the sections (or for ``stop_after`` passes)."""
    k, budget, revisits, guided = state["K"], state["B"], state["G"], state["mode"] == "chain"
    made = 0
    while state["cursor"][0] < len(world.sections) and (stop_after is None or made < stop_after):
        s, phase, i = state["cursor"]
        labels = world.theorems[s]
        if phase == "first" and i == 0 and len(state["snapshots"]) == s:
            state["snapshots"].append({"before": world.sections[s][0], "model_state": state["model_state"],
                                       "proofs": len(state["proofs"]), "units": state["units"]})
        model = XModel.from_state(state["model_state"])
        t0, c0 = time.time(), _cpu()
        row = {"section": s, "phase": phase, "i": i, "observers": len(model.specs)}
        if phase == "first":
            block = labels[i * k:(i + 1) * k]
            rows = attempts(world, block, model, budget, workers)
            for x in rows:
                state["first"][x["label"]] = {"proved": x["proved"], "units": x["units"], "bits": x["bits"],
                                              "refused": x["refused"], "proof": x["proof"]}
            units = sum(x["units"] for x in rows)
            row.update(attempted=len(block), first_sight=sum(x["proved"] for x in rows))
            if not guided:               # the search that learns nothing: its own attempts, with what the chain may spend
                rows = attempts(world, block, XModel(), (1 + revisits) * budget, workers)
                units += sum(x["units"] for x in rows)
            state["cursor"] = [s, "first", i + 1] if (i + 1) * k < len(labels) else [s, "revisit", 0]
        else:
            todo = [l for l in labels if l not in state["proofs"]]
            if not guided or i >= revisits or not todo:
                state["cursor"] = [s + 1, "first", 0]
                continue
            rows = attempts(world, todo, model, budget, workers)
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
            state["model_state"] = _made(world, state)
            row.update(improver_seconds=round(time.time() - t, 1), observers_after=len(state["model_state"]["specs"]),
                       events=sum(len(v) for v in state["events"].values()))
        row.update(seconds=round(time.time() - t0, 1), cpu_seconds=round(_cpu() - c0, 1))
        state["passes"].append(row)
        made += 1
        if say:
            say(json.dumps(row))
        if save:
            save(state)
    return state


def report(world: World, state: dict) -> dict:
    """What a walk measured: per section, what was proved at first sight and what the chain holds at the end."""
    out = []
    for s, (name, span) in enumerate(world.sections):
        labels = [l for l in world.theorems[s] if l in state["first"]]
        if not labels:
            continue
        out.append({"section": name, "theorems": len(world.theorems[s]), "met": len(labels),
                    "first_sight": sum(state["first"][l]["proved"] for l in labels),
                    "held_at_the_end": sum(1 for l in world.theorems[s] if l in state["proofs"])})
    return {"sections": out, "units": state["units"], "proofs": len(state["proofs"]),
            "events": sum(len(v) for v in state["events"].values()), "observers": len(state["model_state"]["specs"])}


def frozen_test(world: World, state: dict, before: int, section: int, budget: float, workers: int) -> dict:
    model = XModel.from_state(state["snapshots"][before]["model_state"])
    t0, c0 = time.time(), _cpu()
    rows = attempts(world, world.theorems[section], model, budget, workers)
    return {"model_before": world.sections[before][0], "section": world.sections[section][0], "budget": budget,
            "of": len(rows), "proved": sum(x["proved"] for x in rows), "units": sum(x["units"] for x in rows),
            "seconds": round(time.time() - t0, 1), "cpu_seconds": round(_cpu() - c0, 1),
            "rows": [{"label": x["label"], "proved": x["proved"], "units": x["units"], "bits": x["bits"],
                      "refused": x["refused"], "proof": x["proof"]} for x in rows]}


def load_state(path: str) -> dict:
    with gzip.open(path, "rt") as f:
        return json.load(f)


def save_state(path: str, state: dict) -> None:
    with gzip.open(path + ".part", "wt") as f:
        json.dump(state, f, separators=(",", ":"))
    os.replace(path + ".part", path)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("chain", "control"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--state", default=None, help="where the walk is written after every pass (resumed from if it exists)")
    ap.add_argument("--tests", default="", help="chain: frozen tests after the walk, i:j:budget separated by commas")
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    args = ap.parse_args()
    sys.setrecursionlimit(20000)
    for path in (args.out, args.state):
        if path and os.path.dirname(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
    world = World()
    say = lambda s: print(s, flush=True)
    if args.state and os.path.exists(args.state):
        state = load_state(args.state)
        if (state["mode"], state["K"], state["B"], state["G"]) != (args.stage, K, B, G):
            raise SystemExit("the state is of another walk")
        say(f"resumed at {state['cursor']} with {len(state['proofs'])} proofs")
    else:
        state = fresh(args.stage, K, B, G)
    walk(world, state, args.workers, (lambda st: save_state(args.state, st)) if args.state else None, say)
    out = {"stage": args.stage, "design": "m: a train part that moves on", "set.mm sha256": world.sha,
           "sections": [{"name": n, "span": list(sp), "theorems": len(t)} for (n, sp), t in zip(world.sections, world.theorems)],
           "kept": [list(x) for x in world.kept], "K": state["K"], "B": state["B"], "G": state["G"], "workers": args.workers,
           "report": report(world, state), "passes": state["passes"], "snapshots": state["snapshots"],
           "model_state": state["model_state"], "first": state["first"], "proofs": state["proofs"], "tests": []}
    json.dump(out, open(args.out, "w"), indent=0)
    say(json.dumps(out["report"]))
    for spec in filter(None, args.tests.split(",")):
        i, j, budget = spec.split(":")
        t = frozen_test(world, state, int(i), int(j), float(budget), args.workers)
        out["tests"].append(t)
        say(f"the model before {t['model_before']} on {t['section']} at {t['budget']:.0f}: {t['proved']} of {t['of']}")
        json.dump(out, open(args.out, "w"), indent=0)


if __name__ == "__main__":
    main()
