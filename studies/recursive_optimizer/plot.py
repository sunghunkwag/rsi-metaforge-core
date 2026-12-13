"""Optional figure for the archived development run. Requires Matplotlib."""
import json
from pathlib import Path
from statistics import fmean

import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import FormatStrFormatter


ROOT = Path(__file__).resolve().parents[2] / "rsi6/results/recursive_optimizer"
MEASURES = (("digits", "Handwritten digits", "Mean log probability of the correct digit", 2),
            ("chess", "Chess endgame outcomes", "Mean log probability of the correct outcome", 2),
            ("bound", "Allocation upper bound", "Best known value divided by the dual bound", 4),
            ("feasible", "Feasible packing value", "Feasible profit divided by the best known value", 3))


def figure():
    first, later = [json.loads((ROOT / file).read_bytes())["scores"]
                    for file in ("scores.json", "late_scores.json")]
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    fig.subplots_adjust(left=.098, right=.966, top=.751, bottom=.112, wspace=.235, hspace=.62)
    dark, gray, blue, orange = "#112D42", "#546878", "#00786C", "#BB551E"
    fig.text(.036, .945, "Transfer across 16 optimizer generations", fontsize=21,
             color=dark, weight="bold")
    fig.text(.036, .902, "Every task starts from zero with 12 gradient calls. Higher is better on each scale.",
             fontsize=11, color=gray)
    for ax, (d, title, desc, places) in zip(axes.flat, MEASURES):
        def values(arm):
            a, b = (first[p][d][arm] + later[p][d][arm] for p in ("A", "B"))
            return [fmean(x + y) for x, y in zip(a, b)]
        fixed = fmean(first["A"][d]["accelerated"][0] + first["B"][d]["accelerated"][0])
        ax.set_title(title, loc="left", fontsize=14, color=dark, weight="bold", pad=25)
        ax.text(0, 1.06, desc, transform=ax.transAxes, fontsize=9.5, color=gray)
        ax.axvline(8, color="#BDC9D1", lw=1, ls=":")
        ax.plot(values("recursive"), color=blue, lw=2.5, marker="o", ms=4,
                label="Self-applied optimizer", zorder=4)
        ax.plot(values("ordinary"), color=orange, lw=2, marker="o", ms=3,
                label="Ordinary meta-learning")
        ax.axhline(fixed, color=gray, ls=(0, (5, 3)), lw=1.6, label="Fixed Nesterov")
        ax.set_xticks(range(0, 17, 2))
        ax.set_xlim(-.3, 16.3)
        ax.margins(y=.1)
        ax.yaxis.set_major_formatter(FormatStrFormatter(f"%.{places}f"))
        ax.grid(axis="y", color="#E0E7EB", lw=.8)
        ax.set_axisbelow(True)
        ax.tick_params(colors=gray, length=0, pad=6, labelsize=9)
        for spine in ax.spines.values():
            spine.set_visible(False)
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="upper left", ncol=3,
               bbox_to_anchor=(.026, .889), frameon=False, fontsize=11, labelcolor=dark)
    fig.text(.036, .031, "Pooled item means across panels A and B. The dotted line marks the G8 checkpoint. "
             "Tests use each panel separately.", color=gray, fontsize=9.5)
    fig.savefig(ROOT / "transfer.png", dpi=140)
    plt.close(fig)


if __name__ == "__main__":
    figure()
