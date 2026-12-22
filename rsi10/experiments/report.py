"""Tables and the figure of a reading, written from its records.

    python -m rsi10.experiments.report --reading reading.json --foresight foresight.json --out DIR [--title TEXT]

Writes ``DIR/README.md`` and ``DIR/growth.png`` (the figure needs matplotlib).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

SAYS = {
    "A1": "it acquires never-met kinds better than at birth",
    "B1": "awake, the author of the last day beats the author of birth",
    "B2": "asleep, the author of the last day beats the author of birth",
    "C1": "a life with the learner of the day as author beats one with the learner of birth",
    "G1": "a life that writes its frame beats the same life in RSI-9's frame",
    "C2": "a life with the learner of the day as author beats one with hand-written variation",
    "D1": "the improver goes on getting better with age",
    "D2": "the system goes on getting better with age",
    "D3": "its lead over the frozen system widens with age",
    "E1": "its improver beats hand-written variation",
    "E2": "its improver beats the frozen improver",
    "G2": "its lead over the same life in RSI-9's frame widens with age",
    "T": "take-off: late in life it gains more a day than in its middle",
}
CLAIM = ("A1", "B1", "B2", "C1", "G1")


def p_(v: float) -> str:
    return "< 0.0001" if v < 1e-4 else f"{v:.4f}"


def readings_table(R: dict, names) -> list[str]:
    out = ["| Reading | What it says if it holds | Advantage | Kinds in favour | p over kinds | after Holm | Lives in favour | p over lives | CPU | Holds |",
           "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for n in names:
        r = R[n]
        unit = "% a doubling" if n.startswith("D") or n == "G2" else "% a day" if n == "T" else "%"
        out.append(f"| **{n}** | {SAYS[n]} | {r['advantage']:+.2f}{unit} | {r['kinds_positive']} of {r['n_kinds']} | {p_(r['p_kinds'])} | {p_(r['p_kinds_holm'])} | "
                   f"{r['lives_positive']} of {r['n_lives']} | {p_(r['p_lives'])} | {r['cpu']:.2f} | {'**yes**' if r['holds'] else 'no'} |")
    return out


BESIDE = (("`awake_*.json.gz`", "the exams awake, one row a job and a stream: seed and part in the name"),
          ("`asleep_*.json.gz`", "the exams asleep: every successor's bits on every stream"),
          ("`others.json.gz`", "the other programs and the learner written by hand on the same halves"),
          ("`lives.json.gz`", "of every life: the SHA-256 of its file, the learner after every sleep that changed it, what every day brought"),
          ("`reading.json`", "the registered reading (`experiments/reading.py`), by reading, kind and life"),
          ("`recheck.txt`", "the same readings by a program that shares no code with it (`experiments/recheck.py`)"),
          ("`foresight.json`", "how well the authors foresee another life's useful lines (`experiments/foresight.py`)"),
          ("`after_reading.json`", "comparisons that were not registered, made after the reading (`experiments/after_reading.py`)"),
          ("`growth.png`", "the figure"))


def tables(d: dict, foresight: dict | None, title: str) -> str:
    R, end = d["readings"], d["days"]
    out = [f"# {title}", "", f"Written by `rsi10/experiments/report.py` from the records of the exams: {len(d['seeds'])} lives an arm, {end} days, {d['streams']} streams.",
           "An advantage is 100 times the mean logarithm of the ratio of the code lengths of the unseen parts (the last quarter of each stream); positive favours the first side.", "",
           "## The readings that decide", ""] + readings_table(R, CLAIM)
    yes = lambda v: "**holds**" if v else "**does not hold**"
    out += ["", f"By the plan's rule the claim (A1, B1 and B2) {yes(d['claim']['holds'])}; C1, that the recursion pays, {yes(d['claim']['recursion_pays'])}; "
            f"G1, that writing its frame pays, {yes(d['claim']['frame_pays'])}. Holm's correction runs over {len(d['claim']['family'])} comparisons, "
            f"{len(d['claim']['family']) - len(CLAIM)} of them of earlier protocols. The test of a take-off, T, {yes(d['claim']['take_off'])}: a day brought "
            f"{d['readings']['T']['rate_mid']:+.4f}% from day 16 to day 32 and {d['readings']['T']['rate_late']:+.4f}% from day 64 to day 128."]
    out += ["", "## The second family", ""] + readings_table(R, [n for n in R if n not in CLAIM])
    out += ["", "## From age to age", "", "What each doubling of the age added (%, mean over kinds and lives; p over kinds, not corrected).", ""]
    steps = R["D2"]["steps"]
    out += ["| | " + " | ".join(f"day {t['from']} to {t['to']}" for t in steps) + " |", "| --- |" + " --- |" * len(steps)]
    for n, what in (("D2", "the system"), ("D3", "its lead over the frozen system"), ("G2", "its lead over the same life in RSI-9's frame"), ("D1", "its improver, on one fixed learner")):
        out.append(f"| {what} ({n}) | " + " | ".join(f"{t['advantage']:+.2f} (p {p_(t['p_kinds'])})" for t in R[n]["steps"]) + " |")
    if foresight:
        rows = foresight["rows"]
        names = list(dict.fromkeys(r["author"] for r in rows))
        out += ["", f"How well its author foresees another life's useful lines (bits a line, the last {foresight['lines']} of that life's record after reading the rest):", "",
                "| " + " | ".join(n.replace("self ", "day ") for n in names) + " |", "|" + " --- |" * len(names),
                "| " + " | ".join(f"{np.mean([r['all'] for r in rows if r['author'] == n]):.1f}" for n in names) + " |"]
        some = [r for r in rows if "after reading" in r and r["author"] != "self 0"]
        out += ["", f"The author of day {end}, after reading only the last " + ", ".join(f"{k}: {np.mean([r['after reading'][k] for r in some]):.1f}" for k in some[0]["after reading"]) + " lines."]
    out += ["", "## Every job", "", "Bits a byte of the unseen parts, geometric mean over kinds and lives, before and after rewriting; tries in full, CPU seconds and modelled seconds a stream.", "",
            "| Job | before | after | tries | CPU | modelled |", "| --- | --- | --- | --- | --- | --- |"]
    out += [f"| {j} | {v['before']:.4f} | {v['after']:.4f} | {v['tries']:.0f} | {v['cpu']:.2f} | {v['work'] / 1e9:.2f} |" for j, v in d["levels"].items()]
    out += ["", "## Kind by kind", "", "| Kind | " + " | ".join(CLAIM) + " |", "| --- |" + " --- |" * len(CLAIM)]
    for k in sorted(R["A1"]["kinds"], key=lambda k: -R["C1"]["kinds"][k]):
        out.append(f"| {k.split('/')[1]} | " + " | ".join(f"{R[n]['kinds'][k]:+.1f}" for n in CLAIM) + " |")
    out += ["", "## Life by life", "", "| Reading | " + " | ".join(f"seed {s}" for s in d["seeds"]) + " |", "| --- |" + " --- |" * len(d["seeds"])]
    out += [f"| {n} | " + " | ".join(f"{v:+.1f}" for v in R[n]["lives"]) + " |" for n in CLAIM]
    out += ["", "## Other programs on the same halves", "",
            "For scale only. These programs do not search and take milliseconds; the PAQ family, the strongest of this sort, was not measured.", "",
            "| Program | bits a byte | the system, rewritten, against it | not rewritten |", "| --- | --- | --- | --- |"]
    for n, v in d["others_levels"].items():
        a = d["others"][n]
        out.append(f"| {n} | {v:.4f} | {a['rewritten']['advantage']:+.1f}% ({a['rewritten']['kinds_positive']} of {a['rewritten']['n_kinds']} kinds) | "
                   f"{a['not rewritten']['advantage']:+.1f}% ({a['not rewritten']['kinds_positive']}) |")
    return "\n".join(out) + "\n"


def headline(R: dict) -> str:
    """The title of panel a, from the readings G1 and C2: true whatever they came to."""
    g1, c2 = R["G1"], R["C2"]
    first = "ahead of RSI-9's frame" if g1["holds"] else "not clearly ahead of RSI-9's frame"
    if c2["holds"]:
        second = "ahead of a hand-written rule"
    elif c2["advantage"] < 0 and c2["p_lives"] <= 0.05:
        second = "behind a hand-written rule"
    else:
        second = "level with a hand-written rule"
    return f"Never-met kinds: writing its frame, {first}; {second}"


def figure(d: dict, path: Path) -> None:
    """Above: the advantage over birth at every age. Below: what the readings compare, kind by kind."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.titlesize": 9, "axes.labelsize": 9, "xtick.labelsize": 7, "ytick.labelsize": 7,
                         "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left", "savefig.dpi": 300, "legend.frameon": False})
    ink = {"self": "#0B5FA5", "fixed": "#2E8B57", "frozen": "#6B6B6B", "hand": "#B35C00"}
    names = {"self": "writes its parts and frame", "fixed": "the same in RSI-9's frame", "frozen": "its author never changes", "hand": "hand-written variation"}
    c, R = d["course"], d["readings"]
    fig = plt.figure(figsize=(7.2, 6.6))
    a, b = fig.add_axes([0.10, 0.575, 0.60, 0.37]), fig.add_axes([0.36, 0.08, 0.62, 0.37])
    ages = c["ages"]
    for arm, m in (("frozen", "s"), ("fixed", "^"), ("self", "o")):
        y = np.array(c[arm])                                                         # [life, age]
        a.plot(ages, y.T, color=ink[arm], lw=0.5, alpha=0.25)
        a.plot(ages, y.mean(0), color=ink[arm], lw=2, marker=m, ms=4.5)
    last = {arm: float(np.mean(c[arm], axis=0)[-1]) for arm in ("self", "fixed", "frozen")} | {"hand": float(np.mean(c["hand"]))}
    a.plot([ages[-1]], [last["hand"]], color=ink["hand"], marker="D", ms=6, ls="none", clip_on=False)
    a.set_xscale("log", base=2)
    a.set_xlim(ages[0] / 1.15, ages[-1] * 1.12)
    a.margins(y=0.06)
    a.set_xticks(ages, [str(x) for x in ages])
    a.minorticks_off()
    lo, hi = a.get_ylim()                                                            # names at the right end, kept apart
    gap, at = 0.085 * (hi - lo), {}
    for k in sorted(last, key=lambda k: last[k]):
        at[k] = max(last[k], max(at.values()) + gap) if at else last[k]
    shift = np.mean([at[k] - last[k] for k in last])
    for k in last:
        a.annotate(names[k], (ages[-1] * 1.06, last[k]), xytext=(ages[-1] * 1.32, at[k] - shift), fontsize=8, color=ink[k], va="center",
                   arrowprops={"arrowstyle": "-", "lw": 0.6, "color": ink[k], "shrinkA": 1, "shrinkB": 1}, annotation_clip=False)
    a.set_xlabel("age (days, doubling)")
    a.set_ylabel("fewer bits than at birth (%)")
    a.set_title(headline(R))
    rows = [("B1", "author of the last day\nagainst author of birth, awake"), ("B2", "the same, asleep"), ("C1", "a whole life: own author\nagainst one that never changes"),
            ("G1", "a whole life: own frame\nagainst RSI-9's frame"), ("C2", "a whole life: own author\nagainst hand-written variation")]
    rng = np.random.default_rng(0)
    for i, (n, label) in enumerate(rows):
        v, y = np.array(list(R[n]["kinds"].values())), len(rows) - 1 - i
        b.plot(v, y + rng.uniform(-0.2, 0.2, len(v)), ".", color="#8C99A6", ms=5, mew=0)
        ok = R[n]["holds"]
        b.plot([v.mean()], [y], marker="o" if ok else "D", mfc=ink["self"] if ok else "white", mec=ink["self"], ms=8, ls="none", mew=1.5, zorder=3)
    b.axvline(0, color="#444444", lw=0.8, zorder=0)
    b.set_yticks(range(len(rows) - 1, -1, -1), [label for _, label in rows])
    b.tick_params(axis="y", length=0, labelsize=8)
    b.set_ylim(-0.6, len(rows) - 0.4)
    b.margins(x=0.05)
    b.set_xlabel("advantage of the first (%)")
    b.set_title("What the tests compare (a dot is a kind; filled: the reading holds)", x=-0.52)
    fig.text(0.012, 0.952, "a", fontsize=10, fontweight="bold")
    fig.text(0.012, 0.457, "b", fontsize=10, fontweight="bold")
    fig.savefig(path)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reading", required=True)
    ap.add_argument("--foresight")
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="RSI-9: the registered test")
    ap.add_argument("--note", default="", help="a paragraph under the title")
    a = ap.parse_args()
    d = json.loads(Path(a.reading).read_text())
    out = Path(a.out)
    text = tables(d, json.loads(Path(a.foresight).read_text()) if a.foresight else None, a.title)
    beside = [f"| {name} | {what} |" for name, what in BESIDE if list(out.glob(name.strip("`")))]
    if beside:
        text = text.rstrip("\n") + "\n\n## Files beside this one\n\n| File | What it holds |\n| --- | --- |\n" + "\n".join(beside) + "\n"
    if a.note:
        text = text.replace("\n\n", f"\n\n{a.note}\n\n", 1)
    (out / "README.md").write_text(text)
    if "course" in d:
        figure(d, out / "growth.png")


if __name__ == "__main__":
    main()
