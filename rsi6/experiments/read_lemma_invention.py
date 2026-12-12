"""The reading of Track A, attempt 1 (``rsi6/results/lemma_invention_20261211/PLAN.md``), written before the runs.

    python -m rsi6.experiments.dev_lemma_invention read

Reads ``raw/`` and writes ``reading.json``: every accepted proof of every arm checked again by the kernel's checker
and by the independent checker on the database text the arm read; the paired comparisons (exact McNemar, Holm
across the family the plan fixes); the reuse of the invented lemmas; CPU per unit; and the gate.
"""
from __future__ import annotations

import json
import os

from rsi6.experiments import independent_check as ic
from rsi6.experiments.dev_lemma_invention import (ARMS_GEN, ARMS_TEST, OUT, PACKAGE, PREFIX, SCRATCH, arm_text,
                                                 setmm_text, sha)
from rsi6.experiments.paired import holm, mcnemar
from rsi6.experiments.pred_sections import dev_text, ranges
from rsi6.kernel.metamath import Database, Rejected

M6_REFERENCE = os.path.join(PACKAGE, "runs", "dev-proof-g-test-M6-20000.json")
FAMILY = ("L_vs_I", "L_vs_R")
MIN_NET = 5                      # 1% of the 504 theorems of the panel
CPU_FACTOR = 1.15


def _load(name):
    path = os.path.join(OUT, "raw", f"{name}.json")
    return json.load(open(path)) if os.path.exists(path) else None


def _check_all(text: str, arm: str, proofs: dict) -> dict:
    """Every proof of ``proofs`` (label -> labels) checked by both checkers on the arm's development text."""
    full = arm_text(text, arm)
    dt = dev_text(full)
    path = os.path.join(SCRATCH, f"read_{arm}.mm")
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
    return {"proofs": len(proofs), "refused": refused, "dev_text_sha256": sha(dt.encode())}


def read() -> dict:
    text, digest = setmm_text()
    plan = json.load(open(os.path.join(OUT, "panel_dev.json")))
    panel = plan["panel"]
    tests = {a: _load(f"test_{a}") for a in ARMS_TEST}
    gens = {a: _load(f"gen_{a}") for a in ARMS_GEN}
    missing = [f"test_{a}" for a, t in tests.items() if t is None] + [f"gen_{a}" for a, g in gens.items() if g is None]
    out = {"set.mm sha256": digest, "panel": {"of": len(panel), "sha256": plan["sha256"]}, "missing": missing}
    if missing:
        json.dump(out, open(os.path.join(OUT, "reading.json"), "w"), indent=1)
        print("missing:", missing)
        return out

    # validity: both checkers on every accepted proof the counts rest on, and on every lemma
    validity = {}
    for a in ARMS_TEST:
        validity[f"test_{a}"] = _check_all(text, "I" if a == "T0" else a, tests[a]["proofs"])
    for a in ARMS_GEN:
        validity[f"gen_{a}"] = _check_all(text, a, gens[a]["proofs"])
    lemmas = {a: json.load(open(os.path.join(OUT, f"lemmas_{a}.json"))) for a in PREFIX}
    out["validity"] = {k: {"proofs": v["proofs"], "refused": len(v["refused"]), "examples": v["refused"][:5]}
                       for k, v in validity.items()}
    out["lemmas_accepted_by_both"] = {a: lemmas[a]["all_accepted_by_both"] for a in PREFIX}
    valid = all(v["refused"] == [] for v in validity.values()) and all(out["lemmas_accepted_by_both"].values())

    solved = {a: {x["label"] for x in t["rows"] if x["proved"]} for a, t in tests.items()}
    for a, t in tests.items():
        assert [x["label"] for x in t["rows"]] == panel, f"test {a} was not run on the fixed panel"

    def cmp(x, y):
        return mcnemar(solved[x], solved[y], items=panel)

    comps = {"L_vs_I": cmp("L", "I"), "L_vs_R": cmp("L", "R"), "L_vs_H": cmp("L", "H"), "L_vs_T0": cmp("L", "T0"),
             "I_vs_T0": cmp("I", "T0"), "R_vs_I": cmp("R", "I"), "H_vs_I": cmp("H", "I")}
    fam = holm({k: comps[k]["p"] for k in FAMILY})
    for k in FAMILY:
        comps[k]["holm_adjusted"] = fam[k]["adjusted"]
    out["proved"] = {a: len(solved[a]) for a in ARMS_TEST}
    out["comparisons"] = comps

    # the sections of the panel
    r = ranges(text)
    db = Database.read(dev_text(text))
    uniq = r["section_starts"][2]
    sec = {lab: ("uniqueness" if db.assertions[lab].index >= uniq else "auxiliary") for lab in panel}
    out["by_section"] = {a: {s: sum(1 for lab in solved[a] if sec[lab] == s) for s in ("auxiliary", "uniqueness")}
                         for a in ARMS_TEST}
    out["by_section"]["of"] = {s: sum(1 for lab in panel if sec[lab] == s) for s in ("auxiliary", "uniqueness")}

    # reuse of the invented lemmas
    rows_l = {x["label"]: x for x in tests["L"]["rows"]}
    gain = sorted(solved["L"] - solved["I"])
    gain_with = [lab for lab in gain if rows_l[lab]["lemmas"]]
    uses_test, uses_gen = {}, {}
    for x in tests["L"]["rows"]:
        for lab in x["lemmas"]:
            uses_test[lab] = uses_test.get(lab, 0) + 1
    for x in gens["L"]["rows"]:
        for lab in x["lemmas"]:
            uses_gen[lab] = uses_gen.get(lab, 0) + 1
    rows_r = {x["label"]: x for x in tests["R"]["rows"]}
    out["reuse"] = {
        "L_test_proofs": len(solved["L"]),
        "L_test_proofs_citing_a_lemma": sum(1 for lab in solved["L"] if rows_l[lab]["lemmas"]),
        "L_gain_over_I": len(gain), "L_gain_citing_a_lemma": len(gain_with), "L_gain_labels": gain,
        "L_gain_citing_labels": gain_with,
        "L_loss_to_I": sorted(solved["I"] - solved["L"]),
        "uses_per_lemma_test": dict(sorted(uses_test.items())), "uses_per_lemma_gen": dict(sorted(uses_gen.items())),
        "lemmas_used_on_panel": len(uses_test), "lemmas_used_in_generation": len(uses_gen),
        "lemmas": len(lemmas["L"]["lemmas"]),
        "L_gen_proofs_citing_a_lemma": gens["L"]["proofs_citing_lemmas"],
        "R_test_proofs_citing_a_lemma": sum(1 for lab in solved["R"] if rows_r[lab]["lemmas"]),
        "R_gen_proofs_citing_a_lemma": gens["R"]["proofs_citing_lemmas"],
        "lemmas_equal_to_panel_theorems": {a: [x["label"] for x in lemmas[a]["lemmas"] if x["equals_panel_theorem"]]
                                          for a in PREFIX},
    }

    # compute
    cpu = {}
    for a in ARMS_TEST:
        t = tests[a]
        cpu[f"test_{a}"] = {"units": t["units"], "cpu_seconds": t["cpu_seconds"],
                            "ms_per_unit": round(1000 * t["cpu_seconds"] / max(t["units"], 1), 5)}
    for a in ARMS_GEN:
        g = gens[a]
        cpu[f"gen_{a}"] = {"units": g["units"], "cpu_seconds": g["cpu_seconds"], "proved": g["proved"],
                           "of": g["theorems"], "events": g["events"],
                           "observers": len(g["model_state"]["specs"]),
                           "ms_per_unit": round(1000 * g["cpu_seconds"] / max(g["units"], 1), 5)}
    ratio = cpu["test_L"]["ms_per_unit"] / cpu["test_I"]["ms_per_unit"]
    total_ratio = tests["L"]["cpu_seconds"] / tests["I"]["cpu_seconds"]
    out["compute"] = cpu
    out["cpu_per_unit_ratio_L_over_I"] = round(ratio, 4)
    out["test_cpu_ratio_L_over_I"] = round(total_ratio, 4)

    # the CPU-matched control, if one was needed and run
    matched = None
    if ratio > CPU_FACTOR:
        for name in sorted(os.listdir(os.path.join(OUT, "raw"))):
            if name.startswith("test_I_") and name.endswith(".json") and "replay" not in name:
                t = json.load(open(os.path.join(OUT, "raw", name)))
                if abs(t["cpu_seconds"] / tests["L"]["cpu_seconds"] - 1.0) <= 0.10:
                    s = {x["label"] for x in t["rows"] if x["proved"]}
                    matched = {"file": name, "budget": t["budget"], "cpu_seconds": t["cpu_seconds"],
                               "L_vs_matched_I": mcnemar(solved["L"], s, items=panel)}
                    break
    out["cpu_matched_control"] = matched

    # replay of one arm
    rep = _load("test_L_replay")
    if rep is not None:
        same_rows = [(x["label"], x["proved"], x["units"], x["bits"], x["lemmas"]) for x in rep["rows"]] == \
                    [(x["label"], x["proved"], x["units"], x["bits"], x["lemmas"]) for x in tests["L"]["rows"]]
        out["replay_L"] = {"rows_identical": same_rows, "proofs_identical": rep["proofs"] == tests["L"]["proofs"]}
    else:
        out["replay_L"] = None

    # the committed test of M6 on the same panel (a reference: M6 is the chain's last model)
    ref = json.load(open(M6_REFERENCE))
    m6 = {x["label"] for x in ref["rows"] if x["proved"]}
    out["reference_M6"] = {"proved": len(m6), "same_panel": [x["label"] for x in ref["rows"]] == panel,
                           "L_vs_M6": mcnemar(solved["L"], m6, items=panel),
                           "I_vs_M6": mcnemar(solved["I"], m6, items=panel)}

    # the gate
    a = comps["L_vs_I"]
    b = comps["L_vs_R"]
    gate = {
        "a_L_beats_I": a["difference"] >= MIN_NET and a["gained"] > a["lost"] and a["holm_adjusted"] < 0.05,
        "b_L_beats_R": b["difference"] > 0 and b["gained"] > b["lost"] and b["holm_adjusted"] < 0.05,
        "c_gain_from_lemmas": len(gain) > 0 and 2 * len(gain_with) >= len(gain),
        "d_cpu": ratio <= CPU_FACTOR or (matched is not None and matched["L_vs_matched_I"]["difference"] >= MIN_NET
                                         and matched["L_vs_matched_I"]["p"] < 0.05),
        "e_valid": valid,
    }
    gate["passed"] = all(gate.values())
    out["gate"] = gate
    json.dump(out, open(os.path.join(OUT, "reading.json"), "w"), indent=1)
    print(json.dumps({k: out[k] for k in ("proved", "gate", "cpu_per_unit_ratio_L_over_I")}, indent=1))
    for k, v in comps.items():
        print(k, v)
    print("reuse:", {k: v for k, v in out["reuse"].items() if not isinstance(v, (list, dict))})
    return out
