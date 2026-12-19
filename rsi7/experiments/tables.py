"""Markdown tables of a reading (the output of ``reading.py``), so that no number is typed by hand.

    python -m rsi7.experiments.tables reading.json
"""
from __future__ import annotations

import json
import sys

LABEL = {
    "R1": "R1, first half: the rule after generation 8 against its starting rule, on the panel",
    "R2": "R2, second half: the same two rules as improvers (identical artifacts, matched budget)",
    "R1b": "R1b: the rule after generation 8 against separable CMA-ES itself, on the panel",
    "R2b": "R2b: the rule after generation 8 against separable CMA-ES, as improvers",
    "R3_panel": "R3: `rec` against `fix_init` after generation 8, on the panel",
    "R3_early": "R3: `rec` against `fix_init` after generation 3, on the monitor",
    "R4_panel": "R4: `rec` against the hand-written improver after generation 8, on the panel",
    "R4_early": "R4: `rec` against the hand-written improver after generation 3, on the monitor",
}
ORDER = ["R1", "R2", "R3_early", "R3_panel", "R4_early", "R4_panel", "R1b", "R2b"]


def fmt_p(p: float) -> str:
    return f"{p:.4f}" if p >= 0.0001 else "< 0.0001"


def main(path: str) -> None:
    d = json.load(open(path))
    for start, rec in d["starts"].items():
        print(f"\n### Start: {start}\n")
        print("| Reading | advantage | items: p (Holm) | loops with the sign | loops: exact p | holds |")
        print("| --- | --- | --- | --- | --- | --- |")
        for k in ORDER:
            r = rec["readings"][k]
            lp = r["loops"]
            print(f"| {LABEL[k]} | {r['advantage']:+.4f} | {fmt_p(r['p_items'])} ({fmt_p(r['p_items_holm'])}; n {r['n_items']}) | "
                  f"{lp['positive']} of {lp['n']} positive | {lp['p']:.4f} | {'**yes**' if r['holds'] else 'no'} |")
        print(f"\nThe hypothesis (R1 and R2) for this start: **{'holds' if rec['hypothesis_holds'] else 'does not hold'}**.\n")
        print("By kind (advantage; positive favours the first rule named):\n")
        kinds = list(rec["readings"]["R1"]["by_kind"])
        print("| Reading | " + " | ".join(kinds) + " |")
        print("| --- | " + " | ".join("---" for _ in kinds) + " |")
        for k in ("R1", "R1b", "R3_panel", "R4_panel"):
            print(f"| {k} | " + " | ".join(f"{rec['readings'][k]['by_kind'][x]:+.3f}" for x in kinds) + " |")
        print("\nImprover test, mean outcome (the successor against the artifact; lower is better):\n")
        for k in ("R2", "R2b"):
            r = rec["readings"][k]
            print(f"* {k}: {r['mean_outcome']['a']:+.4f} for the rule after generation 8, {r['mean_outcome']['b']:+.4f} for the other improver; "
                  + ", ".join(f"advantage from the {a} artifact {v:+.4f}" for a, v in r["by_artifact"].items()))
        print("\nCourse (mean over the six loops of the monitor's train-family score; lower is better):\n")
        g = len(rec["course"]["rec"]["train"])
        print("| Arm | " + " | ".join(str(i + 1) for i in range(g)) + " | adopted (per loop) | CPU-seconds (mean) |")
        print("| --- | " + " | ".join("---" for _ in range(g)) + " | --- | --- |")
        for arm, name in (("rec", "`rec`"), ("fix", "`fix_init`"), ("hand", "`hand:sepcma`")):
            c = rec["course"][arm]
            print(f"| {name} | " + " | ".join(f"{v:.3f}" for v in c["train"]) + f" | {c['adopted']} | {sum(c['cpu']) / len(c['cpu']):.0f} |")
        mh = rec["monitor_hand"]
        print(f"\nOn the same monitor separable CMA-ES itself scores {mh['sepcma']['train']:.3f}, SNES {mh['snes']['train']:.3f}, "
              f"OpenAI-ES {mh['openai']['train']:.3f}, the hill climber {mh['hill']['train']:.3f}.")
        print("\nScore gained by the adopted step of each generation (mean over loops; 0 where nothing was adopted):\n")
        print("| Arm | " + " | ".join(str(i + 1) for i in range(g)) + " |")
        print("| --- | " + " | ".join("---" for _ in range(g)) + " |")
        for arm, name in (("rec", "`rec`"), ("fix", "`fix_init`"), ("hand", "`hand:sepcma`")):
            print(f"| {name} | " + " | ".join(f"{v:+.3f}" for v in rec["course"][arm]["gate_score"]) + " |")
    print("\n### The panel, rule by rule\n")
    rows = d["panel_table"]
    cols = list(next(iter(rows.values())))
    print("| Rule | " + " | ".join(cols) + " |")
    print("| --- | " + " | ".join("---" for _ in cols) + " |")
    for r, row in rows.items():
        print(f"| {r} | " + " | ".join(f"{row[c]:.3f}" for c in cols) + " |")


if __name__ == "__main__":
    main(sys.argv[1])
