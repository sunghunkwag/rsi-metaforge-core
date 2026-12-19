"""The reading of a test laid out as in ``rsi7/PLAN.md``, from its records.

    python -m rsi7.experiments.reading --root DIR --seeds 1 2 3 4 5 6 --generations 8 --out reading.json

``DIR`` holds ``loops_designed/`` and ``loops_blank/`` (records of ``run_loops``), ``panel_*.json``
(parts of ``heldout``) and ``improver_designed.json`` / ``improver_blank.json`` (``improver_test``).
On the panel the rules are named ``d<seed>_rec``, ``d<seed>_fix``, ``d<seed>_hand``, ``d_start`` and
``b<seed>_rec``, ``b<seed>_fix``, ``b<seed>_hand``, ``b<seed>_start``; in the improver test
``final<seed>`` and ``start`` (designed) or ``start<seed>`` (blank).

Every reading gives the item-level sign-flip test (items averaged over loops), the per-loop means
and their exact sign-flip test, and "holds" by the plan's rule: Holm-adjusted item-level p at most
0.05 within its family, loop-level p at most 0.05, and a positive sign.
"""
from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path

import numpy as np

from .. import engine as E
from ..stats import holm, sign_flip, sign_flip_exact
from . import read as RD
from .run_loops import monitors

ARMS = {"rec": "rec", "fix": "fix_init", "hand": "hand-sepcma"}


def _panel_reading(panel: dict, pairs: list) -> dict:
    """pairs: one (a, b) per loop. Advantage of a over b."""
    advs = [RD.advantage(panel, a, b) for a, b in pairs]
    kinds = advs[0]["kinds"]
    names = sorted(set(kinds.values()))
    count = {k: sum(1 for g in kinds.values() if g == k) for k in names}
    weights = {g: 1.0 / (len(names) * count[kinds[g]]) for g in kinds}
    pooled = {g: np.mean([a["groups"][g] for a in advs], axis=0) for g in kinds}
    item = sign_flip(pooled, weights=weights)
    per_loop = [float(sum(weights[g] * a["groups"][g].mean() for g in kinds)) for a in advs]
    by_kind = {k: float(np.mean([pooled[g].mean() for g in kinds if kinds[g] == k])) for k in names}
    return {"advantage": item["mean"], "p_items": item["p"], "n_items": item["n"], "per_loop": per_loop,
            "loops": sign_flip_exact(per_loop), "by_kind": by_kind,
            "by_group": {g: float(v.mean()) for g, v in pooled.items()}}


def _monitor_reading(thetas_a: list, thetas_b: list) -> dict:
    """Rules a against rules b (one pair per loop) on the monitor's problems: the advantage of a in
    the family-scaled units, train and development families together."""
    mon = monitors()
    advs = []
    for ta, tb in zip(thetas_a, thetas_b):
        groups = {}
        for tk in mon.values():
            S = E.eval_batch(E.LEARNED, np.stack([ta, tb]), tk)
            u = -np.tanh((S[0] - S[1]) / E.task_scale(tk))
            for f in sorted(set(int(x) for x in tk.fam)):
                groups[E.FAMILY_NAMES[f]] = u[tk.fam == f]
        advs.append(groups)
    pooled = {g: np.mean([a[g] for a in advs], axis=0) for g in advs[0]}
    item = sign_flip(pooled)
    per_loop = [float(np.mean([a[g].mean() for g in a])) for a in advs]
    return {"advantage": item["mean"], "p_items": item["p"], "n_items": item["n"], "per_loop": per_loop,
            "loops": sign_flip_exact(per_loop)}


def _improver_reading(rows: list, a_of: dict, b_of: dict, seeds: list) -> dict:
    """a_of[seed], b_of[seed]: names of the two improvers of a loop. Advantage of a: how much more
    its successor gained over the artifact (the outcome is a utility, lower is better)."""
    table = {(r["improver"], r["artifact"], r["seed"]): r["utility"] for r in rows}
    arts = sorted(set(r["artifact"] for r in rows))
    tests = sorted(set(r["seed"] for r in rows))
    groups = {a: [] for a in arts}
    per_loop = []
    for s in seeds:
        d = []
        for art in arts:
            for t in tests:
                adv = table[(b_of[s], art, t)] - table[(a_of[s], art, t)]
                groups[art].append(adv)
                d.append(adv)
        per_loop.append(float(np.mean(d)))
    item = sign_flip(groups)
    return {"advantage": item["mean"], "p_items": item["p"], "n_items": item["n"], "per_loop": per_loop,
            "loops": sign_flip_exact(per_loop),
            "by_artifact": {a: float(np.mean(v)) for a, v in groups.items()},
            "mean_outcome": {"a": float(np.mean([table[(a_of[s], art, t)] for s in seeds for art in arts for t in tests])),
                             "b": float(np.mean([table[(b_of[s], art, t)] for s in seeds for art in arts for t in tests]))}}


def _decide(readings: dict, family: list) -> None:
    adj = holm({k: readings[k]["p_items"] for k in family})
    for k in family:
        r = readings[k]
        r["p_items_holm"] = adj[k]["holm"]
        r["holds"] = bool(r["advantage"] > 0 and adj[k]["holm"] <= 0.05 and r["loops"]["p"] <= 0.05
                          and r["loops"]["mean"] > 0)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", required=True)
    ap.add_argument("--generations", type=int, required=True)
    ap.add_argument("--early", type=int, default=3)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    root = Path(a.root)
    panel = RD.load(*sorted(glob.glob(str(root / "panel_*.json"))))
    out = {"seeds": a.seeds, "generations": a.generations, "starts": {}}
    for start, p in (("designed", "d"), ("blank", "b")):
        loops = {arm: {s: json.loads((root / f"loops_{start}" / f"loop_{name}_seed{s}.json").read_text())
                       for s in a.seeds} for arm, name in ARMS.items()}
        start_name = {s: ("d_start" if p == "d" else f"b{s}_start") for s in a.seeds}
        R = {}
        R["R1"] = _panel_reading(panel, [(f"{p}{s}_rec", start_name[s]) for s in a.seeds])
        imp = json.loads((root / f"improver_{start}.json").read_text())["rows"]
        fin = {s: f"final{s}" for s in a.seeds}
        st = {s: ("start" if p == "d" else f"start{s}") for s in a.seeds}
        R["R2"] = _improver_reading(imp, fin, st, a.seeds)
        R["R2b"] = _improver_reading(imp, fin, {s: "hand:sepcma" for s in a.seeds}, a.seeds)
        R["R1b"] = _panel_reading(panel, [(f"{p}{s}_rec", "hand:sepcma") for s in a.seeds])
        R["R3_panel"] = _panel_reading(panel, [(f"{p}{s}_rec", f"{p}{s}_fix") for s in a.seeds])
        R["R4_panel"] = _panel_reading(panel, [(f"{p}{s}_rec", f"{p}{s}_hand") for s in a.seeds])

        def theta(arm, s, g):
            return np.array(loops[arm][s]["records"][g - 1]["theta"])
        R["R3_early"] = _monitor_reading([theta("rec", s, a.early) for s in a.seeds], [theta("fix", s, a.early) for s in a.seeds])
        R["R4_early"] = _monitor_reading([theta("rec", s, a.early) for s in a.seeds], [theta("hand", s, a.early) for s in a.seeds])
        _decide(R, ["R1", "R2"])
        _decide(R, ["R3_panel", "R3_early", "R4_panel", "R4_early", "R1b", "R2b"])
        course = {arm: {"train": np.mean([[r["monitor"]["train"] for r in loops[arm][s]["records"]] for s in a.seeds], axis=0).tolist(),
                        "dev": np.mean([[r["monitor"]["dev"] for r in loops[arm][s]["records"]] for s in a.seeds], axis=0).tolist(),
                        "adopted": [int(sum(r["adopted"] for r in loops[arm][s]["records"])) for s in a.seeds],
                        "gate_score": np.mean([[r["gate_score"] if r["adopted"] else 0.0 for r in loops[arm][s]["records"]] for s in a.seeds], axis=0).tolist(),
                        "cpu": [float(loops[arm][s]["cpu"]) for s in a.seeds]} for arm in ARMS}
        out["starts"][start] = {"readings": R, "course": course,
                                "hypothesis_holds": bool(R["R1"]["holds"] and R["R2"]["holds"]),
                                "monitor_hand": loops["rec"][a.seeds[0]]["monitor_hand"]}
        print(f"== start: {start} ==")
        for k, r in R.items():
            print(f"{k:9s} advantage {r['advantage']:+.4f}  items p {r['p_items']:.4f} (Holm {r['p_items_holm']:.4f}, n {r['n_items']})  "
                  f"loops {r['loops']['positive']}+/{r['loops']['negative']}- p {r['loops']['p']:.4f}  holds {r['holds']}")
        print("hypothesis (R1 and R2):", out["starts"][start]["hypothesis_holds"])
    out["panel_table"] = RD.table(panel)
    out["panel_cpu"] = panel["cpu"]
    Path(a.out).write_text(json.dumps(out, indent=1))
    print("wrote", a.out)


if __name__ == "__main__":
    main()
