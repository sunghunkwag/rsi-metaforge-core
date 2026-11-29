"""Read the runs of design k by the rules of ``rsi6/results/design_k_20261129/PLAN.md``.

    python -m rsi6.experiments.read_proof_k > rsi6/results/design_k_20261129/reading.json

T3 is design k's (``rsi6/runs/dev-proof-k-test-M3-<budget>.json``); T0, the prover of the form, T1, T2 and TQ are
design x's records, which hold only if design k's M1 and M2 are design x's (checked here; the reading refuses
otherwise). The plan's rules are design x's.
"""
from __future__ import annotations

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(os.path.dirname(HERE), "runs")
BUDGETS = (20000, 100000)
FILES = {"T0": "dev-proof-x-test-none-{b}.json", "Tdepth": "dev-proof-x-test-depth-{b}.json",
         "T1": "dev-proof-x-test-M1-{b}.json", "TQ": "dev-proof-x-test-Q-{b}.json",
         "T2": "dev-proof-x-test-M2-{b}.json", "T3": "dev-proof-k-test-M3-{b}.json"}
TEST_SECTIONS = (("disjunction", 0, 106), ("mixed connectives", 106, 216), ("every later section", 216, 10 ** 6))


def load(name):
    p = os.path.join(RUNS, name)
    return json.load(open(p)) if os.path.exists(p) else None


def proved(rows) -> set:
    return {r["label"] for r in rows if r.get("proved")}


def versus(got, a, b) -> dict:
    return {"difference": len(got[a]) - len(got[b]), "gained": len(got[a] - got[b]), "lost": len(got[b] - got[a])}


def main() -> None:
    chain, xchain = load("dev-proof-k-chain.json"), load("dev-proof-x-chain.json")
    out = {"train": {}, "tests": {}, "readings": {}, "models": {}}
    for k, g in (chain or {}).get("generations", {}).items():
        out["train"][k] = {
            "proved": g["proved"], "of": g["theorems"], "per_section": g["per_section"],
            "gate": {"impbi": g["impbi"], "biimp": g["biimp"]},
            "valid": not g["rejected"] and g["spent_total"] <= g["allowance_total"] + 1e-6,
            "spent_total": g["spent_total"], "allowance_total": g["allowance_total"],
            "seconds": g["seconds"], "cpu_seconds": g["cpu_seconds"], "events": g["events"],
            "events_per_kind": g.get("events_per_kind"),
            "search_taken_from_an_earlier_run": g.get("search_taken_from_an_earlier_run"),
            "observers": ["|".join(s) for s in g["model_state"]["specs"]], "l2": g["model_state"]["l2"],
            "chosen": g["model_state"].get("chosen", [])}
        if xchain and k in xchain["generations"]:
            xs = {tuple(s) for s in xchain["generations"][k]["model_state"]["specs"]}
            ys = {tuple(s) for s in g["model_state"]["specs"]}
            out["models"][k] = {"same_as_design_x": json.dumps(g["model_state"], sort_keys=True)
                                == json.dumps(xchain["generations"][k]["model_state"], sort_keys=True),
                                "observers_in_common": len(xs & ys), "only_y": len(ys - xs), "only_x": len(xs - ys)}
    shared = all(out["models"].get(k, {}).get("same_as_design_x") for k in ("M1", "M2"))
    out["M1_and_M2_are_design_x"] = shared
    if not shared:
        print(json.dumps(out, indent=1))
        raise SystemExit("design k's M1 or M2 is not design x's: design x's tests do not stand for them")
    for budget in BUDGETS:
        tests = {t: load(f.format(b=budget)) for t, f in FILES.items()}
        tests = {t: v for t, v in tests.items() if v is not None}
        got = {t: proved(v["rows"]) for t, v in tests.items()}
        b = str(budget)
        out["tests"][b] = {}
        for t, v in tests.items():
            labels = [r["label"] for r in v["rows"]]
            out["tests"][b][t] = {"proved": v["proved"], "of": v["of"], "units": v["units"],
                                  "cpu_seconds": v["cpu_seconds"], "rejected": v["rejected"],
                                  "per_section": {name: sum(1 for lab in labels[lo:hi] if lab in got[t])
                                                  for name, lo, hi in TEST_SECTIONS}}
        if not {"T0", "T1", "T2", "T3", "TQ"} <= set(got):
            continue
        of = tests["T0"]["of"]
        need2, need1 = -(-2 * of // 100), -(-of // 100)
        r = {"needed": {"first_half": need2, "second_half": need1}, "test_theorems": of,
             "valid": not any(v["rejected"] for v in tests.values())}
        r["T1_vs_T0"] = versus(got, "T1", "T0")
        r["first_half_holds"] = r["T1_vs_T0"]["difference"] >= need2 and r["T1_vs_T0"]["gained"] > r["T1_vs_T0"]["lost"]
        v21, v32, v3q = versus(got, "T2", "T1"), versus(got, "T3", "T2"), versus(got, "T3", "TQ")
        r.update({"T2_vs_T1": v21, "T3_vs_T2": v32, "T3_vs_TQ": v3q, "T2_vs_TQ": versus(got, "T2", "TQ")})
        r["second_half_parts"] = {
            "T2 at least T1 + 1%, gained > lost": v21["difference"] >= need1 and v21["gained"] > v21["lost"],
            "T3 not below T2": v32["difference"] >= 0,
            "T3 at least TQ + 1%, gained > lost": v3q["difference"] >= need1 and v3q["gained"] > v3q["lost"]}
        r["second_half_holds"] = all(r["second_half_parts"].values())
        out["readings"][b] = r
    rd = [out["readings"].get(str(b)) for b in BUDGETS]
    complete = all(x is not None for x in rd)
    out["first_half_holds_at_both_budgets"] = all(x["first_half_holds"] for x in rd) if complete else None
    out["second_half_holds_at_both_budgets"] = all(x["second_half_holds"] for x in rd) if complete else None
    out["valid"] = (all(x["valid"] for x in rd) and all(g["valid"] for g in out["train"].values())) if complete else None
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
