"""Track R: the harness that runs a version of the builder B (fixed machinery; read-only to every version).

``generation`` runs one pass of the chain on the train part: the builder's curriculum says which theorems to attempt,
in what order and with what units, within the pass's allowance; the search is design x's typed search
(``rsi6/learner/typed.py``) with the builder's model and spending; the kernel decides every proof. ``build`` hands the
record of every pass so far to the builder and returns the next model. ``test`` runs a model on a panel, one attempt
per theorem in database order, with every earlier statement of the development text in the library (the protocol of
design x's development panel). Units are the prover's; CPU-seconds are measured for every pass.

With the starting builder B0 (``versions/B``, design x's builder) and M6, ``generation`` and ``test`` reproduce
generation 7 of arm I of ``rsi6/results/countermodels_20261213/`` (192 of 354 train theorems, 602 events, the same
model) and its test (318 of 504): ``rsi6/results/track_r/`` records the check.
"""
from __future__ import annotations

import json
import os
import time

from rsi6.experiments.dev_proof_p import base_library, earlier, typed_theorems
from rsi6.experiments.pred_sections import dev_text, ranges
from rsi6.kernel.metamath import Database, Rejected
from rsi6.kernel.problem import Meter
from rsi6.learner import design_x as X
from rsi6.learner.typed import TypedXProver
from rsi6.improver import panels

SCHEMA = {"cand": dict(X.CAND), "goal": dict(X.GOAL)}
M6_FILE = os.path.join(panels.PACKAGE, "runs", "dev-proof-g-chain.json")
M6_SHA256 = "1f186b963695aa60c9480c912fd3b097cffe52f823f638eba5a357d7b89ecb20"
GEN_UNITS = 20000.0            # the allowance of a generation is GEN_UNITS times the train part's theorems


def m6_state() -> dict:
    import hashlib
    with open(M6_FILE) as h:
        st = json.load(h)["generations"]["M6"]["model_state"]
    if hashlib.sha256(json.dumps(st, sort_keys=True).encode()).hexdigest() != M6_SHA256:
        raise RuntimeError("M6 is not the model amendment 8 left")
    return st


class World:
    """What the harness reads before any version runs: the development text of set.mm, its ranges, the train part
    and the development panel."""

    def __init__(self):
        text = panels.setmm_text()
        self.r = ranges(text)
        self.db = Database.read(dev_text(text))
        lo, hi = self.r["dev"][0], self.r["section_starts"][1]
        self.train = []
        for label, a, e in typed_theorems(self.db, lo, hi):
            if e is not None and a.kind == "p":
                self.train.append({"label": label, "index": a.index, "hyps": len(e.hyps), "size": _size(e.concl),
                                   "pool": False})
        self.pool = []
        for label, a, e in typed_theorems(self.db, 0, self.r["kept"][0]):
            if e is not None and a.kind == "p":
                self.pool.append({"label": label, "index": a.index, "hyps": len(e.hyps), "size": _size(e.concl),
                                  "pool": True})
        self.dev_panel = panels.dev_panel()
        self.m6 = m6_state()


def _size(t) -> int:
    return 1 + sum(_size(c) for c in t[1:]) if isinstance(t, tuple) else 1


def _attempt(world, model, spend, label, units, library, record):
    meter = Meter(units)
    prover = TypedXProver(world.db, library, model, step=spend["step"], max_bits=spend["max_bits"], record=record)
    proof = prover.prove(label, meter)
    ok, reason = False, None
    if proof is not None:
        try:
            ok = world.db.verify(label, proof)
        except Rejected as e:
            reason = str(e)
    events = [(c, k, label) for c, k in prover.events] if (ok and record) else []
    return ok, meter.used, (round(prover.bits, 3) if ok else None), (list(proof) if ok else None), events, reason, \
        prover.rejected


def generation(world, builder, model_state, allowance=None, guard=None, scale: float = 1.0, history=None) -> dict:
    """One pass of the chain on the train part, guided by ``model_state``; the builder decides the curriculum and the
    spending. ``scale`` multiplies every unit the builder's curriculum names and the allowance (a control given more
    compute: one generation with the chain's whole budget, or a CPU-matched control). ``history`` is the record of
    this chain's earlier passes, oldest first (none for the first)."""
    db, r = world.db, world.r
    allowance = (GEN_UNITS * len(world.train) if allowance is None else allowance) * scale
    model = builder.model(model_state, SCHEMA)
    spend = builder.search()
    if guard:
        guard.check()
    history = [] if history is None else history
    plan = builder.curriculum(world.train + world.pool, history, allowance)
    if guard:
        guard.check()
    known = {t["label"]: t for t in world.train + world.pool}
    attempts = [(lab, float(u) * scale) for lab, u in plan["attempts"] if lab in known and float(u) > 0]
    seen, uniq = set(), []
    for lab, u in attempts:                 # one first attempt per theorem
        if lab not in seen:
            seen.add(lab)
            uniq.append((lab, u))
    attempts = uniq
    in_order = all(known[a]["index"] < known[b]["index"] for (a, _), (b, _) in zip(attempts, attempts[1:])) and \
        not any(known[a]["pool"] for a, _ in attempts)
    lo, hi = r["dev"][0], r["section_starts"][1]
    full = base_library(db, r)                 # the pool's statements
    statements = [(label, a, e) for label, a, e in typed_theorems(db, lo, hi) if e is not None]
    rows, proofs, events, spent, refused, rejected = [], {}, [], 0.0, 0, []
    t0, c0 = time.time(), time.process_time()

    def run(label, units, first=True):
        nonlocal spent, refused
        units = min(units, allowance - spent)
        if units <= 0:
            return None
        idx = known[label]["index"]
        # only statements earlier than the theorem: the incremental library of an in-order first pass is exactly
        # that; a retry (after the pass) or an attempt out of order takes the earlier part of the whole library
        lib = full if (in_order and first) else earlier(full, idx)
        ok, used, bits, proof, ev, reason, ref = _attempt(world, model, spend, label, units, lib, True)
        spent += used
        refused += ref
        if guard:
            guard.check()
        if reason:
            rejected.append({"label": label, "reason": reason})
        if ok:
            proofs[label] = proof
            events.extend(ev)
        return ok, used, bits

    if in_order:
        # design x's pass: the train part in database order, axioms and definitions joining the library as they come
        k = 0
        for label, a, e in statements:
            if a.kind == "a":
                full.add(e)
                continue
            if k < len(attempts) and attempts[k][0] == label:
                out = run(label, attempts[k][1])
                k += 1
                if out is not None:
                    rows.append({"label": label, "proved": out[0], "units": out[1], "bits": out[2], "try": 1})
                    if out[0]:
                        full.add(e)
    else:
        for label, a, e in statements:
            if a.kind == "a":
                full.add(e)
        entries = {label: e for label, a, e in statements}
        from rsi6.learner.typed import entry as _entry
        for lab, u in attempts:
            out = run(lab, u)
            if out is None:
                break
            rows.append({"label": lab, "proved": out[0], "units": out[1], "bits": out[2], "try": 1})
            if out[0]:
                full.add(entries.get(lab) or _entry(db, lab))
    retry = float(plan.get("retry_units", 0.0)) * scale
    if retry > 0:
        failed = [x["label"] for x in rows if not x["proved"]]
        entries = {label: e for label, a, e in statements}
        from rsi6.learner.typed import entry as _entry
        for lab in failed:
            out = run(lab, retry, first=False)
            if out is None:
                break
            rows.append({"label": lab, "proved": out[0], "units": out[1], "bits": out[2], "try": 2})
            if out[0]:
                full.add(entries.get(lab) or _entry(db, lab))
    proved = {x["label"] for x in rows if x["proved"]}
    return {"theorems": len({x["label"] for x in rows}), "proved": len(proved), "units": spent,
            "allowance": allowance, "cpu_seconds": round(time.process_time() - c0, 2),
            "seconds": round(time.time() - t0, 1), "events": events, "rows": rows, "proofs": proofs,
            "kernel_refusals_before_acceptance": refused, "rejected": rejected, "spend": spend}


def build(world, builder, history, guide_state, guard=None) -> tuple:
    c0 = time.process_time()
    state = builder.build(history, guide_state, SCHEMA)
    if guard:
        guard.check()
    return state, round(time.process_time() - c0, 2)


def test(world, builder, model_state, units: float, panel=None, every: int = 1, guard=None) -> dict:
    """``model_state`` (with the builder's spending) on the development panel (or ``panel``, labels in it), one attempt
    per theorem in database order at ``units``, every ``every``-th theorem of the panel."""
    db, r = world.db, world.r
    panel = world.dev_panel if panel is None else panel
    chosen = set(panel[::every])
    model = builder.model(model_state, SCHEMA)
    spend = builder.search()
    lib = base_library(db, r)
    rows, proofs, refused, rejected = [], {}, 0, []
    t0, c0 = time.time(), time.process_time()
    for label, a, e in typed_theorems(db, r["dev"][0], r["dev"][1]):
        if e is None:
            continue
        if label in chosen:
            ok, used, bits, proof, _, reason, ref = _attempt(world, model, spend, label, units, lib, False)
            refused += ref
            if guard:
                guard.check()
            if reason:
                rejected.append({"label": label, "reason": reason})
            rows.append({"label": label, "proved": ok, "units": used, "bits": bits})
            if ok:
                proofs[label] = proof
        lib.add(e)
    return {"of": len(rows), "proved": sum(x["proved"] for x in rows), "units": sum(x["units"] for x in rows),
            "cpu_seconds": round(time.process_time() - c0, 2), "seconds": round(time.time() - t0, 1),
            "rows": rows, "proofs": proofs, "kernel_refusals_before_acceptance": refused, "rejected": rejected}


def chain(world, builder, generations: int, gen_allowance=None, test_units: float = 20000.0, every: int = 1,
          guard=None, start_state=None, log=print) -> dict:
    """``generations`` passes from M6 (or ``start_state``), the builder making each next model from the record so
    far; then the last model on the development panel."""
    state = start_state if start_state is not None else world.m6
    history = []
    gens = []
    for g in range(generations):
        out = generation(world, builder, state, allowance=gen_allowance, guard=guard, history=history)
        history.append({"events": out["events"], "rows": out["rows"]})
        state, bcpu = build(world, builder, history, state, guard=guard)
        gens.append({k: v for k, v in out.items() if k not in ("events",)} | {"n_events": len(out["events"]),
                                                                             "builder_cpu_seconds": bcpu,
                                                                             "model_state": state})
        if log:
            log(f"  generation {g + 1}: {out['proved']} of {out['theorems']}, {out['units']:.0f} units, "
                f"{out['cpu_seconds']} CPU s, {len(out['events'])} events; model {len(state.get('specs', []))} observers")
    t = test(world, builder, state, test_units, every=every, guard=guard)
    if log:
        log(f"  test: {t['proved']} of {t['of']}, {t['units']:.0f} units, {t['cpu_seconds']} CPU s")
    return {"generations": gens, "test": t}
