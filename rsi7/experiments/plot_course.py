"""The course of loops as one figure: the monitor's train-family score after every generation, by
arm, one panel per set of loops.

    python -m rsi7.experiments.plot_course --out course.png \
        --panel "From a designed rule" DIR/loops_designed 1 2 3 4 5 6 \
        --panel "From blank rules" DIR/loops_blank 1 2 3 4 5 6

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
    ("rec", "rec: the rule that is being improved does the searching", "#0072B2", "-", "o"),
    ("fix_init", "fix_init: the starting rule does the searching and is never replaced", "#7A7A7A", "--", "s"),
    ("hand-sepcma", "hand: separable CMA-ES (hand-written) does the searching", "#A6761D", "-.", "^"),
)


def course(folder: Path, seeds) -> dict:
    """arm -> array [loop, generation 0..G] of the monitor's mean train-family score, for the arms
    whose records the folder holds."""
    train = monitors()["train"]
    out = {}
    for name, *_ in ARMS:
        rows = []
        for s in seeds:
            path = Path(folder) / f"loop_{name}_seed{s}.json"
            if not path.exists():
                break
            rec = json.loads(path.read_text())
            g0 = float(E.scores(E.Rule.learned(np.array(rec["theta0"])), train).mean())
            rows.append([g0] + [r["monitor"]["train"] for r in rec["records"]])
        if len(rows) == len(seeds):
            out[name] = np.array(rows)
    return out


def draw(panels: list, reference: float, figsize=(7.2, 3.5)):
    """panels: dicts with ``title``, ``folder`` and ``seeds``. reference: the score of separable
    CMA-ES itself on the same monitor problems (drawn as a dotted line)."""
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, len(panels), figsize=figsize, sharey=True, gridspec_kw={"wspace": 0.06})
    axes = np.atleast_1d(axes)
    data, handles = [], {}
    for ax, panel in zip(axes, panels):
        c = course(panel["folder"], panel["seeds"])
        data.append(c)
        x = np.arange(next(iter(c.values())).shape[1])
        for name, label, color, dash, marker in ARMS:
            if name not in c:
                continue
            for row in c[name]:
                ax.plot(x, row, color=color, lw=0.6, alpha=0.35, zorder=2)
            (h,) = ax.plot(x, c[name].mean(axis=0), color=color, lw=1.8 if name == "rec" else 1.3, ls=dash, marker=marker,
                           ms=4.0, label=label, zorder=4 if name == "rec" else 3)
            handles.setdefault(label, h)
        ax.axhline(reference, color="#3A3A3A", lw=0.8, ls=":", zorder=1)
        ax.set_title(panel["title"], loc="left")
        ax.set_xlabel("Generation")
        ax.set_xticks(x)
        ax.margins(x=0.04, y=0.05)
    axes[0].set_ylabel("Score on monitor problems\n(log10 of the remaining gap)")
    fig.legend(list(handles.values()), list(handles), loc="upper left", bbox_to_anchor=(0.06, 0.0), frameon=False,
               handlelength=2.6, ncol=1)
    return fig, axes, data


def main(argv=None) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ap = argparse.ArgumentParser()
    ap.add_argument("--panel", nargs="+", action="append", required=True, metavar="TITLE FOLDER SEED...")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    plt.rcParams.update({"font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9, "legend.fontsize": 8,
                         "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.spines.top": False,
                         "axes.spines.right": False, "savefig.dpi": 400, "savefig.bbox": "tight"})
    panels = [{"title": p[0], "folder": Path(p[1]), "seeds": [int(s) for s in p[2:]]} for p in a.panel]
    first = json.loads(next(Path(panels[0]["folder"]).glob("loop_rec_seed*.json")).read_text())
    fig, _, _ = draw(panels, first["monitor_hand"]["sepcma"]["train"])
    fig.savefig(a.out)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
