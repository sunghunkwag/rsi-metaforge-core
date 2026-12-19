"""The reading of S2 (``rsi7/PLAN_S2.md``), from its records and the first protocol's reading.

    python -m rsi7.experiments.reading_s2 --root DIR --first reading.json --seeds 7 8 9 10 11 12 --out reading_s2.json

``DIR`` holds ``loops_blank/`` (records of ``run_loops --elite 4``, arms ``rec`` and ``fix_init``),
``panel_*.json`` (parts of ``heldout`` with the rules ``b<seed>_start``, ``b<seed>_rec``,
``b<seed>_fix`` and the hand-written rules) and ``improver_blank.json`` (``improver_test --elite 4``
with the improvers ``start<seed>``, ``final<seed>`` and ``hand:sepcma``).

The family that decides the hypothesis for the blank start holds four item-level tests: R1 and R2
of the first protocol (read from its ``reading.json``) and R1' and R2' of this one.
"""
from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path

import numpy as np

from ..stats import holm
from . import read as RD
from .reading import _improver_reading, _panel_reading


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--first", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    root = Path(a.root)
    panel = RD.load(*sorted(glob.glob(str(root / "panel_*.json"))))
    imp = json.loads((root / "improver_blank.json").read_text())["rows"]
    first = json.loads(Path(a.first).read_text())["starts"]["blank"]["readings"]
    loops = {arm: {s: json.loads((root / "loops_blank" / f"loop_{arm}_seed{s}.json").read_text()) for s in a.seeds}
             for arm in ("rec", "fix_init")}

    fin = {s: f"final{s}" for s in a.seeds}
    R = {"R1'": _panel_reading(panel, [(f"b{s}_rec", f"b{s}_start") for s in a.seeds]),
         "R2'": _improver_reading(imp, fin, {s: f"start{s}" for s in a.seeds}, a.seeds),
         "R3'": _panel_reading(panel, [(f"b{s}_rec", f"b{s}_fix") for s in a.seeds]),
         "R1b'": _panel_reading(panel, [(f"b{s}_rec", "hand:sepcma") for s in a.seeds]),
         "R2b'": _improver_reading(imp, fin, {s: "hand:sepcma" for s in a.seeds}, a.seeds)}

    def decide(keys, extra):
        adj = holm({**{k: R[k]["p_items"] for k in keys}, **extra})
        for k in keys:
            r = R[k]
            r["p_items_holm"] = adj[k]["holm"]
            r["holds"] = bool(r["advantage"] > 0 and adj[k]["holm"] <= 0.05 and r["loops"]["p"] <= 0.05
                              and r["loops"]["mean"] > 0)
        return {k: adj[k]["holm"] for k in extra}

    first_adj = decide(["R1'", "R2'"], {"R1": first["R1"]["p_items"], "R2": first["R2"]["p_items"]})
    decide(["R3'", "R1b'", "R2b'"], {})

    course = {}
    for arm in loops:
        recs = [loops[arm][s]["records"] for s in a.seeds]
        course[arm] = {"train": np.mean([[r["monitor"]["train"] for r in rr] for rr in recs], axis=0).tolist(),
                       "dev": np.mean([[r["monitor"]["dev"] for r in rr] for rr in recs], axis=0).tolist(),
                       "per_loop_train": [[r["monitor"]["train"] for r in rr] for rr in recs],
                       "adopted": [int(sum(r["adopted"] for r in rr)) for rr in recs],
                       "adopted_from_elite": [int(sum(1 for r in rr if r["adopted"] and r.get("recommended", 0) > 0)) for rr in recs],
                       "left_start": int(sum(1 for rr in recs if any(r["adopted"] for r in rr))),
                       "cpu": [float(loops[arm][s]["cpu"]) for s in a.seeds]}
    out = {"seeds": a.seeds, "readings": R, "first_protocol_holm": first_adj, "course": course,
           "hypothesis_holds": bool(R["R1'"]["holds"] and R["R2'"]["holds"]),
           "monitor_hand": loops["rec"][a.seeds[0]]["monitor_hand"],
           "panel_table": RD.table(panel), "panel_cpu": panel["cpu"]}
    for k, r in R.items():
        print(f"{k:5s} advantage {r['advantage']:+.4f}  items p {r['p_items']:.4f} (Holm {r['p_items_holm']:.4f}, n {r['n_items']})  "
              f"loops {r['loops']['positive']}+/{r['loops']['negative']}- p {r['loops']['p']:.4f}  holds {r['holds']}")
    for arm, c in course.items():
        print(f"{arm:9s} left the start: {c['left_start']} of {len(a.seeds)}; adopted {c['adopted']}, of them from the elite {c['adopted_from_elite']}")
    print("first protocol's R1, R2 in the family of four (Holm):", {k: round(v, 4) for k, v in first_adj.items()})
    print("hypothesis for the blank start, second protocol (R1' and R2'):", out["hypothesis_holds"])
    Path(a.out).write_text(json.dumps(out, indent=1))
    print("wrote", a.out)


if __name__ == "__main__":
    main()
