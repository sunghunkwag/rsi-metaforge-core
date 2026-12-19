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


def _row(label: str, r: dict) -> str:
    lp = r["loops"]
    holm = f" ({fmt_p(r['p_items_holm'])}; n {r['n_items']})" if "p_items_holm" in r else f" (n {r['n_items']})"
    holds = ("**yes**" if r["holds"] else "no") if "holds" in r else "not a test of the plan"
    return (f"| {label} | {r['advantage']:+.4f} | {fmt_p(r['p_items'])}{holm} | {lp['positive']} of {lp['n']} positive | "
            f"{lp['p']:.4f} | {holds} |")


HEAD = ("| Reading | advantage | items: p (Holm) | loops with the sign | loops: exact p | holds |\n"
        "| --- | --- | --- | --- | --- | --- |")


def _panel_rows(rows: dict) -> None:
    cols = list(next(iter(rows.values())))
    print("| Rule | " + " | ".join(cols) + " |")
    print("| --- | " + " | ".join("---" for _ in cols) + " |")
    for r, row in rows.items():
        print(f"| {r} | " + " | ".join(f"{row[c]:.3f}" for c in cols) + " |")


def s1(d: dict) -> None:
    R = d["readings"]
    label = {"S1a": "S1a: the extended frame against the same frame, after six more generations each",
             "S1b": "S1b: the extended frame's rule against separable CMA-ES itself",
             "carry_over": "the rule carried into the extended frame, before any search, against the rule it came from",
             "base_vs_source": "six more generations in the same frame against the rule they started from",
             "base_vs_sepcma": "the same frame's rule after six more generations against separable CMA-ES itself"}
    print("\n### S1: one more direction to sample along\n")
    print(HEAD)
    for k in ("S1a", "S1b", "carry_over", "base_vs_source", "base_vs_sepcma"):
        print(_row(label[k], R[k]))
    kinds = list(R["S1a"]["by_kind"])
    print("\nBy kind (advantage; positive favours the first rule named):\n")
    print("| Reading | " + " | ".join(kinds) + " |")
    print("| --- | " + " | ".join("---" for _ in kinds) + " |")
    for k in ("S1a", "S1b", "carry_over", "base_vs_source", "base_vs_sepcma"):
        print(f"| {k} | " + " | ".join(f"{R[k]['by_kind'][x]:+.3f}" for x in kinds) + " |")
    print("\nMonitor score on the train families after the sixth generation, loop by loop (lower is better):\n")
    print("| Frame | " + " | ".join(f"loop {s}" for s in d["seeds"]) + " | adopted (per loop) | CPU-seconds (mean) |")
    print("| --- | " + " | ".join("---" for _ in d["seeds"]) + " | --- | --- |")
    for arm, name in (("base", "same frame (171 numbers)"), ("ext", "extended frame (173 numbers)")):
        c = d["course"][arm]
        print(f"| {name} | " + " | ".join(f"{row[-1]:.3f}" for row in c["train"]) + f" | {c['adopted']} | {sum(c['cpu']) / len(c['cpu']):.0f} |")
    print("\n### S1: the panel, rule by rule\n")
    _panel_rows(d["panel_table"])


def s2(d: dict) -> None:
    R = d["readings"]
    label = {"R1'": "R1', first half: the rule after generation 8 against its blank start, on the panel",
             "R2'": "R2', second half: the same two rules as improvers (identical artifacts, matched budget)",
             "R3'": "R3': `rec` against `fix_init` after generation 8, on the panel",
             "R1b'": "R1b': the rule after generation 8 against separable CMA-ES itself, on the panel",
             "R2b'": "R2b': the rule after generation 8 against separable CMA-ES, as improvers"}
    print("\n### S2: blank rules of new seeds, with the second chance\n")
    print(HEAD)
    for k in ("R1'", "R2'", "R3'", "R1b'", "R2b'"):
        print(_row(label[k], R[k]))
    fp = d["first_protocol_holm"]
    print(f"\nIn the family of four that decides the blank start (rule 2 of section 14), the first protocol's item-level "
          f"tests read: R1 Holm p {fmt_p(fp['R1'])}, R2 Holm p {fmt_p(fp['R2'])}.")
    print(f"\nThe hypothesis (R1' and R2') for the blank start, by the second protocol: "
          f"**{'holds' if d['hypothesis_holds'] else 'does not hold'}**.\n")
    kinds = list(R["R1'"]["by_kind"])
    print("By kind (advantage; positive favours the first rule named):\n")
    print("| Reading | " + " | ".join(kinds) + " |")
    print("| --- | " + " | ".join("---" for _ in kinds) + " |")
    for k in ("R1'", "R3'", "R1b'"):
        print(f"| {k} | " + " | ".join(f"{R[k]['by_kind'][x]:+.3f}" for x in kinds) + " |")
    print("\nImprover test, mean outcome (the successor against the artifact; lower is better):\n")
    for k in ("R2'", "R2b'"):
        r = R[k]
        print(f"* {k}: {r['mean_outcome']['a']:+.4f} for the rule after generation 8, {r['mean_outcome']['b']:+.4f} for the other improver; "
              + ", ".join(f"advantage from the {a} artifact {v:+.4f}" for a, v in r["by_artifact"].items()))
    g = len(d["course"]["rec"]["train"])
    print("\nCourse (mean over the six loops of the monitor's train-family score; lower is better):\n")
    print("| Arm | " + " | ".join(str(i + 1) for i in range(g)) + " | left its start | adopted (per loop) | of them from the elite | CPU-seconds (mean) |")
    print("| --- | " + " | ".join("---" for _ in range(g)) + " | --- | --- | --- | --- |")
    for arm, name in (("rec", "`rec`"), ("fix_init", "`fix_init`")):
        c = d["course"][arm]
        print(f"| {name} | " + " | ".join(f"{v:.3f}" for v in c["train"]) + f" | {c['left_start']} of {len(d['seeds'])} | {c['adopted']} | "
              f"{c['adopted_from_elite']} | {sum(c['cpu']) / len(c['cpu']):.0f} |")
    print("\nThe same, loop by loop, after generation 8: `rec` " + ", ".join(f"{row[-1]:.3f}" for row in d["course"]["rec"]["per_loop_train"])
          + "; `fix_init` " + ", ".join(f"{row[-1]:.3f}" for row in d["course"]["fix_init"]["per_loop_train"]) + ".")
    print("\n### S2: the panel, rule by rule\n")
    _panel_rows(d["panel_table"])


def main(path: str) -> None:
    d = json.load(open(path))
    if "starts" not in d:
        (s1 if "S1a" in d["readings"] else s2)(d)
        return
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
