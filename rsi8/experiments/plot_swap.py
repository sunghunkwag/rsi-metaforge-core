"""The registered reading as one figure, drawn from ``reading.json`` alone.

    python -m rsi8.experiments.plot_swap reading.json --out swap.png

Three panels. (a) The recursive arm's improver against the improver it started from after
generations 0, 2, 4 and 6 (level-1 swap on the sealed families), loop by loop and in the mean.
(b) The same measure after generation 6 for every arm, loop by loop. (c) The level-2 swap: the
improver a search hands on when the recursive arm's improver does the searching, against what the
starting improver and separable CMA-ES hand on from the same artifacts, loop by loop. In (b) and
(c) a point is a loop and the tick is the mean of the six, the value the reading reports.

Plain matplotlib. ``draw`` returns the figure, so that a caller can style and check it.
"""
from __future__ import annotations

import argparse
import json

import numpy as np

ARMS = (("rec", "rec", "#0072B2", "o"), ("tern", "tern", "#009E73", "D"),
        ("fix_init", "fix_init", "#6B6B6B", "s"), ("hand:sepcma", "hand:\nsepcma", "#A6761D", "^"))
READING_OF_ARM = {"rec": "A1", "tern": "A_tern", "fix_init": "A_fix", "hand:sepcma": "A_hnd"}


def values(d: dict) -> dict:
    """What the figure shows, as arrays (also for a caller that wants to print them)."""
    R, c = d["readings"], d["course_level1"]
    gens = c["generations"]
    return {"generations": gens,
            "course": np.array([c["per_loop"][str(g)] for g in gens]).T,                 # [loop, generation]
            "final": {arm: np.array(R[READING_OF_ARM[arm]]["loops"]["per_loop"]) for arm, *_ in ARMS},
            "level2": {"starting improver": np.array(R["B1"]["loops"]["per_loop"]),
                       "separable CMA-ES": np.array(R["B1b"]["loops"]["per_loop"])}}


def _strip(ax, x: float, y: np.ndarray, color: str, marker: str) -> None:
    """Six loops as points with a small fixed spread, and their mean (the value the reading reports) as a tick."""
    offsets = np.linspace(-0.16, 0.16, y.shape[0])
    ax.scatter(x + offsets, y, s=16, color=color, marker=marker, alpha=0.75, linewidths=0, zorder=3)
    ax.plot([x - 0.26, x + 0.26], [np.mean(y)] * 2, color=color, lw=2.0, zorder=4, solid_capstyle="butt")


def draw(d: dict, figsize=(7.2, 3.0), titles=("rec, six loops", "Every arm, generation 6", "One level up")):
    import matplotlib.pyplot as plt

    v = values(d)
    fig = plt.figure(figsize=figsize)
    grid = fig.add_gridspec(1, 4, width_ratios=[1.1, 1.2, 0.5, 0.9], wspace=0.12)   # the third column is a spacer
    ax_a = fig.add_subplot(grid[0, 0])
    ax_b = fig.add_subplot(grid[0, 1], sharey=ax_a)
    ax_c = fig.add_subplot(grid[0, 3])

    blue = ARMS[0][2]
    x = np.array(v["generations"])
    for row in v["course"]:
        ax_a.plot(x, row, color=blue, lw=0.7, alpha=0.4, zorder=2)
    ax_a.plot(x, v["course"].mean(axis=0), color=blue, lw=1.9, marker="o", ms=4.5, zorder=4)
    ax_a.set_xticks(x)
    ax_a.set_xlabel("Generation of the loop")
    ax_a.set_ylabel("Advantage over the starting improver\n(level-1 jobs, sealed families)")
    ax_a.set_title(titles[0], loc="left")

    for i, (arm, label, color, marker) in enumerate(ARMS):
        _strip(ax_b, i, v["final"][arm], color, marker)
    ax_b.set_xticks(range(len(ARMS)))
    ax_b.set_xticklabels([label for _, label, _, _ in ARMS])
    ax_b.set_xlim(-0.6, len(ARMS) - 0.4)
    ax_b.set_xlabel("Arm (who searched)")
    ax_b.set_title(titles[1], loc="left")
    ax_b.tick_params(labelleft=False)

    for i, (name, y) in enumerate(v["level2"].items()):
        _strip(ax_c, i, y, blue, "o")
    ax_c.set_xticks(range(2))
    ax_c.set_xticklabels(["starting\nimprover", "separable\nCMA-ES"])
    ax_c.set_xlim(-0.6, 1.6)
    ax_c.set_xlabel("rec as searcher, against")
    ax_c.set_ylabel("Advantage of the improver handed on\n(level-2 swap, 18 cells)")
    ax_c.set_title(titles[2], loc="left")

    for ax in (ax_a, ax_b, ax_c):
        ax.axhline(0.0, color="#3A3A3A", lw=0.8, ls=":", zorder=1)
        ax.margins(y=0.08)
    ax_a.margins(x=0.06)
    return fig, (ax_a, ax_b, ax_c), v


def main(argv=None) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ap = argparse.ArgumentParser()
    ap.add_argument("reading")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    plt.rcParams.update({"font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9, "legend.fontsize": 8,
                         "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.spines.top": False,
                         "axes.spines.right": False, "savefig.dpi": 400, "savefig.bbox": "tight"})
    fig, axes, _ = draw(json.loads(open(a.reading).read()))
    for ax, letter in zip(axes, "abc"):
        ax.text(-0.04, 1.03, letter, transform=ax.transAxes, fontsize=10, fontweight="bold", ha="right", va="bottom")
    fig.savefig(a.out)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
