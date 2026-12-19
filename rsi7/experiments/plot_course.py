"""The course of the registered loops as one figure: the monitor's train-family score after every
generation, by arm, from the designed start and from blank rules.

    python -m rsi7.experiments.plot_course --root DIR --seeds 1 2 3 4 5 6 --out course.png

Plain matplotlib. ``draw`` returns the figure, so that a caller can style and check it.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from .. import engine as E
from .run_loops import monitors

ARMS = (
    ("rec", "rec", "the current rule searches (rec)", "#0072B2", "-", "o"),
    ("fix_init", "fix_init", "the starting rule searches, never replaced (fix_init)", "#7A7A7A", "--", "s"),
    ("hand-sepcma", "hand", "separable CMA-ES searches (hand-written)", "#A6761D", "-.", "^"),
)


def course(root: Path, start: str, seeds) -> dict:
    """arm -> array [loop, generation 0..G] of the monitor's mean train-family score."""
    train = monitors()["train"]
    out = {}
    for name, key, *_ in ARMS:
        rows = []
        for s in seeds:
            rec = json.loads((root / f"loops_{start}" / f"loop_{name}_seed{s}.json").read_text())
            g0 = float(E.scores(E.Rule.learned(np.array(rec["theta0"])), train).mean())
            rows.append([g0] + [r["monitor"]["train"] for r in rec["records"]])
        out[key] = np.array(rows)
    return out


def draw(root, seeds, titles: dict, figsize=(7.2, 3.1)):
    import matplotlib.pyplot as plt

    root = Path(root)
    fig, axes = plt.subplots(1, 2, figsize=figsize, sharey=True, gridspec_kw={"wspace": 0.06})
    ref = json.loads((root / "loops_designed" / f"loop_rec_seed{seeds[0]}.json").read_text())["monitor_hand"]["sepcma"]["train"]
    data = {}
    for ax, start in zip(axes, ("designed", "blank")):
        c = course(root, start, seeds)
        data[start] = c
        x = np.arange(next(iter(c.values())).shape[1])
        for name, key, label, color, dash, marker in ARMS:
            for row in c[key]:
                ax.plot(x, row, color=color, lw=0.6, alpha=0.35, zorder=2)
            ax.plot(x, c[key].mean(axis=0), color=color, lw=1.8 if key == "rec" else 1.3, ls=dash, marker=marker,
                    ms=4.2, label=label, zorder=4 if key == "rec" else 3)
        ax.axhline(ref, color="#3A3A3A", lw=0.8, ls=":", zorder=1)
        ax.set_title(titles[start], loc="left")
        ax.set_xlabel("Generation")
        ax.set_xticks(x)
        ax.margins(x=0.04, y=0.05)
    axes[1].annotate("separable CMA-ES itself", xy=(8, ref), xytext=(8, ref + 0.16), ha="right", va="bottom",
                     color="#3A3A3A", fontsize=plt.rcParams["legend.fontsize"])
    axes[0].set_ylabel("Score on monitor problems\n(log10 of the remaining gap)")
    axes[0].legend(loc="upper right", frameon=False, handlelength=2.6)
    return fig, axes, data


def main(argv=None) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    plt.rcParams.update({"font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9, "legend.fontsize": 8,
                         "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.spines.top": False,
                         "axes.spines.right": False, "savefig.dpi": 400, "savefig.bbox": "tight"})
    fig, _, _ = draw(a.root, a.seeds, {"designed": "From a designed rule", "blank": "From a blank rule"})
    fig.savefig(a.out)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
