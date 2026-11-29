"""Read the runs of design w by the rules of ``rsi6/results/design_w_20261129/PLAN.md``.

    python -m rsi6.experiments.read_proof_w part1 --wd WD.json --w0d W0D.json --d2 D2.json > reading_part1.json
    python -m rsi6.experiments.read_proof_w part2 --chain chain.json --control q.json \\
        --t0 t0.json --t1 t1.json --t2 t2.json --t3 t3.json --tq tq.json --tdepth td.json > reading_part2.json

Part 1 also reads the records of arms B, C and D (``rsi6/runs/dev-proof-depth-{B,C}.json``,
``rsi6/runs/dev-proof-gate-D.json``).
"""
from __future__ import annotations

import argparse
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(os.path.dirname(HERE), "runs")
# theorems of the pool before each section, readable or not (the sections of the depth measurement's account)
SECTIONS = (("implication and negation", 0, 202), ("logical equivalence", 202, 392),
            ("conjunction", 392, 850), ("disjunction", 850, 956), ("mixed connectives", 956, 1066),
            ("every later section", 1066, 1620))
GATE = ("impbi", "biimp")


def proved(rows) -> set:
    return {r["label"] for r in rows if r.get("proved")}


def per_section(order, got: set) -> dict:
    return {name: sum(1 for lab in order[a:b] if lab in got) for name, a, b in SECTIONS}


def part1(wd: dict, w0d: dict, d2: dict | None) -> dict:
    ref = {k: json.load(open(os.path.join(RUNS, f)))
           for k, f in (("B", "dev-proof-depth-B.json"), ("C", "dev-proof-depth-C.json"), ("D", "dev-proof-gate-D.json"))}
    order = [r["label"] for r in ref["B"]["rows"]]                     # every theorem of the pool, in order
    readable = [r["label"] for r in ref["B"]["rows"] if r["readable"]]
    got = {k: proved(v["rows"]) for k, v in ref.items()}
    got["WD"], got["W0D"] = proved(wd["rows"]), proved(w0d["rows"])
    first = set(order[:202])
    out = {"readable": len(readable), "sections": {name: sum(1 for lab in order[a:b] if lab in set(readable))
                                                   for name, a, b in SECTIONS},
           "proved": {k: len(v) for k, v in got.items()},
           "per_section": {k: per_section(order, v) for k, v in got.items()}}
    for k, run in (("WD", wd), ("W0D", w0d)):
        g = got[k]
        after_not_b = len((g - first) - got["B"])
        big = [r for r in run["retries"] if r["units"] > 400000]
        out[k] = {"valid": not run["rejected"] and run["spent_total"] <= run["allowance_total"] + 1e-6,
                  "rejected": run["rejected"], "gate": {t: t in g for t in GATE},
                  "gate_holds": all(t in g for t in GATE),
                  "after_first_section_not_B": after_not_b, "opens_holds": after_not_b >= 100,
                  "allowance_total": run["allowance_total"], "spent_total": run["spent_total"],
                  "seconds": run["seconds"], "cpu_seconds": run["cpu_seconds"], "events": run["events"],
                  "retries": len(run["retries"]), "retries_proved": sum(1 for r in run["retries"] if r["proved"]),
                  "units_on_retries": sum(r["used"] for r in run["retries"]),
                  "retries_above_400000": [{"label": r["label"], "units": r["units"], "used": r["used"],
                                            "proved": r["proved"], "at": r["at"]} for r in big],
                  "how": {h: sum(1 for r in run["rows"] if r.get("how") == h) for h in ("first", "retry", "catch-up")},
                  "last_proved": max((order.index(lab) for lab in g), default=None),
                  "not_reached_that_C_reaches": len(got["C"] - g)}
    gained, lost = len(got["WD"] - got["W0D"]), len(got["W0D"] - got["WD"])
    out["learned"] = {"WD_minus_W0D": len(got["WD"]) - len(got["W0D"]), "gained": gained, "lost": lost,
                      "holds": len(got["WD"]) - len(got["W0D"]) >= 81 and gained > lost}
    out["WD_not_D"] = len(got["WD"] - got["D"])
    out["D_not_WD"] = sorted(got["D"] - got["WD"])
    out["B_not_WD"] = sorted(got["B"] - got["WD"])
    if d2 is not None:
        g = proved(d2["rows"])
        out["D2_first_two_sections"] = {
            "valid": not d2["rejected"] and d2["spent_total"] <= d2["allowance_total"] + 1e-6,
            "proved": len(g), "per_section": {name: sum(1 for lab in order[a:b] if lab in g) for name, a, b in SECTIONS[:2]},
            "gate": {t: t in g for t in GATE}, "spent_total": d2["spent_total"], "allowance_total": d2["allowance_total"],
            "seconds": d2["seconds"],
            "retries_above_400000": [{"label": r["label"], "units": r["units"], "used": r["used"], "proved": r["proved"]}
                                     for r in d2["retries"] if r["units"] > 400000]}
    return out


def ratios(state: dict) -> dict:
    """The observers' ratios of a model, as ``Model.ratio`` computes them."""
    out = {}
    tables = [(o, state["used"][o], state["offered"][o]) for o in state["used"]]
    tables += [(f"slot {k}", state["slot_used"][k], state["slot_offered"][k]) for k in state["slot_used"]]
    for name, use, off in tables:
        use, off = np.array(use, dtype=float), np.array(off, dtype=float)
        q = (off + 1.0) / (off.sum() + len(off))
        p = (use + state["prior"] * q) / (use.sum() + state["prior"])
        out[name] = np.log(p / q)
    return out


def apart(a: dict, b: dict) -> float:
    """The largest difference between two models' ratios, over the values both have been offered."""
    ra, rb = ratios(a), ratios(b)
    worst = 0.0
    for k in ra:
        if k in rb:
            worst = max(worst, float(np.max(np.abs(ra[k] - rb[k]))))
    return round(worst, 4)


def part2(chain: dict, control: dict, tests: dict) -> dict:
    gens = dict(chain["generations"])
    gens.update(control["generations"])
    got = {k: proved(t["rows"]) for k, t in tests.items()}
    of = tests["T0"]["of"]
    out = {"train": {k: {"proved": g["proved"], "of": g["theorems"], "units": g["units"], "events": g["events"],
                         "cpu_seconds": g["cpu_seconds"], "rejected": g["rejected"]} for k, g in gens.items()},
           "test_theorems": of,
           "tests": {k: {"proved": t["proved"], "units": t["units"], "cpu_seconds": t["cpu_seconds"],
                         "rejected": t["rejected"]} for k, t in tests.items()},
           "models_apart": {f"{a}-{b}": apart(gens[a]["model_state"], gens[b]["model_state"])
                            for a, b in (("M1", "M2"), ("M2", "M3"), ("M1", "M3"), ("M1", "Q"), ("M3", "Q"))}}

    def versus(a, b):
        return {"difference": len(got[a]) - len(got[b]), "gained": len(got[a] - got[b]), "lost": len(got[b] - got[a])}

    out["valid"] = not any(t["rejected"] for t in tests.values()) and not any(g["rejected"] for g in gens.values())
    v10, v21, v32, v3q = versus("T1", "T0"), versus("T2", "T1"), versus("T3", "T2"), versus("T3", "TQ")
    out["T1_vs_T0"], out["T2_vs_T1"], out["T3_vs_T2"], out["T3_vs_TQ"] = v10, v21, v32, v3q
    if "Tdepth" in got:
        out["T1_vs_Tdepth"] = versus("T1", "Tdepth")
    need2, need1 = -(-2 * of // 100), -(-of // 100)                    # 2% and 1% of the test theorems, rounded up
    out["needed"] = {"first_half": need2, "second_half": need1}
    out["first_half_holds"] = v10["difference"] >= need2 and v10["gained"] > v10["lost"]
    out["second_half_holds"] = (v21["difference"] >= need1 and v21["gained"] > v21["lost"] and v32["difference"] >= 0
                                and v3q["difference"] >= need1 and v3q["gained"] > v3q["lost"])
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("part", choices=("part1", "part2"))
    for name in ("wd", "w0d", "d2", "chain", "control", "t0", "t1", "t2", "t3", "tq", "tdepth"):
        ap.add_argument(f"--{name}", default=None)
    args = ap.parse_args()

    def load(p):
        return json.load(open(p)) if p else None

    if args.part == "part1":
        out = part1(load(args.wd), load(args.w0d), load(args.d2))
    else:
        tests = {k: load(p) for k, p in (("T0", args.t0), ("T1", args.t1), ("T2", args.t2), ("T3", args.t3),
                                         ("TQ", args.tq), ("Tdepth", args.tdepth)) if p}
        out = part2(load(args.chain), load(args.control), tests)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
