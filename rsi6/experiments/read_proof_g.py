"""Read the further generations of design x's chain, in development, by ``rsi6/results/generations_20261201/PLAN.md``.

    python -m rsi6.experiments.read_proof_g > rsi6/results/generations_20261201/reading.json

It reads design p's records (generations 1 to 3, their tests) and ``rsi6/runs/dev-proof-g-chain.json`` (M4, M5, M6),
``dev-proof-g-control-r.json`` (R), ``dev-proof-g-control-q6.json`` (Q6) and ``dev-proof-g-test-<key>-<budget>.json``.
Two models with the same state are one model: the later one's test is the earlier one's.
"""
from __future__ import annotations

import json
import os

from rsi6.kernel import ledger as ledgers

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(os.path.dirname(HERE), "runs")
BUDGETS = (20000, 100000)
MODELS = (("M1", "dev-proof-p-chain.json", "p"), ("M2", "dev-proof-p-chain.json", "p"), ("M3", "dev-proof-p-chain.json", "p"),
          ("Q", "dev-proof-p-control.json", "p"), ("M4", "dev-proof-g-chain.json", "g"), ("M5", "dev-proof-g-chain.json", "g"),
          ("M6", "dev-proof-g-chain.json", "g"), ("Q6", "dev-proof-g-control-q6.json", "g"), ("R", "dev-proof-g-control-r.json", "g"))
TEST_SECTIONS = (("auxiliary axiom schemes", 0, 379), ("uniqueness and unique existence", 379, 10 ** 6))


def load(name):
    p = os.path.join(RUNS, name)
    if not os.path.exists(p):
        return None
    with open(p) as f:
        return json.load(f)


def versus(a: set, b: set) -> dict:
    return {"difference": len(a) - len(b), "gained": len(a - b), "lost": len(b - a)}


def main() -> None:
    out = {"train": {}, "same_model": {}, "tests": {}, "readings": {}}
    digests, source = {}, {}
    for key, record, family in MODELS:
        rec = load(record)
        if rec is None or key not in rec["generations"]:
            continue
        g = rec["generations"][key]
        d = ledgers.digest(g["model_state"])
        source[key] = digests.setdefault(d, key)
        if source[key] != key:
            out["same_model"][key] = source[key]
        first = [r for r in g["rows"] if r["proved"] and r.get("how") == "first"]
        out["train"][key] = {
            "proved": g["proved"], "of": g["theorems"], "proved_by_a_first_attempt": len(first),
            "valid": not g["rejected"] and g["spent_total"] <= g["allowance_total"] + 1e-6,
            "allowance_total": g["allowance_total"], "spent_total": g["spent_total"],
            "units_on_retries": sum(r["used"] for r in g["retries"]), "retries": len(g["retries"]),
            "retries_proved": sum(1 for r in g["retries"] if r["proved"]),
            "kernel_refusals_before_acceptance": g.get("kernel_refusals_before_acceptance"),
            "cpu_seconds": g["cpu_seconds"], "attempts_from_log": g.get("attempts_from_log"), "events": g["events"],
            "observers": len(g["model_state"]["specs"]), "l2": g["model_state"]["l2"], "state_digest": d}
    names = {"M3": "T3", "M4": "T4", "M5": "T5", "M6": "T6", "Q6": "TQ6", "R": "TR", "M1": "T1", "M2": "T2", "Q": "TQ"}
    for budget in BUDGETS:
        got, b = {}, str(budget)
        out["tests"][b] = {}
        for key, _, family in MODELS:
            if key not in source:
                continue
            src = source[key]
            fam = next(f for k, _, f in MODELS if k == src)
            t = load(f"dev-proof-{fam}-test-{src}-{budget}.json")
            if t is None:
                continue
            labels = [r["label"] for r in t["rows"]]
            got[names[key]] = {r["label"] for r in t["rows"] if r["proved"]}
            out["tests"][b][names[key]] = {"proved": t["proved"], "of": t["of"], "units": t["units"], "rejected": t["rejected"],
                                           "per_section": {name: sum(1 for lab in labels[lo:hi] if lab in got[names[key]])
                                                           for name, lo, hi in TEST_SECTIONS}}
        if not {"T3", "T4", "T5", "T6", "TQ6", "TR"} <= set(got):
            continue
        of = out["tests"][b]["T3"]["of"]
        need = -(-of // 100)

        def above(v):
            return v["difference"] >= need and v["gained"] > v["lost"]

        r = {"needed": need, "test_theorems": of, "valid": not any(v["rejected"] for v in out["tests"][b].values()),
             "steps": {f"T{i + 1}_vs_T{i}": versus(got[f"T{i + 1}"], got[f"T{i}"]) for i in range(1, 6) if f"T{i}" in got},
             "T6_vs_T3": versus(got["T6"], got["T3"]), "T6_vs_TQ6": versus(got["T6"], got["TQ6"]),
             "T6_vs_TR": versus(got["T6"], got["TR"])}
        r["rules"] = {"a": all(r["steps"][f"T{i + 1}_vs_T{i}"]["difference"] >= 0 for i in (3, 4, 5)),
                      "b": above(r["T6_vs_T3"]), "c": above(r["T6_vs_TQ6"]), "d": above(r["T6_vs_TR"])}
        r["extension"] = all(r["rules"].values())
        out["readings"][b] = r
    rd = [out["readings"].get(str(b)) for b in BUDGETS]
    out["extension_holds_at_both_budgets"] = all(x["extension"] for x in rd) if all(rd) else None
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
