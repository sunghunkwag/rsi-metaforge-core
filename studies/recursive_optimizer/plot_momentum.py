"""Plot the recorded allocation trajectories and paired confirmation outcomes."""
import json
from pathlib import Path
from statistics import fmean

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import FuncFormatter


ROOT = Path(__file__).resolve().parents[2] / "rsi6/results/momentum_transfer"
INK, MUTED, TEAL, AMBER, BLUE = "#132D43", "#4E6477", "#007867", "#B14B23", "#4865AD"


def figure():
    dev, fresh = [json.loads((ROOT / f"{k}.json").read_bytes())["panels"]
                  for k in ("scores", "confirmation")]
    fig, (left, right) = plt.subplots(1, 2, figsize=(12, 5.8), gridspec_kw={"width_ratios": [1.2, 1]})
    fig.subplots_adjust(left=.081, right=.975, top=.705, bottom=.205, wspace=.26)
    fig.text(.034, .91, "Packing gains on larger knapsack problems", fontsize=21, color=INK, weight="bold")
    fig.text(.035, .85, "Each solver used 12 gradient calls and the same decoder. "
             "Every selection satisfied all capacity constraints.", fontsize=11, color=MUTED)

    left.set_title("180 development cases", loc="left", fontsize=14, color=INK, weight="bold", pad=24)
    left.text(0, 1.065, "Mean feasible value as a share of the best known value",
              transform=left.transAxes, fontsize=10, color=MUTED)
    left.axvspan(22, 24.25, color="#F1F4F7", zorder=0)
    for arm, color, label, style in (("full", TEAL, "Self-applied with projection", "-"),
                                     ("ordinary", BLUE, "Fixed outer rule with projection", "-"),
                                     ("plain", AMBER, "Unmodified continuation", "-"),
                                     ("accelerated", MUTED, "Nesterov", "--")):
        a, b = [panel["scores"]["feasible"][arm] for panel in dev.values()]
        y = [100*fmean(x+y) for x, y in zip(a, b)]
        left.plot(range(16, 25), y, label=label, color=color, ls=style, lw=2.2,
                  marker="o" if style == "-" else None, ms=4)
    left.set_xticks(range(16, 25))
    left.set_xlim(15.8, 24.2)
    left.set_ylim(96.82, 97.9)
    left.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.1f}%"))
    left.set_xlabel("Generation", color=MUTED, labelpad=6)
    left.legend(loc="center left", bbox_to_anchor=(.25, .37), frameon=False,
                fontsize=9.3, labelcolor=INK, ncol=1)

    right.set_title("90 new cases with 500 items", loc="left", fontsize=14, color=INK, weight="bold", pad=24)
    right.text(0, 1.065, "G24 minus Nesterov, percentage points per case",
               transform=right.transAxes, fontsize=10, color=MUTED)
    for i, p in enumerate(("A", "B")):
        scores = fresh[p]["scores"]["feasible"]
        changes = sorted(100*(x-y) for x, y in zip(scores["full"][0], scores["accelerated"][0]))
        offset = 49*i
        right.bar(range(offset, offset+45), changes, width=.91,
                  color=[TEAL if v >= 0 else AMBER for v in changes])
        right.hlines(fmean(changes), offset-1, offset+45, color=INK, lw=1.6, ls=(0, (4, 2)))
    right.axhline(0, color=MUTED, lw=.8)
    right.set_xticks((22, 71), ("Panel A", "Panel B"))
    right.set_xlim(-2, 94)
    right.set_xlabel("Sorted within panel  /  dashed lines show means", color=MUTED, labelpad=6)
    for axis in (left, right):
        axis.tick_params(length=0, labelcolor=MUTED, labelsize=9.5, pad=5)
        axis.grid(axis="y", color="#DEE4EB", lw=.8)
        axis.set_axisbelow(True)
        for spine in axis.spines.values():
            spine.set_visible(False)
    fig.text(.035, .042, "Neither stream accepted G23 or G24. On new cases, adjusted p = .0356 for A "
             "and .0830 for B. Both panels needed p < .05.", fontsize=10, color=MUTED)
    fig.savefig(ROOT / "transfer.png", dpi=135)
    plt.close(fig)


if __name__ == "__main__":
    figure()
