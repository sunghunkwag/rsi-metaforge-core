"""The reading of L01, from ``raw/`` only (the rules are fixed in ``PROTOCOL.md``).

    python -m latent.runs.l01_trm_backbone.read
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from latent.stats import THRESHOLD, holm, horizon, mcnemar_items

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
SEEDS = (0, 1, 2)
DEEP = (7, 8, 9, 10, 11, 12)
PRIMARY = {"B": "32", "F": "1", "E": "32", "Zinit": "32"}
MATCHED = (8, 16, 24, 32)


def load():
    labels = json.loads((RAW / "labels.json").read_text())
    arms = {}
    for arm in ("B", "F", "E", "Zinit"):
        for s in SEEDS:
            p = RAW / f"arm_{arm}_s{s}.json"
            if p.exists():
                arms[(arm, s)] = json.loads(p.read_text())
    return labels, arms


def correct(arms, labels, arm, s, setname, budget):
    pred = arms[(arm, s)]["eval"][setname]["pred"][budget]
    return [int(p == x["label"]) for p, x in zip(pred, labels[setname])]


def by_depth(corr, items):
    acc = defaultdict(list)
    for c, x in zip(corr, items):
        acc[x["depth"]].append(c)
    return {d: sum(v) / len(v) for d, v in sorted(acc.items())}


def main():
    labels, arms = load()
    held, pq = labels["heldout"], labels["prosqa_test"]
    out = {"threshold_raw_accuracy": THRESHOLD, "accuracy": {}, "horizon": {}, "prosqa": {},
           "compute": {}, "gate": {}, "secondary": {}}
    # accuracy by depth and horizon, every arm, seed and inference budget
    for (arm, s), r in sorted(arms.items()):
        for budget in r["eval"]["heldout"]["pred"]:
            key = f"{arm}_s{s}@{budget}"
            acc = by_depth(correct(arms, labels, arm, s, "heldout", budget), held)
            out["accuracy"][key] = {str(d): round(a, 4) for d, a in acc.items()}
            out["horizon"][key] = horizon(acc)
            pc = correct(arms, labels, arm, s, "prosqa_test", budget)
            out["prosqa"][key] = {"accuracy": round(sum(pc) / len(pc), 4),
                                  "by_depth": {str(d): round(a, 4)
                                               for d, a in by_depth(pc, pq).items()}}
        tr = r["train"]
        ev = r["eval"]["heldout"]
        out["compute"][f"{arm}_s{s}"] = {
            "parameters": r["parameters"], "train_flops": tr["flops"],
            "train_cpu_s": round(tr["cpu_s"], 2), "train_wall_s": round(tr["wall_s"], 2),
            "optimizer_steps": tr["optimizer_steps"], "train_problems": tr["problems"],
            "cpu_s_per_tflop": round(tr["cpu_s"] / (tr["flops"] / 1e12), 3) if tr["flops"] else None,
            "eval_heldout_cpu_s": round(ev["cpu_s"], 2),
            "inference_flops_per_problem": {b: round(f / len(held)) for b, f in ev["flops"].items()},
            "explicit_mean_applications": ({b: round(sum(v) / len(v), 2)
                                            for b, v in ev["steps"].items()}
                                           if "steps" in ev else None)}
    # the gate: B against F, every seed
    deep_idx = [i for i, x in enumerate(held) if x["depth"] in DEEP]
    tests, horizon_ok = {}, {}
    for s in SEEDS:
        if ("B", s) not in arms or ("F", s) not in arms:
            continue
        cb = correct(arms, labels, "B", s, "heldout", PRIMARY["B"])
        cf = correct(arms, labels, "F", s, "heldout", PRIMARY["F"])
        t = mcnemar_items([cb[i] for i in deep_idx], [cf[i] for i in deep_idx])
        tests[f"B_vs_F_s{s}"] = t
        horizon_ok[s] = out["horizon"][f"B_s{s}@{PRIMARY['B']}"] > out["horizon"][f"F_s{s}@{PRIMARY['F']}"]
    adj = holm({k: v["p"] for k, v in tests.items()})
    seeds_pass = {s: bool(horizon_ok[s] and adj[f"B_vs_F_s{s}"]["rejected"]
                          and tests[f"B_vs_F_s{s}"]["gained"] > tests[f"B_vs_F_s{s}"]["lost"])
                  for s in horizon_ok}
    out["gate"] = {"tests_depths_7_to_12": tests, "holm": adj, "horizon_B_exceeds_F": horizon_ok,
                   "seed_passes": seeds_pass,
                   "passed": bool(seeds_pass) and len(seeds_pass) == len(SEEDS)
                   and all(seeds_pass.values())}
    # CPU condition of the plan: B's training CPU at most 1.1 times F's
    out["gate"]["cpu_condition"] = {
        s: {"B_cpu_s": out["compute"][f"B_s{s}"]["train_cpu_s"],
            "F_cpu_s": out["compute"][f"F_s{s}"]["train_cpu_s"],
            "holds": out["compute"][f"B_s{s}"]["train_cpu_s"]
            <= 1.1 * out["compute"][f"F_s{s}"]["train_cpu_s"]}
        for s in SEEDS if f"B_s{s}" in out["compute"] and f"F_s{s}" in out["compute"]}
    # secondary 1: B against E at matched inference applications, all held-out items
    sec = {}
    for s in SEEDS:
        if ("B", s) not in arms or ("E", s) not in arms:
            continue
        for k in MATCHED:
            cb = correct(arms, labels, "B", s, "heldout", str(k))
            ce = correct(arms, labels, "E", s, "heldout", str(k))
            sec[f"B_vs_E_s{s}@{k}"] = mcnemar_items(cb, ce)
    out["secondary"]["B_vs_E_matched_applications"] = {"tests": sec,
                                                      "holm": holm({k: v["p"] for k, v in sec.items()})}
    # secondary 2: ProsQA's published test split, B against F and against E (32 applications)
    sec = {}
    for s in SEEDS:
        if ("B", s) not in arms:
            continue
        cb = correct(arms, labels, "B", s, "prosqa_test", "32")
        for other, budget in (("F", "1"), ("E", "32")):
            if (other, s) in arms:
                sec[f"B_vs_{other}_s{s}"] = mcnemar_items(
                    cb, correct(arms, labels, other, s, "prosqa_test", budget))
    out["secondary"]["prosqa_test"] = {"tests": sec, "holm": holm({k: v["p"] for k, v in sec.items()})}
    # the controls with nothing learned: the shallow cues
    cues = json.loads((RAW / "cues.json").read_text())
    out["cues"] = {}
    for setname, items in (("heldout", held), ("prosqa_test", pq)):
        names = cues[setname][0].keys()
        res = {}
        for c in names:
            credit = [x[c] for x in cues[setname]]
            res[c] = {"overall": round(sum(credit) / len(credit), 4),
                      "by_depth": {str(d): round(a, 4) for d, a in by_depth(credit, items).items()}}
        out["cues"][setname] = res
    rp = RAW / "replay.json"
    out["replay"] = json.loads(rp.read_text()) if rp.exists() else None
    (RAW / "reading.json").write_text(json.dumps(out, indent=1) + "\n")
    # summary
    print("gate passed:", out["gate"]["passed"], "| seeds:", seeds_pass)
    for key in sorted(out["horizon"]):
        if key.split("@")[1] == PRIMARY[key.split("_")[0]]:
            print(f"{key:12s} horizon {out['horizon'][key]:3d}  acc {out['accuracy'][key]}  "
                  f"prosqa {out['prosqa'][key]['accuracy']}")
    for k, v in tests.items():
        print(k, v, "holm", adj[k])
    return out


if __name__ == "__main__":
    main()
