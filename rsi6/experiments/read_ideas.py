"""Readings of the study of 2026-12-07 (``rsi6/results/ideas_20261207/PLAN.md``), as the plan fixes them.

    python -m rsi6.experiments.read_ideas pair --decide D.json --confirm C.json --a d1 --b ss0 \
        --categories quadratic,projects,clique --out reading.json
    python -m rsi6.experiments.read_ideas loop --loop loop.json --out reading.json
    python -m rsi6.experiments.read_ideas chains --chains chains.json --out reading.json
    python -m rsi6.experiments.read_ideas libraries --libraries libraries.json --out reading.json

``pair``: one learner (``b``) against another (``a``) on two panels of seeds measured by
``dev_llm_eval`` (a panel measured in several jobs is given as its files separated by commas): the gate's reading of the means and of the 10 % point
(``read_llm_gate.gate``), a two-sided sign-flip test of the acquired change with the kinds as groups
(``paired.sign_flip``), the CPU ratio, and the plan's verdict (at least +0.005 on both panels, p
below 0.05 on the deciding one, CPU at most 1.15 on both).
"""
from __future__ import annotations

import argparse
import json
import os

import numpy as np

from rsi6.experiments import paired, read_llm_gate

MARGIN = 0.005
ALPHA = 0.05
CPU_RATIO = 1.15


def _load(path: str) -> dict:
    return json.load(open(path))


def panel(path, a: str, b: str, categories) -> dict:
    """One panel of seeds. ``path`` is one file of ``dev_llm_eval``, or several (a list, or names separated by
    commas) when the panel was measured in several jobs: the runs are pooled, and the CPU ratio is of the sums over
    all files (in every file both learners were measured on one machine)."""
    paths = list(path) if isinstance(path, (list, tuple)) else str(path).split(",")
    evals = [_load(p) for p in paths]
    reading = read_llm_gate.gate(evals, b, a, categories)
    base, other, unpaired = read_llm_gate.pairs(evals, b, a, sorted(set(categories)))
    diffs = {}
    for x, o in zip(base, other):
        diffs.setdefault(x["category"], []).append(o["acquired"] - x["acquired"])
    test = paired.sign_flip(diffs)
    return {"runs": reading["runs"], "unpaired": unpaired, "mean_change": reading["mean_change"],
            "lower_bound_10": reading["gain_lower_bound"], "cpu": reading["cpu"], "errors": reading["errors"],
            "per_category": {c: {"change": row["change"], "cpu_ratio": row["cpu"]["ratio"], "errors": row["errors"],
                                 a: row["incumbent"], b: row["nominee"]} for c, row in reading["per_category"].items()},
            "sign_flip": test}


def pair(decide: str, confirm: str, a: str, b: str, categories) -> dict:
    d, c = panel(decide, a, b, categories), panel(confirm, a, b, categories)
    met = {"deciding_mean": d["mean_change"]["acquired"] >= MARGIN, "confirmation_mean": c["mean_change"]["acquired"] >= MARGIN,
           "deciding_p": d["sign_flip"]["p"] < ALPHA, "cpu": d["cpu"]["ratio"] <= CPU_RATIO and c["cpu"]["ratio"] <= CPU_RATIO}
    return {"a": a, "b": b, "categories": sorted(set(categories)), "deciding": d, "confirmation": c, "met": met,
            "supported": bool(all(met.values())),
            "rules": {"margin": MARGIN, "alpha": ALPHA, "cpu_ratio": CPU_RATIO}}


# ---- the loop (idea 3, P3.2) ----------------------------------------------------------------------
def loop(path: str) -> dict:
    data = _load(path)
    stages = data["stages"]
    final = next(s for s in stages if s["stage"] == "final")
    cats = data["categories"]

    def picks(stage, arm):
        return {c: stage["arms"][arm][c]["pick"] for c in cats}

    out = {"categories": cats, "generations": [], "final": {}}
    for s in stages:
        row = {"stage": s["stage"]}
        for arm in ("A", "B", "C"):
            p = picks(s, arm)
            row[arm] = {"realized": float(np.mean([p[c]["realized"] for c in cats])),
                        "expected": float(np.mean([p[c]["score"] for c in cats])),
                        "abs_error": float(np.mean([abs(p[c]["score"] - p[c]["realized"]) for c in cats])),
                        "cpu_ratio": {c: p[c]["cpu_ratio"] for c in cats},
                        "picks": {c: p[c]["change"] for c in cats},
                        "per_category": {c: p[c]["realized"] for c in cats}}
        out["generations"].append(row)
    tests = {}
    for other in ("B", "C"):
        diffs = {c: [x - y for x, y in zip(final["arms"]["A"][c]["pick"]["diffs"], final["arms"][other][c]["pick"]["diffs"])]
                 for c in cats}
        tests[f"A-{other}"] = paired.sign_flip(diffs)
        out["final"][f"A-{other}"] = {"mean": tests[f"A-{other}"]["mean"], "per_category": {c: float(np.mean(v)) for c, v in diffs.items()},
                                      "sign_flip": tests[f"A-{other}"]}
    out["holm"] = paired.holm({k: v["p"] for k, v in tests.items()}, ALPHA)
    gens = [r for r in out["generations"] if r["stage"].startswith("generation")]
    out["error_trend"] = {arm: [r[arm]["abs_error"] for r in gens] for arm in ("A", "B")}
    a_falls = gens[-1]["A"]["abs_error"] < gens[0]["A"]["abs_error"]
    b_falls = gens[-1]["B"]["abs_error"] < gens[0]["B"]["abs_error"]
    out["verdict"] = {"A_above_B_by_holm": bool(out["holm"]["A-B"]["rejected"] and out["final"]["A-B"]["mean"] > 0),
                      "A_error_falls": bool(a_falls), "B_error_falls": bool(b_falls)}
    out["verdict"]["self_correction_helps"] = bool(out["verdict"]["A_above_B_by_holm"] and a_falls and not b_falls)
    return out


# ---- the chains and their libraries (ideas 1 and 4, P4.1 and P4.2) ---------------------------------------
def chains(path: str, second_pass_from: int = 4) -> dict:
    data = _load(path)
    by = {(c["channel"], c["replicate"]): c["runs"] for c in data["chains"]}
    reps = sorted({r for _, r in by})
    out = {"channels": {}, "tests": {}}
    for channel in ("none", "narrow", "wide"):
        rows = [run for r in reps for run in by[(channel, r)]]
        out["channels"][channel] = {
            "mean_acquired_by_generation": [float(np.mean([by[(channel, r)][g]["acquired"] for r in reps]))
                                            for g in range(len(by[(channel, reps[0])]))],
            "learned_share": float(np.mean([bool(run.get("learned")) for run in rows])),
            "library_in_mean": float(np.mean([run["library_in"] for run in rows])),
            "errors": sum(run.get("error") is not None for run in rows)}
    tests = {}
    for channel in ("narrow", "wide"):
        diffs = {r: [by[(channel, r)][g]["acquired"] - by[("none", r)][g]["acquired"]
                     for g in range(second_pass_from, len(by[("none", r)]))] for r in reps}
        tests[f"{channel}-none"] = paired.sign_flip(diffs)
    out["tests"] = tests
    out["holm"] = paired.holm({k: v["p"] for k, v in tests.items()}, ALPHA)
    d1 = {(r["category"], r["seed"]): r for r in data.get("d1", [])}
    none_runs = [run for r in reps for run in by[("none", r)]]
    out["none_minus_d1"] = float(np.mean([run["acquired"] - d1[(run["category"], run["seed"])]["acquired"]
                                          for run in none_runs if (run["category"], run["seed"]) in d1]))
    return out


def libraries(path: str) -> dict:
    data = _load(path)
    runs = data["runs"]
    cats = data["categories"]
    seeds = data["seeds"]
    acq = {(r["label"], r["category"], r["seed"]): r["acquired"] for r in runs}
    channel_mean = {}
    for channel in ("none", "narrow", "wide"):
        labels = [label for label in data["labels"] if label.startswith(channel + "-")]
        channel_mean[channel] = {(c, s): float(np.mean([acq[(label, c, s)] for label in labels])) for c in cats for s in seeds}
    empty = {(c, s): acq[("empty", c, s)] for c in cats for s in seeds}
    d1 = {(c, s): acq[("d1", c, s)] for c in cats for s in seeds}
    tests = {}
    for name, x, y in (("narrow-empty", channel_mean["narrow"], empty), ("wide-empty", channel_mean["wide"], empty),
                       ("narrow-wide", channel_mean["narrow"], channel_mean["wide"])):
        tests[name] = paired.sign_flip({c: [x[(c, s)] - y[(c, s)] for s in seeds] for c in cats})
    out = {"tests": tests, "holm": paired.holm({k: v["p"] for k, v in tests.items()}, ALPHA),
           "means": {"d1": float(np.mean(list(d1.values()))), "empty": float(np.mean(list(empty.values()))),
                     **{ch: float(np.mean(list(v.values()))) for ch, v in channel_mean.items()}},
           "errors": sum(r.get("error") is not None for r in runs)}
    h = out["holm"]
    out["verdict"] = {"narrow_carries": bool(h["narrow-empty"]["rejected"] and tests["narrow-empty"]["mean"] > 0
                                             and h["narrow-wide"]["rejected"] and tests["narrow-wide"]["mean"] > 0),
                      "inheritance_helps": bool(any(h[k]["rejected"] and tests[k]["mean"] > 0 for k in ("narrow-empty", "wide-empty")))}
    return out


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("mode", choices=("pair", "loop", "chains", "libraries"))
    parser.add_argument("--decide")
    parser.add_argument("--confirm")
    parser.add_argument("--a")
    parser.add_argument("--b")
    parser.add_argument("--categories")
    parser.add_argument("--loop")
    parser.add_argument("--chains")
    parser.add_argument("--libraries")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    if args.mode == "pair":
        result = pair(args.decide, args.confirm, args.a, args.b, args.categories.split(","))
    elif args.mode == "loop":
        result = loop(args.loop)
    elif args.mode == "chains":
        result = chains(args.chains)
    else:
        result = libraries(args.libraries)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w") as handle:
        json.dump(result, handle, indent=1, default=float)
    print(json.dumps({k: result[k] for k in result if k in ("supported", "met", "verdict", "holm")}, indent=1, default=float))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
