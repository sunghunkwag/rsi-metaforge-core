"""Track A, attempt 3: lemma invention with every fragment generalized to the most general statement its steps allow
(development; instruction 34).

The plan is ``rsi6/results/lemma_invention_3_20261212/PLAN.md``, committed with ``FROZEN.sha256`` before any stage
runs. Attempt 2 (``rsi6/results/lemma_invention_20261212/``, ``dev_lemma_invention_2.py``) is the protocol this one
fixes: the chain, the trial, the utility, the selection, the generation, the test, the panel, the metric and the gate
are its own (and attempt 1's); what changes is how a fragment becomes a lemma: the most general statement of its
steps' schemas under its own wiring (``rsi6/learner/invention_general.py``), not the anti-unification of its observed
instances. The random fragments of arm R are generalized the same way.

Stages (each writes JSON under ``OUT``):

* ``pool``: every candidate lemma of the sixth generation's 195 accepted proofs (one per fragment shape, the most
  general statement of the shape; attempt 1's filters), placed after what its proof uses, and checked by both
  Metamath checkers in one database text (``pool.json``).
* ``validate``: the trial of the candidates on the train part: one pass in database order, M6 frozen, one attempt a
  theorem at ``GEN_ALLOWANCE`` units, the library every earlier statement of the train part, proved or not (attempt
  1's arm H, which is the test's rule for its library), plus every accepted candidate as it comes
  (``raw/validation.json``).
* ``select``: each candidate's utility against the same pass without candidates (attempt 1's committed generation of
  arm H, ``raw/gen_H.json`` there), the kept lemmas (arm L, ``lemmas_L.json``) and as many random fragments of the
  same sizes (arm R, ``lemmas_R.json``), each checked by both checkers.
* ``gen --arm A`` and ``test --arm A``: attempt 1's generation 7 and test, unchanged, for the arms I, L, R, H (and T0
  and IL in the test; IL is the incumbent's model M7I with L's lemmas in its library).
* ``read``: the paired reading of the plan (``read_lemma_invention_2.py``).

    python -m rsi6.experiments.dev_lemma_invention_3 pool
    python -m rsi6.experiments.dev_lemma_invention_3 validate
    python -m rsi6.experiments.dev_lemma_invention_3 select
    python -m rsi6.experiments.dev_lemma_invention_3 gen --arm L
    python -m rsi6.experiments.dev_lemma_invention_3 test --arm L
    python -m rsi6.experiments.dev_lemma_invention_3 read
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

from rsi6.experiments.dev_lemma_invention import (CHAIN, CORPUS, PACKAGE, corpus, dump, known_keys, m6_state,
                                                 panel_labels, setmm_text, sha)
from rsi6.experiments.dev_proof_p import Attempts, base_library, typed_theorems
from rsi6.experiments.pred_sections import DEV_SECTIONS, PRED_START, dev_text, ranges
from rsi6.kernel.metamath import Database
from rsi6.learner.design_x import XModel, make
from rsi6.learner.invention import build_lemma, instances, shape_text, statement_key
from rsi6.learner.invention_general import build_general, instance_of, pool, random_fragments
from rsi6.learner.invention_mm import (MMDomain, TextMap, check_both, header_end, insert, lemma_text, place,
                                       proof_tree)
from rsi6.learner.invention_select import select, utility
from rsi6.learner.typed import entry

OUT = os.path.join(PACKAGE, "results", "lemma_invention_3_20261212")
A1 = os.path.join(PACKAGE, "results", "lemma_invention_20261211")
A2 = os.path.join(PACKAGE, "results", "lemma_invention_20261212")
SCRATCH = os.path.join(PACKAGE, "data", "lemma_invention_3")       # database texts for the independent checker
PANEL = os.path.join(A1, "panel_dev.json")
PANEL_SHA256 = "b5a5760024bcec1f07b4afb1cdb173553684dad545b14ab96f647e36942352ee"
BASELINE = os.path.join(A1, "raw", "gen_H.json")

GEN_ALLOWANCE = 20000.0
TEST_BUDGET = 20000.0
COUNT = 32
MIN_UTILITY = 1
MAX_STEPS = 4
MAX_HOLES = 3
RANDOM_SEED = 20261213
PREFIX = {"L": "klem", "R": "rklem", "P": "qlem"}
ARMS_GEN = ("I", "L", "R", "H")
ARMS_TEST = ("T0", "I", "L", "R", "H", "IL")
LEMMAS_OF = {"L": "L", "R": "R", "IL": "L"}        # whose lemmas an arm's library holds
MODEL_OF = {"IL": "I"}                              # whose generation an arm's model comes from (default: its own)


def setup():
    text, digest = setmm_text()
    dt = dev_text(text)
    db = Database.read(dt)
    r = ranges(text)
    tm = TextMap(text, len(dt))
    dom = MMDomain(db, declared=tm.floats_at(len(dt)))
    return text, digest, dt, db, r, tm, dom


def corpus_trees(db, dom) -> dict:
    return {label: proof_tree(db, dom, label, proof) for label, proof in sorted(corpus().items())}


def load(name: str):
    return json.load(open(os.path.join(OUT, name)))


def panel() -> list:
    plan = json.load(open(PANEL))
    if sha(json.dumps(plan["panel"]).encode()) != PANEL_SHA256 or plan["sha256"] != PANEL_SHA256:
        raise RuntimeError("the development panel is not the one attempt 1 fixed")
    return plan["panel"]


def statement(db, lem) -> dict:
    return {"premises": [" ".join(db.unparse(p)) for p in lem.premises], "conclusion": " ".join(db.unparse(lem.conclusion))}


# ---- pool ----------------------------------------------------------------------------------------------------------
def generality(trees: dict, dom) -> dict:
    """For every fragment shape: the statement attempts 1 and 2 made of it (anti-unification of all its instances) and
    whether this attempt's (``build_general``) is strictly more general (that one is an instance of this one and not
    the other way round). Reported; it decides nothing."""
    out = {}
    for shape, occ in instances(trees, MAX_STEPS).items():
        au = build_lemma(shape, [f for _, f in occ], dom, 1)
        g = build_general(occ[0][1], dom, 1)
        if au is None or g is None:
            out[shape] = {"anti_unified": None, "strictly_more_general": None}
            continue
        a, b = (au.premises, au.conclusion), (g.premises, g.conclusion)
        if not instance_of(a, b):
            raise RuntimeError(f"{shape_text(shape)}: the anti-unified statement is not an instance of the general one")
        out[shape] = {"anti_unified": {"premises": [" ".join(dom.db.unparse(p)) for p in au.premises],
                                       "conclusion": " ".join(dom.db.unparse(au.conclusion))},
                      "strictly_more_general": not instance_of(b, a)}
    return out


def check_many(dt: str, items: list, path: str) -> dict:
    """``check_both`` on ``dt`` with every ``(offset, block, label)`` of ``items`` inserted. Where a checker refuses the
    text itself (not one proof in it), the items are halved and each half checked on its own, down to one item."""
    from rsi6.experiments import independent_check as ic
    from rsi6.kernel.metamath import MetamathError
    text = insert(dt, [(o, b) for o, b, _ in items])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as handle:
        handle.write(text)
    whole = None
    try:
        Database.read(text)
        ic.Database(path)
    except (MetamathError, ic.Refused) as e:
        whole = str(e)
    if whole is None:
        return check_both(text, [lab for _, _, lab in items], path)
    if len(items) == 1:
        return {items[0][2]: (False, False, f"the text with it is refused: {whole}")}
    half = len(items) // 2
    out = check_many(dt, items[:half], path)
    out.update(check_many(dt, items[half:], path))
    return out


def stage_pool(args):
    text, digest, dt, db, r, tm, dom = setup()
    floor = header_end(text, PRED_START)
    aux = text.find(DEV_SECTIONS[1])
    t0, c0 = time.time(), time.process_time()
    trees = corpus_trees(db, dom)
    known = known_keys(db, r, dom)
    cands, stats = pool(trees, dom, known, max_steps=MAX_STEPS, max_holes=MAX_HOLES)
    general = generality(trees, dom)
    recs, blocks = [], []
    for k, lem in enumerate(cands, 1):
        label = f"{PREFIX['P']}{k}"
        rec = {"label": label, "shape": shape_text(lem.shape), "size": lem.size, "support": lem.support,
               "holes": len(lem.holes), "sources": list(lem.sources), "statement": statement(db, lem),
               "key": list(statement_key(lem.premises, lem.conclusion, dom.var_sort)),
               "anti_unified": general[lem.shape]["anti_unified"],
               "strictly_more_general": general[lem.shape]["strictly_more_general"]}
        try:
            off = place(dom, lem, tm, floor)
            if off >= aux:
                raise ValueError("its proof uses a statement after the train part")
            block = lemma_text(db, dom, lem, label, tm.floats_at(off))
        except (ValueError, KeyError) as e:
            rec.update({"offset": None, "block": None, "kernel": False, "independent": False,
                        "refusal": f"not placed: {e}"})
            recs.append(rec)
            continue
        rec.update({"offset": off, "block": block})
        blocks.append((off, block))
        recs.append(rec)
    placed = [x for x in recs if x["block"] is not None]
    checked = check_many(dt, [(x["offset"], x["block"], x["label"]) for x in placed], os.path.join(SCRATCH, "pool.mm"))
    for x in placed:
        x["kernel"], x["independent"], x["refusal"] = checked[x["label"]]
    accepted = [x for x in recs if x["kernel"] and x["independent"]]
    out = {"set.mm sha256": digest, "corpus": os.path.relpath(CORPUS, PACKAGE), "corpus_proofs": len(trees),
           "max_steps": MAX_STEPS, "max_holes": MAX_HOLES, "fragment_shapes": stats["fragment_shapes"],
           "shapes_considered": len(stats["considered"]),
           "shapes_admissible": sum(1 for c in stats["considered"] if c["admissible"]),
           "refused_shapes": {w: sum(1 for c in stats["considered"] if c["why"] == w)
                              for w in sorted({c["why"] for c in stats["considered"] if not c["admissible"]})},
           "candidates": len(recs), "placed": len(placed), "accepted_by_both": len(accepted),
           "shapes_strictly_more_general": sum(1 for g in general.values() if g["strictly_more_general"]),
           "shapes_compared": len(general),
           "candidates_strictly_more_general": sum(1 for x in recs if x["strictly_more_general"]),
           "seconds": round(time.time() - t0, 1), "cpu_seconds": round(time.process_time() - c0, 1),
           "pool_text_sha256": sha(insert(dt, [(x["offset"], x["block"]) for x in accepted]).encode()),
           "lemmas": recs}
    dump(out, os.path.join(OUT, "pool.json"))
    print(f"pool: {stats['fragment_shapes']} fragment shapes, {len(recs)} candidates, {len(placed)} placed, "
          f"{len(accepted)} accepted by both checkers ({out['cpu_seconds']} CPU s)", flush=True)


def pool_text(text: str) -> tuple:
    """The text of ``set.mm`` with every accepted candidate inserted, and their labels."""
    p = load("pool.json")
    acc = [x for x in p["lemmas"] if x["kernel"] and x["independent"]]
    return insert(text, [(x["offset"], x["block"]) for x in acc]), [x["label"] for x in acc]


# ---- validate ------------------------------------------------------------------------------------------------------
def library_pass(db, r, guide, allowance: float, lemmas: set, all_statements: bool, record: bool = True):
    """One pass over the train part in database order, attempt 1's ``stage_gen`` loop: an assertion of ``lemmas`` or an
    axiom joins the library as it comes; a theorem is attempted once, then joins the library if it was proved (or
    always, with ``all_statements``: arm H's library). Returns the rows, the attempts and the CPU."""
    attempt = Attempts(db, guide, record=record)
    lib = base_library(db, r)
    lo, hi = r["dev"][0], r["section_starts"][1]
    rows, t0, c0 = [], time.time(), time.process_time()
    for label, a, e in typed_theorems(db, lo, hi):
        if e is None:
            continue
        if label in lemmas or a.kind == "a":
            lib.add(e)
            continue
        ok, used, bits = attempt(label, allowance, lib)
        cited = sorted(set(attempt.proofs[label]) & lemmas) if ok else []
        rows.append({"label": label, "proved": ok, "units": used, "bits": bits, "lemmas": cited})
        if ok or all_statements:
            lib.add(e)
    return rows, attempt, time.process_time() - c0, time.time() - t0


def stage_validate(args):
    text, digest = setmm_text()
    full, labels = pool_text(text)
    dt = dev_text(full)
    db, r = Database.read(dt), ranges(full)
    rows, attempt, cpu, seconds = library_pass(db, r, XModel.from_state(m6_state()), GEN_ALLOWANCE, set(labels),
                                               all_statements=True)
    out = {"stage": "validate", "set.mm sha256": digest, "dev_text_sha256": sha(dt.encode()),
           "allowance": GEN_ALLOWANCE, "candidates_in_library": len(labels), "theorems": len(rows),
           "proved": sum(x["proved"] for x in rows), "units": sum(x["units"] for x in rows),
           "cpu_seconds": round(cpu, 2), "seconds": round(seconds, 1),
           "kernel_refusals_before_acceptance": attempt.refused, "rejected": attempt.rejected,
           "proofs_citing_candidates": sum(1 for x in rows if x["lemmas"]), "rows": rows, "proofs": attempt.proofs}
    os.makedirs(os.path.join(OUT, "raw"), exist_ok=True)
    dump(out, os.path.join(OUT, "raw", "validation.json"))
    print(f"validate: {out['proved']} of {out['theorems']} with {len(labels)} candidates, {out['units']:.0f} units, "
          f"{out['cpu_seconds']} CPU s, {out['proofs_citing_candidates']} proofs cite a candidate", flush=True)


# ---- select --------------------------------------------------------------------------------------------------------
def stage_select(args):
    text, digest, dt, db, r, tm, dom = setup()
    floor = header_end(text, PRED_START)
    aux = text.find(DEV_SECTIONS[1])
    trees = corpus_trees(db, dom)
    known = known_keys(db, r, dom)
    cands, _ = pool(trees, dom, known, max_steps=MAX_STEPS, max_holes=MAX_HOLES)
    p = load("pool.json")
    assert [x["shape"] for x in p["lemmas"]] == [shape_text(c.shape) for c in cands], "the pool is not reproduced"
    lem_of = {x["label"]: c for x, c in zip(p["lemmas"], cands)}
    accepted = {x["label"]: x for x in p["lemmas"] if x["kernel"] and x["independent"]}
    val = json.load(open(os.path.join(OUT, "raw", "validation.json")))
    base = json.load(open(BASELINE))
    trial = {x["label"]: (x["proved"], x["units"], x["lemmas"]) for x in val["rows"]}
    baseline = {x["label"]: (x["proved"], x["units"]) for x in base["rows"]}
    assert sorted(trial) == sorted(baseline), "the trial and the baseline are not the same train part"
    util = utility({lab: set(accepted[lab]["sources"]) for lab in accepted}, trial, baseline)
    kept = select({lab: lem_of[lab] for lab in accepted}, util, COUNT, MIN_UTILITY)
    panel_keys = {}
    for label in panel_labels(db, r):
        e = entry(db, label)
        if len(e.hyps) <= MAX_HOLES:
            panel_keys.setdefault(statement_key(e.hyps, e.concl, dom.var_sort), []).append(label)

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

    chosen = [lem_of[lab] for lab in kept]
    k_keys = {statement_key(x.premises, x.conclusion, dom.var_sort) for x in chosen}
    rand, rstats = random_fragments(trees, dom, [x.size for x in chosen], known, {x.shape for x in chosen}, k_keys,
                                    seed=RANDOM_SEED, max_steps=MAX_STEPS, max_holes=MAX_HOLES,
                                    check=checker(PREFIX["R"]))
    for arm, lemmas in (("L", chosen), ("R", rand)):
        blocks, recs = [], []
        for k, lem in enumerate(lemmas, 1):
            label = f"{PREFIX[arm]}{k}"
            lem.name = label
            off = place(dom, lem, tm, floor)
            note = (f"Track A, attempt 3, arm {arm}: "
                    + ("invented from the sixth generation's own accepted proofs, generalized to the most general "
                       "statement of its steps, and kept by its use on other train theorems" if arm == "L"
                       else "a random fragment of the sixth generation's own accepted proofs, generalized the same way")
                    + f" (shape {shape_text(lem.shape)}).")
            block = lemma_text(db, dom, lem, label, tm.floats_at(off), note=note)
            blocks.append((off, block))
            key = statement_key(lem.premises, lem.conclusion, dom.var_sort)
            rec = lem.record()
            rec.update({"label": label, "offset": off, "block": block, "statement": statement(db, lem),
                        "equals_panel_theorem": panel_keys.get(key, [])})
            if arm == "L":
                src = kept[k - 1]
                rec.update({"pool_label": src, "utility": len(util[src]["helped"]), "helped": util[src]["helped"],
                            "cited_on_other_theorems": util[src]["cited"],
                            "strictly_more_general": accepted[src]["strictly_more_general"],
                            "anti_unified": accepted[src]["anti_unified"]})
            recs.append(rec)
        full = insert(dt, blocks)
        checked = check_both(full, [x["label"] for x in recs], os.path.join(SCRATCH, f"arm_{arm}.mm"))
        for rec in recs:
            rec["kernel"], rec["independent"], rec["refusal"] = checked[rec["label"]]
        out = {"arm": arm, "set.mm sha256": digest, "corpus": os.path.relpath(CORPUS, PACKAGE),
               "count": COUNT, "min_utility": MIN_UTILITY, "max_steps": MAX_STEPS, "max_holes": MAX_HOLES,
               "random_seed": RANDOM_SEED if arm == "R" else None, "dev_text_sha256": sha(full.encode()),
               "lemmas": recs, "all_accepted_by_both": all(x["kernel"] and x["independent"] for x in recs)}
        if arm == "R":
            out["draws"] = rstats["draws"]
        dump(out, os.path.join(OUT, f"lemmas_{arm}.json"))
        print(f"arm {arm}: {len(recs)} lemmas, sizes {[x['size'] for x in recs]}, both checkers accept all: "
              f"{out['all_accepted_by_both']}", flush=True)
    summary = {
        "candidates_accepted": len(accepted),
        "with_utility": {str(u): sum(1 for lab in accepted if len(util[lab]["helped"]) == u)
                         for u in sorted({len(util[lab]["helped"]) for lab in accepted})},
        "cited_on_other_theorems": sum(1 for lab in accepted if util[lab]["cited"]),
        "kept": kept, "utility": {lab: util[lab] for lab in sorted(accepted) if util[lab]["cited"]},
        "kept_strictly_more_general": sum(1 for lab in kept if accepted[lab]["strictly_more_general"]),
        "kept_shape_seen_once": sum(1 for lab in kept if accepted[lab]["support"] == 1),
        "trial": {"proved": val["proved"], "units": val["units"], "cpu_seconds": val["cpu_seconds"]},
        "baseline": {"file": os.path.relpath(BASELINE, PACKAGE), "proved": base["proved"], "units": base["units"],
                     "cpu_seconds": base["cpu_seconds"]},
        "trial_gained": sorted(k for k, v in trial.items() if v[0] and not baseline[k][0]),
        "trial_lost": sorted(k for k, v in trial.items() if not v[0] and baseline[k][0]),
    }
    dump(summary, os.path.join(OUT, "selection.json"))
    print(f"select: {len(kept)} kept of {len(accepted)}; utility counts {summary['with_utility']}", flush=True)


# ---- arms ------------------------------------------------------------------------------------------------------------
def arm_text(text: str, arm: str) -> str:
    """The text of ``set.mm`` an arm reads: with its lemmas inserted for L, R and IL."""
    if arm not in LEMMAS_OF:
        return text
    lem = load(f"lemmas_{LEMMAS_OF[arm]}.json")
    return insert(text, [(x["offset"], x["block"]) for x in lem["lemmas"]])


def lemma_labels(arm: str) -> list:
    if arm not in LEMMAS_OF:
        return []
    return [x["label"] for x in load(f"lemmas_{LEMMAS_OF[arm]}.json")["lemmas"]]


def stage_gen(args):
    arm = args.arm
    text, digest = setmm_text()
    full = arm_text(text, arm)
    dt = dev_text(full)
    db, r = Database.read(dt), ranges(full)
    guide = XModel.from_state(m6_state())
    rows, attempt, cpu, seconds = library_pass(db, r, guide, GEN_ALLOWANCE, set(lemma_labels(arm)),
                                               all_statements=(arm == "H"))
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


def stage_test(args):
    arm = args.arm
    budget = args.budget or TEST_BUDGET
    text, digest = setmm_text()
    full = arm_text(text, arm)
    dt = dev_text(full)
    db, r = Database.read(dt), ranges(full)
    lemmas = set(lemma_labels(arm))
    if arm == "T0":
        model = XModel()
    else:
        gen = MODEL_OF.get(arm, arm)
        model = XModel.from_state(json.load(open(os.path.join(OUT, "raw", f"gen_{gen}.json")))["model_state"])
    attempt = Attempts(db, model, record=False)
    fixed = panel()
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
    assert [x["label"] for x in rows] == fixed, "the panel is not the one fixed in the plan"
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
    ap.add_argument("stage", choices=("pool", "validate", "select", "gen", "test", "read"))
    ap.add_argument("--arm", default=None)
    ap.add_argument("--budget", type=float, default=None)
    ap.add_argument("--replay", action="store_true", help="test: write the record under a replay name")
    args = ap.parse_args()
    sys.setrecursionlimit(20000)
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(SCRATCH, exist_ok=True)
    if args.stage == "pool":
        stage_pool(args)
    elif args.stage == "validate":
        stage_validate(args)
    elif args.stage == "select":
        stage_select(args)
    elif args.stage == "gen":
        if args.arm not in ARMS_GEN:
            raise SystemExit(f"gen: an arm of {ARMS_GEN}")
        stage_gen(args)
    elif args.stage == "test":
        if args.arm not in ARMS_TEST:
            raise SystemExit(f"test: an arm of {ARMS_TEST}")
        stage_test(args)
    else:
        from rsi6.experiments.read_lemma_invention_3 import read
        read()


if __name__ == "__main__":
    main()
