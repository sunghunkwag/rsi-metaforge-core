"""The reading of Track A, attempt 4 (``rsi6/results/lemma_invention_4_20261213/PLAN.md``), written before the runs.

    python -m rsi6.experiments.dev_lemma_invention_4 read

Reads ``raw/`` and writes ``reading.json``: every accepted proof of every arm checked again by both checkers on the
database text the arm read; the paired comparisons (exact McNemar) with Holm's correction across the family of the
line, which counts the two comparisons of each of attempts 1 to 3 (``RESEARCH_PLAN.md``, section 14.2); the use of the
kept lemmas; the observers of ``inv`` the improver chose; CPU per unit; the CPU-matched control if one was due; the
replay; the arms that must equal earlier records; and the gate, whose clauses are attempt 1's.
"""
from __future__ import annotations

import json
import os

from rsi6.experiments import independent_check as ic
from rsi6.experiments.dev_lemma_invention_4 import (A1, A2, A3, ARMS_GEN, ARMS_TEST, OUT, SCRATCH, arm_text, lemmas,
                                                   panel, setmm_text, sha)
from rsi6.experiments.paired import holm, mcnemar
from rsi6.experiments.pred_sections import dev_text, ranges
from rsi6.kernel.metamath import Database, Rejected

FAMILY = ("L_vs_I", "L_vs_R")                     # this attempt's; attempts 1 to 3's join them in Holm's correction
EARLIER = {"attempt1": A1, "attempt2": A2, "attempt3": A3}
MIN_NET = 5                                        # 1% of the 504 theorems of the panel (attempt 1's clause (a))
CPU_FACTOR = 1.15


def _load(name):
    path = os.path.join(OUT, "raw", f"{name}.json")
    return json.load(open(path)) if os.path.exists(path) else None


def _check_all(text: str, arm: str, proofs: dict) -> dict:
    """Every proof of ``proofs`` (label -> labels) checked by both checkers on the arm's development text."""
    dt = dev_text(arm_text(text, arm))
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


def _same_rows(a, b) -> bool:
    key = ("label", "proved", "units", "bits", "lemmas")
    return [tuple(x[k] for k in key) for x in a["rows"]] == [tuple(x[k] for k in key) for x in b["rows"]]


def _same(old_path: str, new) -> dict:
    old = json.load(open(old_path))
    return {"rows_identical": _same_rows(old, new), "proofs_identical": old["proofs"] == new["proofs"]}


def read() -> dict:
    text, digest = setmm_text()
    items = panel()
    tests = {a: _load(f"test_{a}") for a in ARMS_TEST}
    gens = {a: _load(f"gen_{a}") for a in ARMS_GEN}
    missing = [f"test_{a}" for a, t in tests.items() if t is None] + [f"gen_{a}" for a, g in gens.items() if g is None]
    out = {"set.mm sha256": digest, "panel": {"of": len(items), "file": os.path.relpath(A1, OUT) + "/panel_dev.json"},
           "missing": missing}
    if missing:
        json.dump(out, open(os.path.join(OUT, "reading.json"), "w"), indent=1)
        print("missing:", missing)
        return out

    # validity: both checkers on every accepted proof the counts rest on, and on every lemma (attempt 3's check of the
    # lemmas, on the files pinned by its FROZEN_INVENTION.sha256)
    validity = {}
    for a in ARMS_TEST:
        validity[f"test_{a}"] = _check_all(text, a, tests[a]["proofs"])
    for a in ARMS_GEN:
        validity[f"gen_{a}"] = _check_all(text, a, gens[a]["proofs"])
    lem = {a: lemmas(a) for a in ("L", "R")}
    out["validity"] = {k: {"proofs": v["proofs"], "refused": len(v["refused"]), "examples": v["refused"][:5]}
                       for k, v in validity.items()}
    out["lemmas_accepted_by_both"] = {a: lem[a]["all_accepted_by_both"] for a in lem}
    valid = all(v["refused"] == [] for v in validity.values()) and all(out["lemmas_accepted_by_both"].values())

    solved = {a: {x["label"] for x in t["rows"] if x["proved"]} for a, t in tests.items()}
    for a, t in tests.items():
        assert [x["label"] for x in t["rows"]] == items, f"test {a} was not run on the fixed panel"

    def cmp(x, y):
        return mcnemar(solved[x], solved[y], items=items)

    comps = {"L_vs_I": cmp("L", "I"), "L_vs_R": cmp("L", "R"), "L_vs_H": cmp("L", "H"), "L_vs_T0": cmp("L", "T0"),
             "I_vs_T0": cmp("I", "T0"), "R_vs_I": cmp("R", "I"), "H_vs_I": cmp("H", "I"),
             "IL_vs_I": cmp("IL", "I"), "L_vs_IL": cmp("L", "IL")}
    # the family: this attempt's two comparisons and the two of each earlier attempt (section 14.2)
    pvals = {f"attempt4_{k}": comps[k]["p"] for k in FAMILY}
    for name, folder in EARLIER.items():
        earlier = json.load(open(os.path.join(folder, "reading.json")))
        pvals.update({f"{name}_{k}": earlier["comparisons"][k]["p"] for k in FAMILY})
    fam = holm(pvals)
    for k in FAMILY:
        comps[k]["holm_adjusted"] = fam[f"attempt4_{k}"]["adjusted"]
    out["family"] = fam
    out["proved"] = {a: len(solved[a]) for a in ARMS_TEST}
    out["comparisons"] = comps

    # the sections of the panel
    r = ranges(text)
    db = Database.read(dev_text(text))
    uniq = r["section_starts"][2]
    sec = {lab: ("uniqueness" if db.assertions[lab].index >= uniq else "auxiliary") for lab in items}
    out["by_section"] = {a: {s: sum(1 for lab in solved[a] if sec[lab] == s) for s in ("auxiliary", "uniqueness")}
                         for a in ARMS_TEST}
    out["by_section"]["of"] = {s: sum(1 for lab in items if sec[lab] == s) for s in ("auxiliary", "uniqueness")}

    # the observers of inv the improver chose (arms L and R), and the record they were chosen on
    out["inv_observers"] = {a: {"primitives": gens[a]["model_primitives"], "observers": len(gens[a]["model_state"]["specs"]),
                                "holding_inv": gens[a]["inv_observers"], "chosen": gens[a]["model_state"]["chosen"],
                                "events": gens[a]["events"], "events_offering_invented": gens[a]["events_offering_invented"],
                                "events_choosing_invented": gens[a]["events_choosing_invented"]} for a in ("L", "R")}

    # use of the kept lemmas (L), and of R's fragments
    rows = {a: {x["label"]: x for x in tests[a]["rows"]} for a in ARMS_TEST}
    gain = sorted(solved["L"] - solved["I"])
    gain_with = [lab for lab in gain if rows["L"][lab]["lemmas"]]
    uses = {}
    for a in ("L", "IL", "R"):
        u = {}
        for x in tests[a]["rows"]:
            for lab in x["lemmas"]:
                u[lab] = u.get(lab, 0) + 1
        uses[a] = dict(sorted(u.items()))
    uses_gen = {}
    for a in ("L", "R"):
        u = {}
        for x in gens[a]["rows"]:
            for lab in x["lemmas"]:
                u[lab] = u.get(lab, 0) + 1
        uses_gen[a] = dict(sorted(u.items()))
    sources = {x["label"]: set(x["sources"]) for x in lem["L"]["lemmas"]}
    gen_cites = [(x["label"], lab) for x in gens["L"]["rows"] for lab in x["lemmas"]]
    il_gain = sorted(solved["IL"] - solved["I"])
    out["reuse"] = {
        "lemmas": len(lem["L"]["lemmas"]),
        "L_test_proofs": len(solved["L"]),
        "L_test_proofs_citing_a_lemma": sum(1 for lab in solved["L"] if rows["L"][lab]["lemmas"]),
        "L_test_proofs_citing_a_lemma_also_proved_by_I": sum(1 for lab in solved["L"] & solved["I"]
                                                              if rows["L"][lab]["lemmas"]),
        "L_gain_over_I": len(gain), "L_gain_citing_a_lemma": len(gain_with), "L_gain_labels": gain,
        "L_gain_citing_labels": gain_with, "L_loss_to_I": sorted(solved["I"] - solved["L"]),
        "lemmas_used_on_panel": {a: len(uses[a]) for a in uses},
        "uses_per_lemma_test": uses,
        "IL_test_proofs_citing_a_lemma": sum(1 for lab in solved["IL"] if rows["IL"][lab]["lemmas"]),
        "IL_gain_over_I": len(il_gain), "IL_gain_citing_a_lemma": sum(1 for lab in il_gain if rows["IL"][lab]["lemmas"]),
        "IL_loss_to_I": sorted(solved["I"] - solved["IL"]),
        "L_vs_IL_gained_citing_a_lemma": sum(1 for lab in solved["L"] - solved["IL"] if rows["L"][lab]["lemmas"]),
        "gen_L_proofs_citing_a_lemma": gens["L"]["proofs_citing_lemmas"],
        "gen_L_citations": len(gen_cites),
        "gen_L_citations_on_a_source": sum(1 for th, lab in gen_cites if th in sources.get(lab, ())),
        "uses_per_lemma_gen": uses_gen,
        "R_test_proofs_citing_a_fragment": sum(1 for lab in solved["R"] if rows["R"][lab]["lemmas"]),
        "R_gen_proofs_citing_a_fragment": gens["R"]["proofs_citing_lemmas"],
    }
    # units on the theorems both L and I prove
    both = sorted(solved["L"] & solved["I"])
    out["units_on_common"] = {
        "theorems": len(both),
        "L_fewer": sum(1 for lab in both if rows["L"][lab]["units"] < rows["I"][lab]["units"]),
        "L_more": sum(1 for lab in both if rows["L"][lab]["units"] > rows["I"][lab]["units"]),
        "L_fewer_citing": sum(1 for lab in both if rows["L"][lab]["units"] < rows["I"][lab]["units"]
                              and rows["L"][lab]["lemmas"]),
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
                           "of": g["theorems"], "events": g["events"], "observers": len(g["model_state"]["specs"]),
                           "improver_cpu_seconds": g["improver_cpu_seconds"],
                           "ms_per_unit": round(1000 * g["cpu_seconds"] / max(g["units"], 1), 5)}
    ratio = cpu["test_L"]["ms_per_unit"] / cpu["test_I"]["ms_per_unit"]
    out["compute"] = cpu
    out["cpu_per_unit_ratio_L_over_I"] = round(ratio, 4)
    out["test_cpu_ratio_L_over_I"] = round(tests["L"]["cpu_seconds"] / tests["I"]["cpu_seconds"], 4)

    # the CPU-matched control, if one was due and run (section 14.3)
    matched = None
    if ratio > CPU_FACTOR:
        for name in sorted(os.listdir(os.path.join(OUT, "raw"))):
            if name.startswith("test_I_") and name.endswith(".json") and "replay" not in name:
                t = json.load(open(os.path.join(OUT, "raw", name)))
                if abs(t["cpu_seconds"] / tests["L"]["cpu_seconds"] - 1.0) <= 0.10:
                    s = {x["label"] for x in t["rows"] if x["proved"]}
                    matched = {"file": name, "budget": t["budget"], "cpu_seconds": t["cpu_seconds"],
                               "L_vs_matched_I": mcnemar(solved["L"], s, items=items)}
                    break
    out["cpu_matched_control"] = matched

    # the replay; the arms that must equal earlier records (the same deterministic runs)
    rep = _load("test_L_replay")
    out["replay_L"] = None if rep is None else {"rows_identical": _same_rows(rep, tests["L"]),
                                                "proofs_identical": rep["proofs"] == tests["L"]["proofs"]}
    same = {}
    for name in ("gen_I", "gen_H", "test_I", "test_H", "test_T0"):
        same[f"{name} = attempt 1's"] = _same(os.path.join(A1, "raw", f"{name}.json"), _load(name))
    # the search of L's and R's generation is attempt 3's (M6 holds no observer of inv): its rows and proofs must be
    # attempt 3's; and IL (M7I with L's lemmas, design x's search) must be attempt 3's IL
    for name in ("gen_L", "gen_R", "test_IL"):
        same[f"{name} = attempt 3's"] = _same(os.path.join(A3, "raw", f"{name}.json"), _load(name))
    out["identical_to_earlier"] = same
    earlier_l = {}
    for k, folder in EARLIER.items():
        old = json.load(open(os.path.join(folder, "raw", "test_L.json")))
        s = {x["label"] for x in old["rows"] if x["proved"]}
        earlier_l[k] = {"proved": len(s), "L4_vs_it": mcnemar(solved["L"], s, items=items)}
    out["earlier_L"] = earlier_l
    a3 = json.load(open(os.path.join(A3, "raw", "test_L.json")))
    a3_rows = {x["label"]: x for x in a3["rows"]}
    out["earlier_L"]["attempt3"]["proofs_citing_a_lemma"] = sum(1 for x in a3["rows"] if x["proved"] and x["lemmas"])

    # the gate (attempt 1's clauses; the family counts attempts 1 to 3)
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
    del a3_rows
    json.dump(out, open(os.path.join(OUT, "reading.json"), "w"), indent=1)
    print(json.dumps({k: out[k] for k in ("proved", "gate", "cpu_per_unit_ratio_L_over_I")}, indent=1))
    for k, v in comps.items():
        print(k, v)
    print("family:", fam)
    print("inv observers:", {k: sorted(v["holding_inv"]) for k, v in out["inv_observers"].items()})
    print("reuse:", {k: v for k, v in out["reuse"].items() if not isinstance(v, (list, dict))})
    print("identical to earlier:", same)
    return out
