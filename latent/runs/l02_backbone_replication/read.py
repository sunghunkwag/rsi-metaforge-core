"""The reading of L02, from ``raw/`` only (the rules are fixed in ``PROTOCOL.md``).

    python -m latent.runs.l02_backbone_replication.read

Writes ``raw/reading.json``. The gate is L01's, read at the original budget (x1) on seeds 3, 4
and 5 and the replication panel; the half and double budgets are read the same way and reported.
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from latent.stats import THRESHOLD, holm, horizon, mcnemar_items

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
L01_READING = HERE.parent / "l01_trm_backbone" / "raw" / "reading.json"
SEEDS = (3, 4, 5)
BUDGETS = ("x0.5", "x1", "x2")
PRIMARY_BUDGET = "x1"
DEEP = (7, 8, 9, 10, 11, 12)
PRIMARY = {"B": "32", "F": "1", "E": "32", "Zinit": "32"}
MATCHED = (8, 16, 24, 32)
CPU_BAND = 1.1


def load():
    labels = json.loads((RAW / "labels.json").read_text())
    arms = {}
    for arm in ("B", "F", "E", "Zinit"):
        for s in SEEDS:
            for b in BUDGETS + ("x0",):
                p = RAW / f"arm_{arm}_s{s}_{b}.json"
                if p.exists():
                    arms[(arm, s, b)] = json.loads(p.read_text())
    return labels, arms


def correct(arms, labels, key, setname, inf):
    pred = arms[key]["eval"][setname]["pred"][inf]
    return [int(p == x["label"]) for p, x in zip(pred, labels[setname])]


def by_depth(corr, items):
    acc = defaultdict(list)
    for c, x in zip(corr, items):
        acc[x["depth"]].append(c)
    return {d: sum(v) / len(v) for d, v in sorted(acc.items())}


def cpu_matched(s, b, b_cpu):
    """The CPU-matched control of F for seed ``s`` at budget ``b`` (``PROTOCOL.md``: F trained again
    with its budget raised in steps of 10% until its training CPU is within +-10% of B's; the first
    run inside the band is scored). Files ``arm_F_s{s}_{b}_cpu{k}.json``, k = 1, 2, ...; ``None`` if
    none was run or none landed in the band."""
    k = 1
    while (RAW / f"arm_F_s{s}_{b}_cpu{k}.json").exists():
        r = json.loads((RAW / f"arm_F_s{s}_{b}_cpu{k}.json").read_text())
        if abs(r["train"]["cpu_s"] / b_cpu - 1.0) <= 0.10:
            return r
        k += 1
    return None


def gate_at(arms, labels, out, b):
    """L01's gate at budget ``b``: per seed, B's horizon (32 applications) above F's, and B right on
    more of the depth 7 to 12 problems than F by exact McNemar, Holm across the three seeds. Where
    B's training CPU exceeds 1.1 times F's, the gate is read against F's CPU-matched control, and a
    seed without one in the band is void (does not pass)."""
    held = labels["heldout"]
    deep_idx = [i for i, x in enumerate(held) if x["depth"] in DEEP]
    tests, horizon_ok, cpu, void = {}, {}, {}, []
    for s in SEEDS:
        kb, kf = ("B", s, b), ("F", s, b)
        if kb not in arms or kf not in arms:
            continue
        bc, fc = arms[kb]["train"]["cpu_s"], arms[kf]["train"]["cpu_s"]
        cpu[s] = {"B_cpu_s": round(bc, 2), "F_cpu_s": round(fc, 2), "ratio_B_over_F": round(bc / fc, 3),
                  "holds": bc <= CPU_BAND * fc, "matched_control": None}
        f_pred = arms[kf]["eval"]["heldout"]["pred"][PRIMARY["F"]]
        if not cpu[s]["holds"]:
            m = cpu_matched(s, b, bc)
            if m is None:
                void.append(s)
                continue
            cpu[s]["matched_control"] = {"F_cpu_s": round(m["train"]["cpu_s"], 2),
                                         "budget": m["train"].get("budget")}
            f_pred = m["eval"]["heldout"]["pred"][PRIMARY["F"]]
        cb = correct(arms, labels, kb, "heldout", PRIMARY["B"])
        cf = [int(p == x["label"]) for p, x in zip(f_pred, held)]
        tests[f"B_vs_F_s{s}"] = mcnemar_items([cb[i] for i in deep_idx], [cf[i] for i in deep_idx])
        horizon_ok[s] = out["horizon"][f"B_s{s}_{b}@{PRIMARY['B']}"] > horizon(by_depth(cf, held))
    adj = holm({k: v["p"] for k, v in tests.items()})
    seeds_pass = {s: bool(horizon_ok[s] and adj[f"B_vs_F_s{s}"]["rejected"]
                          and tests[f"B_vs_F_s{s}"]["gained"] > tests[f"B_vs_F_s{s}"]["lost"])
                  for s in horizon_ok}
    for s in void:
        seeds_pass[s] = False
    return {"tests_depths_7_to_12": tests, "holm": adj, "horizon_B_exceeds_F": horizon_ok,
            "seed_passes": seeds_pass, "cpu_condition": cpu, "void_seeds": void,
            "passed": len(seeds_pass) == len(SEEDS) and all(seeds_pass.values())}


def main():
    labels, arms = load()
    held, pq = labels["heldout"], labels["prosqa_test"]
    out = {"threshold_raw_accuracy": THRESHOLD, "panel_sha256": labels["heldout_sha256"],
           "accuracy": {}, "horizon": {}, "prosqa": {}, "compute": {}, "gate": {},
           "by_budget": {}, "advantage": {}, "secondary": {}}
    for (arm, s, b), r in sorted(arms.items()):
        for inf in r["eval"]["heldout"]["pred"]:
            key = f"{arm}_s{s}_{b}@{inf}"
            acc = by_depth(correct(arms, labels, (arm, s, b), "heldout", inf), held)
            out["accuracy"][key] = {str(d): round(a, 4) for d, a in acc.items()}
            out["horizon"][key] = horizon(acc)
            pc = correct(arms, labels, (arm, s, b), "prosqa_test", inf)
            out["prosqa"][key] = {"accuracy": round(sum(pc) / len(pc), 4),
                                  "by_depth": {str(d): round(a, 4)
                                               for d, a in by_depth(pc, pq).items()}}
        tr, ev = r["train"], r["eval"]["heldout"]
        out["compute"][f"{arm}_s{s}_{b}"] = {
            "parameters": r["parameters"], "train_flops": tr["flops"], "budget": tr.get("budget"),
            "train_cpu_s": round(tr["cpu_s"], 2), "train_wall_s": round(tr["wall_s"], 2),
            "optimizer_steps": tr["optimizer_steps"], "train_problems": tr["problems"],
            "skipped_heldout_duplicates": tr.get("skipped_heldout_duplicates"),
            "cpu_s_per_tflop": round(tr["cpu_s"] / (tr["flops"] / 1e12), 3) if tr["flops"] else None,
            "eval_heldout_cpu_s": round(ev["cpu_s"], 2), "worker": r.get("worker"),
            "inference_flops_per_problem": {k: round(f / len(held)) for k, f in ev["flops"].items()},
            "explicit_mean_applications": ({k: round(sum(v) / len(v), 2) for k, v in ev["steps"].items()}
                                           if "steps" in ev else None)}
    # the gate (x1) and the same reading at the other budgets
    for b in BUDGETS:
        out["by_budget"][b] = gate_at(arms, labels, out, b)
    out["gate"] = dict(out["by_budget"][PRIMARY_BUDGET])
    out["gate"]["budget"] = PRIMARY_BUDGET
    # the advantage over F, budget by budget and seed by seed
    deep_idx = [i for i, x in enumerate(held) if x["depth"] in DEEP]
    for b in BUDGETS:
        rows = {}
        for s in SEEDS:
            kb, kf = ("B", s, b), ("F", s, b)
            if kb not in arms or kf not in arms:
                continue
            cb = correct(arms, labels, kb, "heldout", PRIMARY["B"])
            cf = correct(arms, labels, kf, "heldout", PRIMARY["F"])
            c8 = correct(arms, labels, kb, "heldout", "8")
            rows[str(s)] = {
                "horizon_B32": out["horizon"][f"B_s{s}_{b}@32"],
                "horizon_B8": out["horizon"][f"B_s{s}_{b}@8"],
                "horizon_F": out["horizon"][f"F_s{s}_{b}@1"],
                "deep_right_B32": sum(cb[i] for i in deep_idx),
                "deep_right_B8": sum(c8[i] for i in deep_idx),
                "deep_right_F": sum(cf[i] for i in deep_idx),
                "deep_advantage_B32_minus_F": sum(cb[i] - cf[i] for i in deep_idx),
                "prosqa_B32": out["prosqa"][f"B_s{s}_{b}@32"]["accuracy"],
                "prosqa_B8": out["prosqa"][f"B_s{s}_{b}@8"]["accuracy"],
                "prosqa_F": out["prosqa"][f"F_s{s}_{b}@1"]["accuracy"]}
        out["advantage"][b] = rows
    # B against E at matched inference applications, every budget (Holm across the 12 of a budget)
    sec = {}
    for b in BUDGETS:
        tests = {}
        for s in SEEDS:
            kb, ke = ("B", s, b), ("E", s, b)
            if kb not in arms or ke not in arms:
                continue
            for k in MATCHED:
                tests[f"B_vs_E_s{s}@{k}"] = mcnemar_items(
                    correct(arms, labels, kb, "heldout", str(k)),
                    correct(arms, labels, ke, "heldout", str(k)))
        sec[b] = {"tests": tests, "holm": holm({k: v["p"] for k, v in tests.items()})}
    out["secondary"]["B_vs_E_matched_applications"] = sec
    # ProsQA's published test split: B (32) against F and against E (32), every budget
    sec = {}
    for b in BUDGETS:
        tests = {}
        for s in SEEDS:
            kb = ("B", s, b)
            if kb not in arms:
                continue
            cb = correct(arms, labels, kb, "prosqa_test", "32")
            for other, inf in (("F", "1"), ("E", "32")):
                if (other, s, b) in arms:
                    tests[f"B_vs_{other}_s{s}"] = mcnemar_items(
                        cb, correct(arms, labels, (other, s, b), "prosqa_test", inf))
        sec[b] = {"tests": tests, "holm": holm({k: v["p"] for k, v in tests.items()})}
    out["secondary"]["prosqa_test"] = sec
    # the controls with nothing learned: the shallow cues
    cues = json.loads((RAW / "cues.json").read_text())
    out["cues"] = {}
    for setname, items in (("heldout", held), ("prosqa_test", pq)):
        res = {}
        for c in cues[setname][0].keys():
            credit = [x[c] for x in cues[setname]]
            res[c] = {"overall": round(sum(credit) / len(credit), 4),
                      "by_depth": {str(d): round(a, 4) for d, a in by_depth(credit, items).items()}}
        out["cues"][setname] = res
    rp = RAW / "replay.json"
    out["replay"] = json.loads(rp.read_text()) if rp.exists() else None
    # L01's committed reading (seeds 0 to 2, original budget, its own panel), for comparison
    if L01_READING.exists():
        l01 = json.loads(L01_READING.read_text())
        out["l01_reference"] = {"gate_passed": l01["gate"]["passed"],
                                "horizon": {k: v for k, v in l01["horizon"].items()
                                            if k.startswith(("B_", "F_"))}}
    (RAW / "reading.json").write_text(json.dumps(out, indent=1) + "\n")
    print("gate (x1) passed:", out["gate"]["passed"], "| seeds:", out["gate"]["seed_passes"],
          "| cpu:", out["gate"]["cpu_condition"])
    for b in BUDGETS:
        print(b, "passed:", out["by_budget"][b]["passed"], json.dumps(out["advantage"][b]))
    return out


if __name__ == "__main__":
    main()
