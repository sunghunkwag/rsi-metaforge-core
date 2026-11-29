"""Read the runs of design x by the rules of ``rsi6/results/design_x_20261129/PLAN.md``.

    python -m rsi6.experiments.read_proof_x > rsi6/results/design_x_20261129/reading.json

It reads ``rsi6/runs/dev-proof-x-chain.json``, ``dev-proof-x-control.json`` and
``dev-proof-x-test-<key>-<budget>.json`` for the keys none, depth, M1, M2, M3, Q and the budgets
20000 and 100000.
"""
from __future__ import annotations

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(os.path.dirname(HERE), "runs")
BUDGETS = (20000, 100000)
KEYS = {"T0": "none", "Tdepth": "depth", "T1": "M1", "T2": "M2", "T3": "M3", "TQ": "Q"}
# the test part's sections, by position among its readable theorems (the pool's 850 to 956, 956 to 1066, 1066 on)
TEST_SECTIONS = (("disjunction", 0, 106), ("mixed connectives", 106, 216), ("every later section", 216, 10 ** 6))


def load(name):
    p = os.path.join(RUNS, name)
    return json.load(open(p)) if os.path.exists(p) else None


def proved(rows) -> set:
    return {r["label"] for r in rows if r.get("proved")}


def versus(got, a, b) -> dict:
    return {"difference": len(got[a]) - len(got[b]), "gained": len(got[a] - got[b]), "lost": len(got[b] - got[a])}


def main() -> None:
    chain, control = load("dev-proof-x-chain.json"), load("dev-proof-x-control.json")
    gens = dict(chain["generations"]) if chain else {}
    if control:
        gens.update(control["generations"])
    out = {"train": {}, "tests": {}, "readings": {}}
    for k, g in gens.items():
        out["train"][k] = {
            "proved": g["proved"], "of": g["theorems"], "per_section": g["per_section"],
            "gate": {"impbi": g["impbi"], "biimp": g["biimp"]},
            "valid": not g["rejected"] and g["spent_total"] <= g["allowance_total"] + 1e-6,
            "allowance_total": g["allowance_total"], "spent_total": g["spent_total"],
            "units_on_retries": sum(r["used"] for r in g["retries"]), "retries": len(g["retries"]),
            "retries_proved": sum(1 for r in g["retries"] if r["proved"]),
            "seconds": g["seconds"], "cpu_seconds": g["cpu_seconds"], "events": g["events"],
            "improver_seconds": g.get("improver_seconds"),
            "observers": ["|".join(s) for s in g["model_state"]["specs"]], "l2": g["model_state"]["l2"],
            "chosen": g["model_state"].get("chosen", [])}
    for budget in BUDGETS:
        tests = {t: load(f"dev-proof-x-test-{key}-{budget}.json") for t, key in KEYS.items()}
        tests = {t: v for t, v in tests.items() if v is not None}
        got = {t: proved(v["rows"]) for t, v in tests.items()}
        b = str(budget)
        out["tests"][b] = {}
        for t, v in tests.items():
            labels = [r["label"] for r in v["rows"]]
            out["tests"][b][t] = {"proved": v["proved"], "of": v["of"], "units": v["units"],
                                  "seconds": v["seconds"], "cpu_seconds": v["cpu_seconds"], "rejected": v["rejected"],
                                  "per_section": {name: sum(1 for lab in labels[lo:hi] if lab in got[t])
                                                  for name, lo, hi in TEST_SECTIONS}}
        if not {"T0", "T1"} <= set(got):
            continue
        of = tests["T0"]["of"]
        need2, need1 = -(-2 * of // 100), -(-of // 100)
        r = {"needed": {"first_half": need2, "second_half": need1}, "test_theorems": of,
             "valid": not any(v["rejected"] for v in tests.values())}
        r["T1_vs_T0"] = versus(got, "T1", "T0")
        r["first_half_holds"] = r["T1_vs_T0"]["difference"] >= need2 and r["T1_vs_T0"]["gained"] > r["T1_vs_T0"]["lost"]
        if "Tdepth" in got:
            r["T1_vs_Tdepth"] = versus(got, "T1", "Tdepth")
        if {"T2", "T3", "TQ"} <= set(got):
            v21, v32, v3q = versus(got, "T2", "T1"), versus(got, "T3", "T2"), versus(got, "T3", "TQ")
            r.update({"T2_vs_T1": v21, "T3_vs_T2": v32, "T3_vs_TQ": v3q, "T2_vs_TQ": versus(got, "T2", "TQ"),
                      "TQ_vs_T1": versus(got, "TQ", "T1")})
            r["second_half_parts"] = {
                "T2 at least T1 + 1%, gained > lost": v21["difference"] >= need1 and v21["gained"] > v21["lost"],
                "T3 not below T2": v32["difference"] >= 0,
                "T3 at least TQ + 1%, gained > lost": v3q["difference"] >= need1 and v3q["gained"] > v3q["lost"]}
            r["second_half_holds"] = all(r["second_half_parts"].values())
        out["readings"][b] = r
    rd = [out["readings"].get(str(b), {}) for b in BUDGETS]
    out["first_half_holds_at_both_budgets"] = all(x.get("first_half_holds") for x in rd) if all(rd) else None
    out["second_half_holds_at_both_budgets"] = (all(x.get("second_half_holds") for x in rd)
                                                if all("second_half_holds" in x for x in rd) else None)
    out["valid"] = (all(x.get("valid") for x in rd) and all(g["valid"] for g in out["train"].values())) if all(rd) else None
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
