"""The reading of Track A, mechanism 2, attempt 1 (``rsi6/results/countermodels_20261213/PLAN.md``), written before the
runs.

    python -m rsi6.experiments.dev_countermodels read

Reads ``raw/`` and writes ``reading.json``: every accepted proof of every arm checked again by both checkers; the paired
comparisons (exact McNemar) with Holm's correction across the family of this protocol (the first of its line:
``RESEARCH_PLAN.md``, section 14.2); what the filter did; CPU per unit; the CPU-matched control if one was due; the
replay; the arms that must equal attempt 4's records; and the gate.
"""
from __future__ import annotations

import json
import os

from rsi6.experiments import independent_check as ic
from rsi6.experiments.dev_countermodels import ARMS_GEN, ARMS_TEST, OUT, SCRATCH, database, panel, setmm_text, sha
from rsi6.experiments.dev_lemma_invention import PACKAGE
from rsi6.experiments.paired import holm, mcnemar
from rsi6.experiments.pred_sections import dev_text
from rsi6.kernel.metamath import Database, Rejected

FAMILY = ("S_vs_I", "IS_vs_I")
MIN_NET = 5                                        # 1% of the 504 theorems of the panel
CPU_FACTOR = 1.15
A4 = os.path.join(PACKAGE, "results", "lemma_invention_4_20261213", "raw")


def _load(name, folder=None):
    path = os.path.join(folder or os.path.join(OUT, "raw"), f"{name}.json")
    return json.load(open(path)) if os.path.exists(path) else None


def _check_all(dt: str, proofs: dict) -> dict:
    path = os.path.join(SCRATCH, "read_dev.mm")
    os.makedirs(SCRATCH, exist_ok=True)
    with open(path, "w") as handle:
        handle.write(dt)
    kdb, idb = Database.read(dt), ic.Database(path)
    refused = []
    for label, proof in sorted(proofs.items()):
        try:
            kdb.verify(label, proof)
        except Rejected as e:
            refused.append(f"kernel {label}: {e}")
        try:
            idb.verify(label, proof)
        except ic.Refused as e:
            refused.append(f"independent {label}: {e}")
    return {"proofs": len(proofs), "refused": refused}


def _rows(rec) -> list:
    return [(x["label"], x["proved"], x["units"], x["bits"]) for x in rec["rows"]]


def _proved(rec) -> set:
    return {x["label"] for x in rec["rows"] if x["proved"]}


def read() -> dict:
    text, digest = setmm_text()
    dt = dev_text(text)
    items = panel()
    tests = {a: _load(f"test_{a}") for a in ARMS_TEST}
    gens = {a: _load(f"gen_{a}") for a in ARMS_GEN}
    missing = [f"test_{a}" for a, t in tests.items() if t is None] + [f"gen_{a}" for a, g in gens.items() if g is None]
    out = {"set.mm sha256": digest, "panel": len(items), "missing": missing}
    if missing:
        json.dump(out, open(os.path.join(OUT, "reading.json"), "w"), indent=1)
        print("missing:", missing)
        return out

    # validity: both checkers on every accepted proof of every arm
    allp = {}
    for a, t in tests.items():
        allp.update({f"{lab}": p for lab, p in t["proofs"].items()})
    validity = {}
    for a, t in list(tests.items()) + [(f"gen_{a}", g) for a, g in gens.items()]:
        validity[a] = _check_all(dt, t["proofs"])
    out["validity"] = validity
    valid_all = all(not v["refused"] for v in validity.values())

    # the arms
    arms = {}
    for a, t in tests.items():
        arms[a] = {"proved": t["proved"], "of": t["of"], "units": t["units"], "cpu_seconds": t["cpu_seconds"],
                   "cpu_ms_per_unit": round(1000 * t["cpu_seconds"] / t["units"], 4), "goals_dropped": t["goals_dropped"],
                   "theorems_with_a_dropped_goal": sum(1 for x in t["rows"] if x.get("dropped")),
                   "interpretations_at_end": (t["filter_log"] or {}).get("interpretations_at_end"),
                   "filter_log": t["filter_log"]["log"] if t["filter_log"] else None}
    out["arms"] = arms
    out["generations"] = {a: {"proved": g["proved"], "theorems": g["theorems"], "units": g["units"],
                              "cpu_seconds": g["cpu_seconds"], "events": g["events"], "goals_dropped": g["goals_dropped"],
                              "observers": len(g["model_state"]["specs"]), "chosen": g["model_state"]["chosen"],
                              "filter": g["filter"]} for a, g in gens.items()}
    gI, gS = _proved(gens["I"]), _proved(gens["S"])
    out["generations"]["S_vs_I_on_train"] = {"gained": sorted(gS - gI), "lost": sorted(gI - gS)}

    # the comparisons
    comps = {"S_vs_I": ("S", "I"), "IS_vs_I": ("IS", "I"), "S_vs_IS": ("S", "IS"), "R_vs_I": ("R", "I"),
             "IS_vs_R": ("IS", "R"), "I_vs_T0": ("I", "T0"), "S_vs_T0": ("S", "T0")}
    res = {}
    for name, (a, b) in comps.items():
        pa, pb = _proved(tests[a]), _proved(tests[b])
        m = mcnemar(sorted(pa), sorted(pb), items=items)
        res[name] = {"a": a, "b": b, "a_proved": len(pa), "b_proved": len(pb), "gained": sorted(pa - pb),
                     "lost": sorted(pb - pa), "net": len(pa) - len(pb), "p": m["p"]}
    adj = holm({k: res[k]["p"] for k in FAMILY})
    for k in FAMILY:
        res[k]["holm_p"] = adj[k]["adjusted"]
    out["comparisons"] = res

    # attribution: S's gains over I in whose search (S's) the filter dropped a goal
    srows = {x["label"]: x for x in tests["S"]["rows"]}
    gains = res["S_vs_I"]["gained"]
    through = [g for g in gains if srows[g].get("dropped")]
    out["attribution"] = {"gains": len(gains), "gains_with_a_dropped_goal": len(through), "labels": through}

    # compute
    ratio = arms["S"]["cpu_ms_per_unit"] / arms["I"]["cpu_ms_per_unit"]
    matched = None
    if ratio > CPU_FACTOR:
        best = None
        for k in range(1, 21):
            rec = _load(f"test_I_{int(round(20000 * (1 + 0.1 * k)))}")
            if rec is None:
                continue
            band = rec["cpu_seconds"] / tests["S"]["cpu_seconds"]
            if 0.9 <= band <= 1.1:
                best = (k, rec, band)
                break
        if best is None:
            matched = {"due": True, "in_band": False}
        else:
            k, rec, band = best
            m = mcnemar(sorted(_proved(tests["S"])), sorted(_proved(rec)), items=items)
            matched = {"due": True, "in_band": True, "budget": rec["budget"], "cpu_ratio": round(band, 3),
                       "proved": rec["proved"], "net": tests["S"]["proved"] - rec["proved"], "p": m["p"]}
    out["compute"] = {"cpu_per_unit_S_over_I": round(ratio, 4), "matched_control": matched}

    # replay and reproduction of attempt 4's records
    rep = _load("test_S_replay")
    out["replay"] = None if rep is None else {"rows_identical": _rows(rep) == _rows(tests["S"]),
                                              "proofs_identical": rep["proofs"] == tests["S"]["proofs"]}
    repro = {}
    for a in ("I", "T0"):
        old = _load(f"test_{a}", A4)
        repro[f"test_{a}"] = None if old is None else {
            "rows_identical": [r[:4] for r in _rows(tests[a])] == [(x["label"], x["proved"], x["units"], x["bits"])
                                                                   for x in old["rows"]],
            "proofs_identical": old["proofs"] == tests[a]["proofs"]}
    old = _load("gen_I", A4)
    repro["gen_I"] = None if old is None else {"rows_identical": [r[:4] for r in _rows(gens["I"])] == [
        (x["label"], x["proved"], x["units"], x["bits"]) for x in old["rows"]],
        "model_identical": old["model_state"] == gens["I"]["model_state"]}
    out["reproduces_attempt4"] = repro

    # the gate
    a_ = res["S_vs_I"]
    b_ = res["IS_vs_I"]
    clause = {
        "a": a_["net"] >= MIN_NET and len(a_["gained"]) > len(a_["lost"]) and a_["holm_p"] < 0.05,
        "b": len(b_["gained"]) > len(b_["lost"]) and b_["holm_p"] < 0.05,
        "c": len(gains) > 0 and 2 * len(through) >= len(gains),
        "d": ratio <= CPU_FACTOR or bool(matched and matched.get("in_band") and matched["net"] >= MIN_NET
                                         and matched["p"] < 0.05),
        "e": valid_all,
    }
    out["gate"] = {"clauses": clause, "passed": all(clause.values())}
    json.dump(out, open(os.path.join(OUT, "reading.json"), "w"), indent=1)
    print(json.dumps({"gate": out["gate"], "arms": {a: (v["proved"], v["cpu_ms_per_unit"], v["goals_dropped"])
                                                     for a, v in arms.items()},
                      "comparisons": {k: (v["net"], len(v["gained"]), len(v["lost"]), v["p"], v.get("holm_p"))
                                      for k, v in res.items()},
                      "compute": out["compute"], "replay": out["replay"], "repro": repro}, indent=1))
    return out
