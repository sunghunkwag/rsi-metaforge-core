"""Tables and the figure of a reading, written from its records.

    python -m rsi9.experiments.report --reading reading.json --foresight foresight.json --out DIR [--title TEXT]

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
    "C2": "the same against hand-written variation",
    "C3": "the same against random programs",
    "D1": "the improver goes on getting better with age",
    "D2": "the system goes on getting better with age",
    "D3": "its lead over the frozen system widens with age",
    "E1": "its improver beats hand-written variation",
    "E2": "its improver beats the frozen improver",
    "F1": "the council, parts that exchange vectors, beats trying lines one by one",
}
CLAIM = ("A1", "B1", "B2", "C1")


def p_(v: float) -> str:
    return "< 0.0001" if v < 1e-4 else f"{v:.4f}"


def readings_table(R: dict, names) -> list[str]:
    out = ["| Reading | What it says if it holds | Advantage | Kinds in favour | p over kinds | after Holm | Lives in favour | p over lives | CPU | Holds |",
           "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for n in names:
        r = R[n]
        unit = "% a doubling" if n.startswith("D") else "%"
        out.append(f"| **{n}** | {SAYS[n]} | {r['advantage']:+.2f}{unit} | {r['kinds_positive']} of {r['n_kinds']} | {p_(r['p_kinds'])} | {p_(r['p_kinds_holm'])} | "
                   f"{r['lives_positive']} of {r['n_lives']} | {p_(r['p_lives'])} | {r['cpu']:.2f} | {'**yes**' if r['holds'] else 'no'} |")
    return out


def tables(d: dict, foresight: dict | None, title: str) -> str:
    R, end = d["readings"], d["days"]
    out = [f"# {title}", "", f"Written by `rsi9/experiments/report.py` from the records of the exams: {len(d['seeds'])} lives an arm, {end} days, {d['streams']} streams.",
           "An advantage is 100 times the mean logarithm of the ratio of the code lengths of the unseen halves; positive favours the first side.", "",
           "## The readings that decide", ""] + readings_table(R, CLAIM)
    out += ["", f"By the plan's rule the claim (A1, B1 and B2) **{'holds' if d['claim']['holds'] else 'does not hold'}**, and C1, that the recursion pays, "
            f"**{'holds' if d['claim']['recursion_pays'] else 'does not hold'}**. Holm's correction runs over {len(d['claim']['family'])} comparisons, nine of them of earlier protocols."]
    out += ["", "## The second family", ""] + readings_table(R, [n for n in R if n not in CLAIM])
    out += ["", "## From age to age", "", "What each doubling of the age added (%, mean over kinds and lives; p over kinds, not corrected).", ""]
    steps = R["D2"]["steps"]
    out += ["| | " + " | ".join(f"day {t['from']} to {t['to']}" for t in steps) + " |", "| --- |" + " --- |" * len(steps)]
    for n, what in (("D2", "the system"), ("D3", "its lead over the frozen system"), ("D1", "its improver, on one fixed learner")):
        out.append(f"| {what} ({n}) | " + " | ".join(f"{t['advantage']:+.2f} (p {p_(t['p_kinds'])})" for t in R[n]["steps"]) + " |")
    if foresight:
        rows = foresight["rows"]
        names = list(dict.fromkeys(r["author"] for r in rows))
        out += ["", f"How well its author foresees another life's useful lines (bits a line, the last {foresight['lines']} of that life's record after reading the rest):", "",
                "| " + " | ".join(n.replace("self ", "day ") for n in names) + " |", "|" + " --- |" * len(names),
                "| " + " | ".join(f"{np.mean([r['all'] for r in rows if r['author'] == n]):.1f}" for n in names) + " |"]
        some = [r for r in rows if "after reading" in r and r["author"] != "self 0"]
        out += ["", f"The author of day {end}, after reading only the last " + ", ".join(f"{k}: {np.mean([r['after reading'][k] for r in some]):.1f}" for k in some[0]["after reading"]) + " lines."]
    out += ["", "## Every job", "", "Bits a byte of the unseen halves, geometric mean over kinds and lives, before and after rewriting; tries in full, CPU seconds and modelled seconds a stream.", "",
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


def figure(d: dict, course: dict, path: Path) -> None:
    """Left: the advantage over birth at every age. Right: what decides, kind by kind."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "axes.labelsize": 9, "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.titlelocation": "left", "savefig.dpi": 400, "legend.frameon": False})
    ink = {"self": "#0B5FA5", "frozen": "#8A8A8A", "hand": "#C46A00", "soup": "#7A5195"}
    names = {"self": "learner of the day\nwrites (self)", "frozen": "learner of birth\nwrites (frozen)", "hand": "hand-written\nvariation", "soup": "random\nprograms"}
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.2, 3.3), gridspec_kw={"width_ratios": [1.12, 1], "wspace": 0.62})
    ages = course["ages"]
    for arm in ("frozen", "self"):
        y = np.array(course[arm])                                                    # [life, age]
        a.plot(ages, y.T, color=ink[arm], lw=0.5, alpha=0.28)
        a.plot(ages, y.mean(0), color=ink[arm], lw=2, marker="o" if arm == "self" else "s", ms=4)
    last = {arm: float(np.mean(course[arm], axis=0)[-1]) for arm in ("self", "frozen")} | {arm: float(np.mean(course[arm])) for arm in ("hand", "soup")}
    for arm, m in (("hand", "D"), ("soup", "^")):
        a.plot([ages[-1]], [last[arm]], color=ink[arm], marker=m, ms=5, ls="none")
    # the names at the right end, pushed apart where they would touch
    order = sorted(last, key=lambda k: last[k])
    lo, hi = a.get_ylim()
    gap, at = 0.135 * (hi - lo), {}
    for k in order:
        at[k] = max(last[k], max(at.values()) + gap) if at else last[k]
    shift = np.mean([at[k] - last[k] for k in order])
    for k in order:
        a.annotate(names[k], (ages[-1], last[k]), xytext=(ages[-1] * 1.42, at[k] - shift), fontsize=8, color=ink[k] if k != "frozen" else "#5A5A5A", va="center",
                   arrowprops={"arrowstyle": "-", "lw": 0.6, "color": ink[k]}, annotation_clip=False)
    a.set_xscale("log", base=2)
    a.set_xticks(ages, [str(x) for x in ages])
    a.minorticks_off()
    a.set_xlabel("age of the system (days, each step a doubling)")
    a.set_ylabel("fewer bits than at birth (%)")
    a.set_title(course["title a"])
    R = d["readings"]
    rows = course["rows"]
    rng = np.random.default_rng(0)
    for i, (n, label) in enumerate(rows):
        v = np.array(list(R[n]["kinds"].values()))
        y = len(rows) - 1 - i
        b.plot(v, y + rng.uniform(-0.17, 0.17, len(v)), ".", color="#9AA5B1", ms=5, mew=0)
        b.plot([v.mean()], [y], marker="o" if R[n]["holds"] else "D", mfc=ink["self"] if R[n]["holds"] else "white", mec=ink["self"], ms=7, ls="none", mew=1.3)
    b.axvline(0, color="#444444", lw=0.8)
    b.set_yticks(range(len(rows) - 1, -1, -1), [label for _, label in rows])
    b.set_ylim(-0.6, len(rows) - 0.4)
    b.margins(x=0.05)
    b.set_xlabel("advantage of the first side (%)")
    b.set_title(course["title b"])
    for ax, s in ((a, "a"), (b, "b")):
        ax.text(-0.17 if s == "a" else -0.62, 1.03, s, transform=ax.transAxes, fontsize=10, fontweight="bold", va="bottom")
    fig.savefig(path, bbox_inches="tight")
    return fig


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reading", required=True)
    ap.add_argument("--foresight")
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="RSI-9: the registered test")
    a = ap.parse_args()
    d = json.loads(Path(a.reading).read_text())
    out = Path(a.out)
    (out / "README.md").write_text(tables(d, json.loads(Path(a.foresight).read_text()) if a.foresight else None, a.title))
    if "course" in d:
        figure(d, d["course"] | {"title a": "Growth slows with age", "title b": "What the tests compare",
                                 "rows": [("B1", "last-day author against\nbirth author, awake"), ("B2", "last-day author against\nbirth author, asleep"),
                                          ("C1", "own author against\nfrozen author, whole life"), ("C2", "own author against\nhand-written, whole life"),
                                          ("F1", "council against trying\nlines one by one")]}, out / "growth.png")


if __name__ == "__main__":
    main()
