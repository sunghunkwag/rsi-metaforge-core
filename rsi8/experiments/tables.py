"""Markdown tables of the registered reading (the output of ``reading.py``), so that no number is typed by hand.

    python -m rsi8.experiments.tables reading.json
"""
from __future__ import annotations

import json
import sys

LABEL = {
    "A1": "**A1**: `rec` after generation 6 against the starting improver, the same level-1 jobs",
    "B1": "**B1**: the same two as searchers for the next improver, the same artifacts and budget",
    "A1b": "A1b: `rec` after generation 6 against separable CMA-ES, as improvers",
    "A3": "A3: `rec` against `fix_init` after generation 6",
    "A4": "A4: `rec` against `hand:sepcma` after generation 6",
    "A_late": "A_late: `rec` after generation 6 against `rec` after generation 2",
    "A_tern": "A_tern: `tern` after generation 6 against the starting improver",
    "A_tern_rec": "A_tern_rec: `tern` against `rec` after generation 6",
    "B1b": "B1b: `rec` after generation 6 against separable CMA-ES, as searchers for the next improver",
    "C1": "C1: `rec` after generation 6 against the starting improver, RSI-7's full-size improver test",
    "C1b": "C1b: `rec` after generation 6 against separable CMA-ES, the same test",
    "C_tern": "C_tern: `tern` after generation 6 against the starting improver, the same test",
    "D1": "D1: the solvers handed on at full size by `rec` against those by the starting improver, panel",
    "D1b": "D1b: the same against those handed on by separable CMA-ES, panel",
    "D_tern": "D_tern: the solvers handed on by `tern` against those by the starting improver, panel",
}
CLAIM = ["A1", "B1"]
OTHERS = ["A1b", "A3", "A4", "A_late", "A_tern", "A_tern_rec", "B1b", "C1", "C1b", "C_tern", "D1", "D1b", "D_tern"]
NOT_TESTS = {"A_early": "`rec` after generation 2 against the starting improver",
             "A_fix": "`fix_init` after generation 6 against the starting improver",
             "A_hnd": "`hand:sepcma` after generation 6 against the starting improver",
             "A_m0_sepcma": "the starting improver against separable CMA-ES, as improvers",
             "B_m0_sepcma": "the starting improver against separable CMA-ES, as searchers for the next improver"}

HEAD = ("| Reading | advantage | items: p (Holm in its family; n) | loops with the sign | loops: exact p | CPU, first / second | holds |\n"
        "| --- | --- | --- | --- | --- | --- | --- |")


def fmt_p(p: float) -> str:
    return f"{p:.4f}" if p >= 0.0001 else "< 0.0001"


def row(label: str, r: dict) -> str:
    lp = r["loops"]
    holm = f" ({fmt_p(r['p_items_holm'])}; n {r['n_items']})" if "p_items_holm" in r else f" (n {r['n_items']})"
    holds = ("**yes**" if r["holds"] else "no") if "holds" in r else "not a test of the plan"
    cpu = f"{r['cpu_ratio']:.2f}" if "cpu_ratio" in r else ""
    signed = f"{lp['positive']} positive, {lp['negative']} negative of {lp['n']}"
    return f"| {label} | {r['advantage']:+.4f} | {fmt_p(r['p_items'])}{holm} | {signed} | {lp['p']:.4f} | {cpu} | {holds} |"


def per_loop(r: dict) -> list:
    return r["loops"]["per_loop"] if "per_loop" in r["loops"] else r["per_loop"]


def main(argv=None) -> None:
    d = json.loads(open((argv or sys.argv[1:])[0]).read())
    R, S, G = d["readings"], d["seeds"], d["generations"]

    print("### The claim\n")
    print(HEAD)
    for k in CLAIM:
        print(row(LABEL[k], R[k]))
    print(f"\nThe claim (A1 and B1) holds: **{'yes' if d['hypothesis_holds'] else 'no'}**. Holm's correction for these two is made in "
          "the family of nine that counts the earlier protocols' comparisons; in a family of the two alone the corrected values are "
          + " and ".join(f"{fmt_p(R[k]['p_items_holm_of_the_two_alone'])} ({k})" for k in CLAIM) + ".\n")
    print("| Comparison in the family of nine | items: p as registered | Holm in the family |")
    print("| --- | --- | --- |")
    for k, v in d["earlier_comparisons"].items():
        print(f"| {k} | {fmt_p(v['p_items'])} | {fmt_p(v['holm_in_the_family_of_nine'])} |")
    for k in CLAIM:
        print(f"| RSI-8 {k} | {fmt_p(R[k]['p_items'])} | {fmt_p(R[k]['p_items_holm'])} |")

    print("\n### The other readings of the plan\n")
    print(HEAD)
    for k in OTHERS:
        print(row(LABEL[k], R[k]))
    print("\nNot tests of the plan (for orientation):\n")
    print(HEAD)
    for k, label in NOT_TESTS.items():
        print(row(label, R[k]))

    print("\n### Loop by loop\n")
    keys = ["A1", "B1", "A1b", "A3", "A4", "A_late", "A_tern", "A_fix", "A_hnd", "B1b", "C1", "D1"]
    print("| Loop seed | " + " | ".join(keys) + " |")
    print("| --- | " + " | ".join("---" for _ in keys) + " |")
    for i, s in enumerate(S):
        print(f"| {s} | " + " | ".join(f"{per_loop(R[k])[i]:+.4f}" for k in keys) + " |")

    c1 = d["course_level1"]
    gens = [str(g) for g in c1["generations"]]
    print("\n### The recursive arm's improver against the starting improver, by generation (level-1 swap)\n")
    print("| Loop seed | " + " | ".join(f"after generation {g}" for g in gens) + " |")
    print("| --- | " + " | ".join("---" for _ in gens) + " |")
    for i, s in enumerate(S):
        print(f"| {s} | " + " | ".join(f"{c1['per_loop'][g][i]:+.4f}" for g in gens) + " |")
    print("| mean | " + " | ".join(f"{c1['advantage_over_m0'][g]:+.4f}" for g in gens) + " |")

    print("\n### The loops\n")
    print("| Arm | candidates adopted, loop by loop (generations) | adopted in all | monitor at the start and after generation "
          f"{G}: train | development | CPU-seconds a loop |")
    print("| --- | --- | --- | --- | --- | --- |")
    for arm, c in d["course"].items():
        at = "; ".join(",".join(str(g) for g in gs) if gs else "none" for gs in c["adopted_at"])
        print(f"| `{arm.replace('hand-sepcma', 'hand:sepcma')}` | {at} | {sum(c['adopted'])} of {len(S) * G} | "
              f"{c['train'][0]:+.3f} to {c['train'][-1]:+.3f} | {c['dev'][0]:+.3f} to {c['dev'][-1]:+.3f} | "
              f"{sum(c['cpu']) / len(c['cpu']):.0f} |")
    late = {arm: sum(1 for at in c["adopted_at"] if any(g >= 4 for g in at)) for arm, c in d["course"].items()}
    print("\nLoops that adopted a candidate in generations 4 to 6: "
          + ", ".join(f"`{arm.replace('hand-sepcma', 'hand:sepcma')}` {n} of {len(S)}" for arm, n in late.items()) + ".")
    print("\nThe monitor is the improver's products against those of separable CMA-ES on 60 train-family and 40 "
          "development-family episodes (negative: a better improver than separable CMA-ES); no decision reads it. "
          "Mean over the six loops, generation by generation:\n")
    print("| Arm | tier | " + " | ".join(str(g) for g in range(G + 1)) + " |")
    print("| --- | --- | " + " | ".join("---" for _ in range(G + 1)) + " |")
    for arm, c in d["course"].items():
        for tier in ("train", "dev"):
            print(f"| `{arm.replace('hand-sepcma', 'hand:sepcma')}` | {tier} | " + " | ".join(f"{v:+.3f}" for v in c[tier]) + " |")
    print("\nThe candidate at the gate, generation by generation: the mean over the six loops of its difference from the "
          "incumbent on the gate's 250 fresh episodes (negative: better), and how many of the six loops adopted it:\n")
    print("| Arm | " + " | ".join(f"generation {g}" for g in range(1, G + 1)) + " |")
    print("| --- | " + " | ".join("---" for _ in range(G)) + " |")
    for arm, c in d["course"].items():
        cells = []
        for g in range(1, G + 1):
            mean = sum(loop[g - 1] for loop in c["gate_mean"]) / len(c["gate_mean"])
            cells.append(f"{mean:+.3f} ({sum(1 for at in c['adopted_at'] if g in at)})")
        print(f"| `{arm.replace('hand-sepcma', 'hand:sepcma')}` | " + " | ".join(cells) + " |")
    conn = d["course"]["tern"]["connections"]
    print(f"\nConnections switched on in the ternary arm's improver after generation {G}, loop by loop (of 152; the start has 2): "
          + ", ".join(str(x) for x in conn) + ".")

    b = R["B1"]
    print("\n### Level 2: what a search hands on, against the artifact it started from\n")
    print("| Searcher | mean advantage of its product over the artifact |")
    print("| --- | --- |")
    for k, name in (("m0", "the starting improver"), ("rec", "`rec` after generation 6 (mean of six)"), ("hand:sepcma", "separable CMA-ES")):
        print(f"| {name} | {b['gain_over_the_artifact'][k]:+.4f} |")
    print("\n| Artifact | `rec` against the starting improver | `rec` against separable CMA-ES |")
    print("| --- | --- | --- |")
    for art, v in b["by_artifact"].items():
        print(f"| {art} | {v['rec_vs_m0']:+.4f} | {v['rec_vs_sepcma']:+.4f} |")

    print("\n### Full size (RSI-7's improver test), by artifact\n")
    arts = list(R["C1"]["by_artifact"])
    print("| Reading | " + " | ".join(arts) + " | mean utility of the first | of the second |")
    print("| --- | " + " | ".join("---" for _ in arts) + " | --- | --- |")
    for k in ("C1", "C1b", "C_tern"):
        r = R[k]
        print(f"| {k} | " + " | ".join(f"{r['by_artifact'][a]:+.4f}" for a in arts)
              + f" | {r['mean_outcome']['a']:+.4f} | {r['mean_outcome']['b']:+.4f} |")
    print("\nA utility is the handed-on rule against the artifact on the test's 2,800 validation problems (negative: better than the artifact).")

    kinds = list(R["D1"]["by_kind"])
    print("\n### The panel of new instances, by kind\n")
    print("| Reading | " + " | ".join(kinds) + " |")
    print("| --- | " + " | ".join("---" for _ in kinds) + " |")
    for k in ("D1", "D1b", "D_tern"):
        print(f"| {k} | " + " | ".join(f"{R[k]['by_kind'][x]:+.4f}" for x in kinds) + " |")

    cpu = d["cpu"]
    print("\n### Compute\n")
    print("| Test | CPU-seconds, one improver | range over improvers |")
    print("| --- | --- | --- |")
    for name, label in (("swap_l1", "level-1 swap, 400 episodes"), ("swap_l2", "level-2 swap, one search"),
                        ("full", "full size, one meta-step"), ("panel", "panel, one rule")):
        v = list(cpu[name].values())
        print(f"| {label} | {sum(v) / len(v):.1f} | {min(v):.1f} to {max(v):.1f} |")
    print("\nLoop CPU of the recursive arm relative to each arm: "
          + ", ".join(f"`{k.replace('hand-sepcma', 'hand:sepcma')}` {v:.2f}" for k, v in d["loop_cpu_ratio"].items() if k != "rec") + ".")


if __name__ == "__main__":
    main()
