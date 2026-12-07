"""A post-hoc paired reading of the registered proof tests (amendments 7 and 8).

    python -m rsi6.experiments.reread_proof_paired [--out FILE]

The registered readings decide by thresholds: a difference of at least 1% of the theorems and
more gained than lost. This module reads the same outputs, theorem by theorem, with the exact
McNemar test (``rsi6/experiments/paired.py``) and corrects each amendment's family of superiority
comparisons with Holm's procedure at a family-wise level of 0.05. It does not change the
registered readings, which stand as registered; it is written after those readings were known, so
it is a second reading and not a registered one (``RESEARCH_PLAN.md``, section 14).

It first checks that the counts it recovers from the outputs equal the counts of the registered
readings (``reading.json`` of each amendment), and stops if they do not.

Families (each comparison at 20,000 and at 100,000 units):

* amendment 7: T1 against T0 (first half), T2 against T1 and T3 against TQ (second half);
* amendment 8: T6 against T3 (rule b), T6 against TQ6 (rule c; TQ6 is T1's model, so its test is
  T1's), T6 against TR (rule d).

The steps T3 to T4, T4 to T5 and T5 to T6 (rule a, "not below") are reported with their exact
p-values beside the families; rule a is not a claim of superiority and is not in a family.
"""
from __future__ import annotations

import argparse
import glob
import json
import os

from rsi6.experiments import paired

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(os.path.dirname(HERE), "results")
SEVEN = os.path.join(RESULTS, "registered_proof_7_20261130")
EIGHT = os.path.join(RESULTS, "registered_proof_8_20261201")
BUDGETS = (20000, 100000)
ALPHA = 0.05
FAMILIES = {
    "amendment_7": [("T1", "T0"), ("T2", "T1"), ("T3", "TQ")],
    "amendment_8": [("T6", "T3"), ("T6", "TQ6"), ("T6", "TR")],
}
STEPS = [("T4", "T3"), ("T5", "T4"), ("T6", "T5")]


def proved_sets(folders) -> tuple[dict, dict]:
    """(test, budget) -> the labels proved, and (test, budget) -> the labels measured."""
    proved, measured = {}, {}
    for folder in folders:
        for path in sorted(glob.glob(os.path.join(folder, "outputs", "*.json"))):
            with open(path) as handle:
                out = json.load(handle)
            key = (out["test"], int(out["budget"]))
            rows = out["rows"]
            proved.setdefault(key, set()).update(r["label"] for r in rows if r["proved"])
            measured.setdefault(key, set()).update(r["label"] for r in rows)
    for budget in BUDGETS:                              # rule "same_model": TQ6's test is T1's
        proved[("TQ6", budget)] = proved[("T1", budget)]
        measured[("TQ6", budget)] = measured[("T1", budget)]
    return proved, measured


def check_against_registered(proved: dict) -> None:
    for folder in (SEVEN, EIGHT):
        with open(os.path.join(folder, "reading.json")) as handle:
            reading = json.load(handle)
        for budget, part in reading["budgets"].items():
            for test, count in part["proved"].items():
                got = len(proved[(test, int(budget))])
                if got != count:
                    raise SystemExit(f"{os.path.basename(folder)}: {test} at {budget} has {got} "
                                     f"proved in its outputs and {count} in its registered reading")


def reread() -> dict:
    proved, measured = proved_sets((SEVEN, EIGHT))
    check_against_registered(proved)
    n = {len(v) for v in measured.values()}
    if n != {1178}:
        raise SystemExit(f"every test has the 1178 theorems of amendment 7; found sizes {sorted(n)}")
    items = next(iter(measured.values()))
    out = {"what": "post-hoc paired reading of amendments 7 and 8 (exact McNemar, Holm per family)",
           "alpha": ALPHA, "n": 1178, "families": {}, "steps": {}}
    for family, pairs in FAMILIES.items():
        comparisons, pvalues = {}, {}
        for a, b in pairs:
            for budget in BUDGETS:
                name = f"{a}_vs_{b}@{budget}"
                comparisons[name] = paired.mcnemar(proved[(a, budget)], proved[(b, budget)], items)
                pvalues[name] = comparisons[name]["p"]
        corrected = paired.holm(pvalues, ALPHA)
        for name in comparisons:
            comparisons[name].update({"holm_adjusted_p": corrected[name]["adjusted"],
                                      "holds": corrected[name]["rejected"] and comparisons[name]["difference"] > 0})
        out["families"][family] = comparisons
    for a, b in STEPS:
        for budget in BUDGETS:
            out["steps"][f"{a}_vs_{b}@{budget}"] = paired.mcnemar(proved[(a, budget)], proved[(b, budget)], items)
    fam7, fam8 = out["families"]["amendment_7"], out["families"]["amendment_8"]
    out["summary"] = {
        "amendment_7_first_half": {str(b): fam7[f"T1_vs_T0@{b}"]["holds"] for b in BUDGETS},
        "amendment_7_second_half": {str(b): fam7[f"T2_vs_T1@{b}"]["holds"] and fam7[f"T3_vs_TQ@{b}"]["holds"]
                                    for b in BUDGETS},
        "amendment_8_extension": {str(b): all(fam8[f"T6_vs_{c}@{b}"]["holds"] for c in ("T3", "TQ6", "TR"))
                                  for b in BUDGETS},
        "steps_after_the_third_generation_significant_alone": {
            k: v["p"] < ALPHA for k, v in out["steps"].items()},
    }
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default=None)
    args = parser.parse_args()
    out = reread()
    text = json.dumps(out, indent=1, sort_keys=True)
    if args.out:
        with open(args.out, "w") as handle:
            handle.write(text + "\n")
    print(json.dumps(out["summary"], indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
