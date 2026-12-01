"""Design u read by its plan (``rsi6/results/design_u_20261201/PLAN.md``).

    python -m rsi6.experiments.read_proof_u --chain <u-chain.json> --control <u-control.json> --out reading.json

Design m's three rules, unchanged, and one more: the memory helps if on each later section the chain's first sight is
at least ceil(1% of n) above design m's (``rsi6/runs/dev-proof-m-chain.json``) with more gained than lost. Every proof
of the chain, of the control and of the frozen tests is given to the kernel's checker again.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

from rsi6.experiments.dev_proof_m import World
from rsi6.experiments.read_proof_m import RUNS, recorded, vs


def has_used(state: dict) -> list:
    return ["|".join(s) for s in state["specs"] if "used" in s]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chain", required=True)
    ap.add_argument("--control", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    sys.setrecursionlimit(20000)
    world = World()
    chain, control = json.load(open(args.chain)), json.load(open(args.control))
    with open(os.path.join(RUNS, "dev-proof-m-chain.json")) as f:
        design_m = json.load(f)
    checked = 0
    for run in (chain, control):
        for label, proof in run["proofs"].items():
            world.db.verify(label, proof)
            checked += 1
        for label, row in run["first"].items():
            if row["proved"]:
                world.db.verify(label, row["proof"])
                checked += 1
    for t in chain["tests"]:
        for row in t["rows"]:
            if row["proved"]:
                world.db.verify(row["label"], row["proof"])
                checked += 1
    none, m3 = recorded("none", 20000), recorded("M3", 20000)
    frozen = {(t["model_before"], t["section"], int(t["budget"])): {r["label"] for r in t["rows"] if r["proved"]} for t in chain["tests"]}
    after_s2 = world.sections[1][0]
    out = {"proofs_checked_by_the_kernel": checked, "K": chain["K"], "B": chain["B"], "G": chain["G"], "sections": [],
           "units": {"chain": chain["report"]["units"], "control": control["report"]["units"], "design m": design_m["report"]["units"]},
           "chain": chain["report"], "control": control["report"],
           "memory": {"chain": chain["memory"], "control": control["memory"],
                      "used_in_the_chain's_model": {"before " + s["before"]: has_used(s["model_state"]) for s in chain["snapshots"]},
                      "used_in_the_chain's_last_model": has_used(chain["model_state"]),
                      "used_in_the_control's_last_model": has_used(control["model_state"]),
                      "observers_of_the_last_model": ["|".join(s) for s in chain["model_state"]["specs"]]}}
    first_half, second_half, moving, memory = [], [], [], []
    for s, (name, _) in enumerate(world.sections):
        labels = world.theorems[s]
        n = len(labels)
        got = {l for l in labels if chain["first"][l]["proved"]}
        ctl = {l for l in labels if control["first"][l]["proved"]}
        dm = {l for l in labels if design_m["first"][l]["proved"]}
        row = {"section": name, "n": n, "first_sight": {"chain": len(got), "control": len(ctl), "design m": len(dm)},
               "held_at_the_end": sum(1 for l in labels if l in chain["proofs"]),
               "blocks": [p["first_sight"] for p in chain["passes"] if p["section"] == s and p["phase"] == "first"],
               "coming_back": [p["new"] for p in chain["passes"] if p["section"] == s and p["phase"] == "revisit"],
               "chain_vs_design_m": vs(got, dm)}
        if s > 0:
            n0, n3 = {l for l in labels if none[l]}, {l for l in labels if m3[l]}
            row["first_sight"].update({"nothing learned (record)": len(n0), "design p's M3 (record)": len(n3)})
            row["chain_vs_nothing_learned"] = vs(got, n0)
            row["chain_vs_control"] = vs(got, ctl)
            row["chain_vs_M3"] = vs(got, n3)
            a, b, c = row["chain_vs_nothing_learned"], row["chain_vs_control"], row["chain_vs_design_m"]
            first_half.append(a["difference"] >= math.ceil(0.02 * n) and a["gained"] > a["lost"])
            second_half.append(b["difference"] >= math.ceil(0.01 * n) and b["gained"] > b["lost"])
            memory.append(c["difference"] >= math.ceil(0.01 * n) and c["gained"] > c["lost"])
            row["needed"] = {"first_half": math.ceil(0.02 * n), "moving_on": math.ceil(0.02 * n),
                             "second_half": math.ceil(0.01 * n), "memory": math.ceil(0.01 * n)}
            key = (after_s2, name, 20000)
            if s > 1 and key in frozen:
                f = frozen[key]
                row["first_sight"]["the chain's model frozen after S2"] = len(f)
                d = row["chain_vs_frozen_after_S2"] = vs(got, f)
                moving.append(d["difference"] >= math.ceil(0.02 * n) and d["gained"] > d["lost"] and d["sign_test"] <= 0.05)
        out["sections"].append(row)
    out["frozen_tests"] = [{"model_before": t["model_before"], "section": t["section"], "budget": t["budget"],
                            "proved": t["proved"], "of": t["of"], "units": t["units"]} for t in chain["tests"]]
    out["design_m_frozen_tests"] = [{"model_before": t["model_before"], "section": t["section"], "budget": t["budget"],
                                     "proved": t["proved"], "of": t["of"]} for t in design_m["tests"]]
    m3_100 = recorded("M3", 100000)
    out["design_p_M3_at_100000"] = {name: sum(m3_100[l] for l in world.theorems[s]) for s, (name, _) in enumerate(world.sections) if s > 0}
    out["first_half_holds"] = all(first_half)
    out["moving_on_helps"] = len(moving) == 2 and all(moving)
    out["second_half_holds"] = all(second_half)
    out["the_memory_helps"] = all(memory)
    out["rules"] = {"first_half": first_half, "moving_on": moving, "second_half": second_half, "memory": memory}
    json.dump(out, open(args.out, "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k not in ("chain", "control")}, indent=1))


if __name__ == "__main__":
    main()
