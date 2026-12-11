"""Track A, attempt 1: lemma invention in the proof form (development; instruction 34, 2026-12-11).

The plan is ``rsi6/results/lemma_invention_20261211/PLAN.md``, committed with ``FROZEN.sha256`` before any arm is
run. The chain it starts from is design x's in predicate calculus (amendments 7 and 8): its sixth model M6
(``rsi6/runs/dev-proof-g-chain.json``) and the 195 proofs its sixth generation found in the train part, Tarski's
system S2 (``rsi6/results/generations_20261201/proofs_chain.json``).

Stages (each writes one JSON file under ``--out``):

* ``invent``: lemmas invented from the sixth generation's accepted proofs (``rsi6/learner/invention.py`` through
  ``invention_mm.py``), each placed after what its proof uses and accepted by both Metamath checkers (arm L); and
  as many random fragments of the same proofs, of the same sizes (arm R).
* ``gen --arm A``: generation 7: one pass through the train part in database order, one attempt per theorem at
  ``GEN_ALLOWANCE`` units, the search guided by M6 frozen; the library is the propositional pool's statements,
  the axioms and definitions as they come, what this pass proved, and (arm L or R) the arm's lemmas as they come,
  or (arm H) every earlier statement of the train part, proved or not (arm C of design w). The model it hands on
  is made by design x's improver from this pass's accepted proofs, starting from M6's observers. Arm I has no
  lemmas.
* ``test --arm A``: the development panel (the auxiliary axiom schemes and uniqueness, 504 theorems), one attempt
  per theorem at ``TEST_BUDGET`` units, the library every earlier statement except the kept section's, plus the
  arm's lemmas for L and R. T0 is the search with nothing learned.
* ``read``: the paired reading of the plan, with every accepted proof checked again by both checkers.

    python -m rsi6.experiments.dev_lemma_invention invent
    python -m rsi6.experiments.dev_lemma_invention gen --arm L
    python -m rsi6.experiments.dev_lemma_invention test --arm L
    python -m rsi6.experiments.dev_lemma_invention read
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time

from rsi6.experiments.dev_proof_depth import SETMM
from rsi6.experiments.dev_proof_p import Attempts, base_library, typed_theorems
from rsi6.experiments.pred_sections import DEV_SECTIONS, PRED_START, dev_text, ranges
from rsi6.kernel.metamath import Database, Rejected
from rsi6.learner.design_x import XModel, make
from rsi6.learner.invention import invent, random_fragments, statement_key
from rsi6.learner.invention_mm import (MMDomain, TextMap, check_both, header_end, insert, lemma_text, place,
                                       proof_tree)
from rsi6.learner.typed import entry

HERE = os.path.dirname(os.path.abspath(__file__))
PACKAGE = os.path.dirname(HERE)
OUT = os.path.join(PACKAGE, "results", "lemma_invention_20261211")
CHAIN = os.path.join(PACKAGE, "runs", "dev-proof-g-chain.json")
CORPUS = os.path.join(PACKAGE, "results", "generations_20261201", "proofs_chain.json")
SCRATCH = os.path.join(PACKAGE, "data", "lemma_invention")      # database texts for the independent checker

GEN_ALLOWANCE = 20000.0
TEST_BUDGET = 20000.0
COUNT = 32
MIN_SUPPORT = 2
MAX_STEPS = 4
MAX_HOLES = 3
RANDOM_SEED = 20261211
PREFIX = {"L": "ilem", "R": "rlem"}
ARMS_GEN = ("I", "L", "R", "H")
ARMS_TEST = ("T0", "I", "L", "R", "H")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def setmm_text():
    raw = open(SETMM, "rb").read()
    return raw.decode(), sha(raw)


def dump(obj, path: str) -> None:
    """Write JSON so that a reader never sees a half-written file."""
    tmp = path + ".part"
    with open(tmp, "w") as handle:
        json.dump(obj, handle, indent=0)
    os.replace(tmp, path)


def m6_state() -> dict:
    return json.load(open(CHAIN))["generations"]["M6"]["model_state"]


def corpus() -> dict:
    return json.load(open(CORPUS))["proofs"]["M6"]


def known_keys(db, r, dom) -> set:
    """Statement keys of every assertion about truth with at most three hypotheses that a lemma could repeat: the
    pool and the train part (the kept section is never in a library)."""
    out = set()
    for label in db.order[:r["section_starts"][1]]:
        a = db.assertions[label]
        if a.typecode != "|-" or r["kept"][0] <= a.index < r["kept"][1]:
            continue
        e = entry(db, label)
        if e is None or len(e.hyps) > MAX_HOLES:
            continue
        out.add(statement_key(e.hyps, e.concl, dom.var_sort))
    return out


def panel_labels(db, r) -> list:
    t_lo, t_hi = r["section_starts"][1], r["dev"][1]
    return [label for label, a, e in typed_theorems(db, r["dev"][0], t_hi)
            if e is not None and a.kind == "p" and a.index >= t_lo]


# ---- arm databases -----------------------------------------------------------------------------------------------
def arm_text(text: str, arm: str) -> str:
    """The text of ``set.mm`` an arm reads: with the arm's lemmas inserted for L and R."""
    if arm not in PREFIX:
        return text
    lem = json.load(open(os.path.join(OUT, f"lemmas_{arm}.json")))
    return insert(text, [(x["offset"], x["block"]) for x in lem["lemmas"]])


def arm_db(text: str, arm: str):
    full = arm_text(text, arm)
    dt = dev_text(full)
    return full, dt, Database.read(dt), ranges(full)


def lemma_labels(arm: str) -> list:
    if arm not in PREFIX:
        return []
    return [x["label"] for x in json.load(open(os.path.join(OUT, f"lemmas_{arm}.json")))["lemmas"]]


# ---- invent ------------------------------------------------------------------------------------------------------
def stage_invent(args):
    text, digest = setmm_text()
    dt = dev_text(text)
    db = Database.read(dt)
    r = ranges(text)
    tm = TextMap(text, len(dt))
    dom = MMDomain(db, declared=tm.floats_at(len(dt)))
    floor = header_end(text, PRED_START)
    aux = text.find(DEV_SECTIONS[1])
    proofs = corpus()
    trees = {label: proof_tree(db, dom, label, proof) for label, proof in sorted(proofs.items())}
    known = known_keys(db, r, dom)
    log = lambda s: print(s, flush=True)

    def checker(prefix):
        def check(lem) -> bool:
            try:
                off = place(dom, lem, tm, floor)
                if off >= aux:
                    return False
                block = lemma_text(db, dom, lem, f"{prefix}0", tm.floats_at(off))
            except (ValueError, KeyError):
                return False
            res = check_both(insert(dt, [(off, block)]), [f"{prefix}0"], os.path.join(SCRATCH, "check.mm"))
            return all(k and i for k, i, _ in res.values())
        return check

    t0, c0 = time.time(), time.process_time()
    chosen, stats = invent(trees, dom, known, COUNT, max_steps=MAX_STEPS, min_support=MIN_SUPPORT,
                           max_holes=MAX_HOLES, check=checker("ilem"), log=log)
    l_keys = {statement_key(x.premises, x.conclusion, dom.var_sort) for x in chosen}
    rand, rstats = random_fragments(trees, dom, [x.size for x in chosen], known, {x.shape for x in chosen}, l_keys,
                                    seed=RANDOM_SEED, max_steps=MAX_STEPS, max_holes=MAX_HOLES,
                                    check=checker("rlem"))
    seconds, cpu = time.time() - t0, time.process_time() - c0
    panel = panel_labels(db, r)
    panel_keys = {}
    for label in panel:
        e = entry(db, label)
        if len(e.hyps) <= MAX_HOLES:
            panel_keys.setdefault(statement_key(e.hyps, e.concl, dom.var_sort), []).append(label)
    for arm, lemmas, st in (("L", chosen, stats), ("R", rand, rstats)):
        blocks, recs = [], []
        for k, lem in enumerate(lemmas, 1):
            label = f"{PREFIX[arm]}{k}"
            lem.name = label
            off = place(dom, lem, tm, floor)
            note = (f"Track A, arm {arm}: {'invented from' if arm == 'L' else 'a random fragment of'} the sixth "
                    f"generation's own accepted proofs (shape {lem.record()['shape']}).")
            block = lemma_text(db, dom, lem, label, tm.floats_at(off), note=note)
            blocks.append((off, block))
            key = statement_key(lem.premises, lem.conclusion, dom.var_sort)
            rec = lem.record()
            rec.update({"label": label, "offset": off, "block": block,
                        "statement": {"premises": [" ".join(db.unparse(p)) for p in lem.premises],
                                      "conclusion": " ".join(db.unparse(lem.conclusion))},
                        "equals_panel_theorem": panel_keys.get(key, [])})
            recs.append(rec)
        full = insert(dt, blocks)
        checked = check_both(full, [x["label"] for x in recs], os.path.join(SCRATCH, f"arm_{arm}.mm"))
        for rec in recs:
            k_ok, i_ok, why = checked[rec["label"]]
            rec["kernel"], rec["independent"], rec["refusal"] = k_ok, i_ok, why
        out = {"arm": arm, "set.mm sha256": digest, "corpus": os.path.relpath(CORPUS, PACKAGE), "corpus_proofs":
               len(proofs), "count": COUNT, "min_support": MIN_SUPPORT, "max_steps": MAX_STEPS,
               "max_holes": MAX_HOLES, "random_seed": RANDOM_SEED if arm == "R" else None,
               "dev_text_sha256": sha(full.encode()), "lemmas": recs, "stats": st,
               "all_accepted_by_both": all(x["kernel"] and x["independent"] for x in recs)}
        json.dump(out, open(os.path.join(OUT, f"lemmas_{arm}.json"), "w"), indent=1)
        log(f"arm {arm}: {len(recs)} lemmas, sizes {[x['size'] for x in recs]}, both checkers accept all: "
            f"{out['all_accepted_by_both']}")
    json.dump({"panel": panel, "sha256": sha(json.dumps(panel).encode()), "of": len(panel),
               "source": "the auxiliary axiom schemes and uniqueness sections of set.mm (design p's development "
                         "test part): every theorem the typed search can read"},
              open(os.path.join(OUT, "panel_dev.json"), "w"), indent=0)
    json.dump({"seconds": round(seconds, 1), "cpu_seconds": round(cpu, 1), "fragment_shapes": stats["fragment_shapes"],
               "trees": len(trees)}, open(os.path.join(OUT, "invention.json"), "w"), indent=1)


# ---- generation 7 ------------------------------------------------------------------------------------------------
def stage_gen(args):
    arm = args.arm
    text, digest = setmm_text()
    full, dt, db, r = arm_db(text, arm)
    lemmas = set(lemma_labels(arm))
    guide = XModel.from_state(m6_state())
    attempt = Attempts(db, guide, record=True)
    lib = base_library(db, r)
    lo, hi = r["dev"][0], r["section_starts"][1]
    rows, t0, c0 = [], time.time(), time.process_time()
    for label, a, e in typed_theorems(db, lo, hi):
        if e is None:
            continue
        if label in lemmas or a.kind == "a":
            lib.add(e)
            continue
        ok, used, bits = attempt(label, GEN_ALLOWANCE, lib)
        cited = sorted(set(attempt.proofs[label]) & lemmas) if ok else []
        rows.append({"label": label, "proved": ok, "units": used, "bits": bits, "lemmas": cited})
        if ok or arm == "H":
            lib.add(e)
    cpu, seconds = time.process_time() - c0, time.time() - t0
    t = time.time()
    made = make(attempt.events, start=guide.specs)
    out = {"stage": "gen", "arm": arm, "set.mm sha256": digest, "dev_text_sha256": sha(dt.encode()),
           "allowance": GEN_ALLOWANCE, "theorems": len(rows), "proved": sum(x["proved"] for x in rows),
           "units": sum(x["units"] for x in rows), "cpu_seconds": round(cpu, 2), "seconds": round(seconds, 1),
           "events": len(attempt.events), "kernel_refusals_before_acceptance": attempt.refused,
           "rejected": attempt.rejected, "improver_seconds": round(time.time() - t, 1),
           "proofs_citing_lemmas": sum(1 for x in rows if x["lemmas"]), "rows": rows,
           "model_state": made.state(), "proofs": attempt.proofs}
    os.makedirs(os.path.join(OUT, "raw"), exist_ok=True)
    dump(out, os.path.join(OUT, "raw", f"gen_{arm}.json"))
    print(f"gen {arm}: {out['proved']} of {out['theorems']}, {out['units']:.0f} units, {out['cpu_seconds']} CPU s, "
          f"{out['events']} events, {out['proofs_citing_lemmas']} proofs cite a lemma; model "
          f"{len(made.specs)} observers", flush=True)


# ---- the test on the development panel ----------------------------------------------------------------------------
def stage_test(args):
    arm = args.arm
    budget = args.budget or TEST_BUDGET
    text, digest = setmm_text()
    full, dt, db, r = arm_db(text, arm if arm != "T0" else "I")
    lemmas = set(lemma_labels(arm))
    if arm == "T0":
        model = XModel()
    else:
        model = XModel.from_state(json.load(open(os.path.join(OUT, "raw", f"gen_{arm}.json")))["model_state"])
    attempt = Attempts(db, model, record=False)
    panel = json.load(open(os.path.join(OUT, "panel_dev.json")))["panel"]
    lib = base_library(db, r)
    t_lo = r["section_starts"][1]
    rows, t0, c0 = [], time.time(), time.process_time()
    for label, a, e in typed_theorems(db, r["dev"][0], r["dev"][1]):
        if e is None:
            continue
        if a.kind == "p" and a.index >= t_lo:
            ok, used, bits = attempt(label, budget, lib)
            cited = sorted(set(attempt.proofs[label]) & lemmas) if ok else []
            rows.append({"label": label, "proved": ok, "units": used, "bits": bits, "lemmas": cited})
        lib.add(e)
    cpu, seconds = time.process_time() - c0, time.time() - t0
    assert [x["label"] for x in rows] == panel, "the panel is not the one fixed in the plan"
    out = {"stage": "test", "arm": arm, "budget": budget, "set.mm sha256": digest, "dev_text_sha256": sha(dt.encode()),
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
    ap.add_argument("stage", choices=("invent", "gen", "test", "read"))
    ap.add_argument("--arm", default=None)
    ap.add_argument("--budget", type=float, default=None)
    ap.add_argument("--replay", action="store_true", help="test: write the record under a replay name")
    args = ap.parse_args()
    sys.setrecursionlimit(20000)
    os.makedirs(OUT, exist_ok=True)
    if args.stage == "invent":
        stage_invent(args)
    elif args.stage == "gen":
        stage_gen(args)
    elif args.stage == "test":
        stage_test(args)
    else:
        from rsi6.experiments.read_lemma_invention import read
        read()


if __name__ == "__main__":
    main()
