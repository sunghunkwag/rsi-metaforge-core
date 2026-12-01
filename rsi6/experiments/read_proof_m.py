"""Design m read by its plan (``rsi6/results/design_m_20261201/PLAN.md``).

    python -m rsi6.experiments.read_proof_m --chain <m-chain.json> --control <m-control.json> --out reading.json

Every proof of the chain, of the control and of the frozen tests is given to the kernel's checker again. The chain's
first sight is read against nothing learned and design p's models from their records (the same theorems, the same
library, the same search), against the same chain's model frozen after S2, and against the control's first sight.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

from rsi6.experiments.dev_proof_m import World

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(os.path.dirname(HERE), "runs")
CHECK = os.path.join(os.path.dirname(HERE), "results", "zf_class_check_20261130")


def sign_test(gained: int, lost: int) -> float:
    """One-sided: the chance of at least ``gained`` of ``gained + lost`` when each is as likely as not."""
    n = gained + lost
    return sum(math.comb(n, i) for i in range(gained, n + 1)) / 2 ** n if n else 1.0


def recorded(key: str, budget: int) -> dict:
    """label -> proved, for a frozen model of design p (or nothing learned) on the three later sections."""
    out = {}
    with open(os.path.join(RUNS, f"dev-proof-p-test-{key}-{budget}.json")) as f:
        out.update({r["label"]: r["proved"] for r in json.load(f)["rows"]})
    with open(os.path.join(CHECK, f"check-{key}-{budget}.json")) as f:
        out.update({r["label"]: r["proved"] for r in json.load(f)["rows"]})
    return out


def vs(a: set, b: set) -> dict:
    return {"difference": len(a) - len(b), "gained": len(a - b), "lost": len(b - a), "sign_test": round(sign_test(len(a - b), len(b - a)), 4)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chain", required=True)
    ap.add_argument("--control", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    sys.setrecursionlimit(20000)
    world = World()
    chain, control = json.load(open(args.chain)), json.load(open(args.control))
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
           "units": {"chain": chain["report"]["units"], "control": control["report"]["units"]},
           "chain": chain["report"], "control": control["report"]}
    first_half, second_half, moving = [], [], []
    for s, (name, _) in enumerate(world.sections):
        labels = world.theorems[s]
        n = len(labels)
        got = {l for l in labels if chain["first"][l]["proved"]}
        ctl = {l for l in labels if control["first"][l]["proved"]}
        row = {"section": name, "n": n, "first_sight": {"chain": len(got), "control": len(ctl)},
               "held_at_the_end": sum(1 for l in labels if l in chain["proofs"]),
               "blocks": [p["first_sight"] for p in chain["passes"] if p["section"] == s and p["phase"] == "first"],
               "coming_back": [p["new"] for p in chain["passes"] if p["section"] == s and p["phase"] == "revisit"]}
        if s > 0:
            n0, n3 = {l for l in labels if none[l]}, {l for l in labels if m3[l]}
            row["first_sight"].update({"nothing learned (record)": len(n0), "design p's M3 (record)": len(n3)})
            row["chain_vs_nothing_learned"] = vs(got, n0)
            row["chain_vs_control"] = vs(got, ctl)
            row["chain_vs_M3"] = vs(got, n3)
            a, b = row["chain_vs_nothing_learned"], row["chain_vs_control"]
            first_half.append(a["difference"] >= math.ceil(0.02 * n) and a["gained"] > a["lost"])
            second_half.append(b["difference"] >= math.ceil(0.01 * n) and b["gained"] > b["lost"])
            row["needed"] = {"first_half": math.ceil(0.02 * n), "moving_on": math.ceil(0.02 * n), "second_half": math.ceil(0.01 * n)}
            key = (after_s2, name, 20000)
            if s > 1 and key in frozen:
                f = frozen[key]
                row["first_sight"]["the chain's model frozen after S2"] = len(f)
                c = row["chain_vs_frozen_after_S2"] = vs(got, f)
                moving.append(c["difference"] >= math.ceil(0.02 * n) and c["gained"] > c["lost"] and c["sign_test"] <= 0.05)
        out["sections"].append(row)
    out["frozen_tests"] = [{"model_before": t["model_before"], "section": t["section"], "budget": t["budget"],
                            "proved": t["proved"], "of": t["of"], "units": t["units"]} for t in chain["tests"]]
    m3_100 = recorded("M3", 100000)
    out["design_p_M3_at_100000"] = {name: sum(m3_100[l] for l in world.theorems[s]) for s, (name, _) in enumerate(world.sections) if s > 0}
    out["first_half_holds"] = all(first_half)
    out["moving_on_helps"] = len(moving) == 2 and all(moving)
    out["second_half_holds"] = all(second_half)
    out["rules"] = {"first_half": first_half, "moving_on": moving, "second_half": second_half}
    json.dump(out, open(args.out, "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k not in ("chain", "control")}, indent=1))


if __name__ == "__main__":
    main()
