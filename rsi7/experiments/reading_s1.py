"""The reading of S1 (``rsi7/PLAN_S1.md``) from its records.

    python -m rsi7.experiments.reading_s1 --panel DIR/panel_*.json --loops DIR --seeds 1 2 3 4 5 6 --out reading_s1.json

On the panel the rules are named ``base<seed>`` and ``ext<seed>`` (after their six generations),
``carry<seed>`` (the rule carried into the extended frame, before any search) and ``src<seed>`` (the
rule it came from: the registered test's designed-start ``rec`` rule after generation 8).
"""
from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path

from ..stats import holm
from . import read as RD
from .reading import _panel_reading


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--panel", nargs="+", required=True)
    ap.add_argument("--loops", required=True, help="folder of the records of continue_loops")
    ap.add_argument("--seeds", type=int, nargs="+", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    course = {}
    for arm in ("base", "ext"):
        recs = [json.loads((Path(a.loops) / f"loop_{arm}_seed{100 + s}.json").read_text()) for s in a.seeds]
        course[arm] = {"train": [[r["monitor"]["train"] for r in rec["records"]] for rec in recs],
                       "dev": [[r["monitor"]["dev"] for r in rec["records"]] for rec in recs],
                       "adopted": [int(sum(r["adopted"] for r in rec["records"])) for rec in recs],
                       "cpu": [float(rec["cpu"]) for rec in recs]}
    paths = sorted(p for pat in a.panel for p in glob.glob(pat))
    panel = RD.load(*paths)
    R = {
        "S1a": _panel_reading(panel, [(f"ext{s}", f"base{s}") for s in a.seeds]),
        "S1b": _panel_reading(panel, [(f"ext{s}", "hand:sepcma") for s in a.seeds]),
        "carry_over": _panel_reading(panel, [(f"carry{s}", f"src{s}") for s in a.seeds]),
        "base_vs_source": _panel_reading(panel, [(f"base{s}", f"src{s}") for s in a.seeds]),
        "base_vs_sepcma": _panel_reading(panel, [(f"base{s}", "hand:sepcma") for s in a.seeds]),
    }
    adj = holm({k: R[k]["p_items"] for k in ("S1a", "S1b")})
    for k in ("S1a", "S1b"):
        r = R[k]
        r["p_items_holm"] = adj[k]["holm"]
        r["holds"] = bool(r["advantage"] > 0 and adj[k]["holm"] <= 0.05 and r["loops"]["p"] <= 0.05 and r["loops"]["mean"] > 0)
    for k, r in R.items():
        print(f"{k:15s} advantage {r['advantage']:+.4f}  items p {r['p_items']:.4f}"
              + (f" (Holm {r['p_items_holm']:.4f})" if "p_items_holm" in r else "")
              + f"  loops {r['loops']['positive']}+/{r['loops']['negative']}- p {r['loops']['p']:.4f}"
              + (f"  holds {r['holds']}" if "holds" in r else "")
              + "  | " + " ".join(f"{kind} {v:+.3f}" for kind, v in r["by_kind"].items()))
    for k in ("S1a",):
        print("S1a by group: " + " ".join(f"{g} {v:+.3f}" for g, v in R[k]["by_group"].items()))
    for arm, c in course.items():
        print(f"{arm:5s} monitor after the last generation, loop by loop: " + " ".join(f"{row[-1]:+.3f}" for row in c["train"])
              + f"  adopted {c['adopted']}  cpu {sum(c['cpu']) / len(c['cpu']):.0f} s a loop")
    Path(a.out).write_text(json.dumps({"seeds": a.seeds, "readings": R, "course": course, "panel_table": RD.table(panel),
                                       "panel_cpu": panel["cpu"]}, indent=1))
    print("wrote", a.out)


if __name__ == "__main__":
    main()
