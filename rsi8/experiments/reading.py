"""The registered reading of RSI-8 (``rsi8/PLAN.md``), from the records of its runs.

    python -m rsi8.experiments.reading --root DIR --seeds 1 2 3 4 5 6 --generations 6 --early 2 --out reading.json

``DIR`` holds ``loops/`` (records of ``run_loops``), ``swap_l1_*.json`` and ``.npz``,
``swap_l2_*.json`` and ``.npz`` (``swap``, run in parts on the same episodes), ``full_*.json``
(RSI-7's ``improver_test`` on RSI-8's improvers) and ``panel_*.json`` (RSI-7's ``heldout`` on the
solvers those improvers handed on).

Names: ``m0`` the starting improver, ``hand:sepcma`` separable CMA-ES, ``rec<seed>``, ``tern<seed>``,
``fix<seed>``, ``hnd<seed>`` the improver a loop of that arm holds after its last generation,
``rec<seed>g<k>`` the recursive arm's after generation k; ``p_<name>`` the solver an improver handed on.

An advantage is positive when the first-named improver's products are better. Every reading has an
item-level sign-flip test and the exact sign-flip test over the six loops. Items: at level 1 the
episodes, averaged over the loops; at level 2 the cells of artifact and seed (one search by every
searcher a cell: the search is what is replicated, not the episodes its product is scored on),
averaged over the loops; in the full-size test and on the panel the items of RSI-7's own readings.

The family that decides the claim holds A1 and B1 and, by rule 2 of section 14 of
``rsi6/RESEARCH_PLAN.md``, the seven item-level tests of the hypothesis in the protocols that came
before this one in the sequence (RSI-7's first protocol with both starts, S1 and S2), read from
their committed readings.
"""
from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path

import numpy as np

from rsi7.experiments import read as RD
from rsi7.experiments.reading import _improver_reading, _panel_reading
from rsi7.stats import holm, sign_flip, sign_flip_exact


class Merged(dict):
    """The arrays of several ``.npz`` files; an array present in two of them must be the same."""

    def __init__(self, paths):
        super().__init__()
        assert paths, "no files"
        for path in paths:
            with np.load(path) as z:
                for k in z.files:
                    if k in self:
                        assert np.array_equal(self[k], z[k]), k
                    self[k] = z[k]
        self.files = list(self)


def rows_of(paths, key: str = "rows") -> list:
    return [r for path in paths for r in json.loads(Path(path).read_text())[key]]


REPO = Path(__file__).resolve().parents[2]


def earlier_comparisons() -> dict:
    """The item-level tests of the hypothesis in the protocols before this one (their p-values as registered)."""
    first = json.loads((REPO / "rsi7/results/registered/reading.json").read_text())["starts"]
    s1 = json.loads((REPO / "rsi7/results/s1/reading_s1.json").read_text())["readings"]
    s2 = json.loads((REPO / "rsi7/results/s2/reading_s2.json").read_text())["readings"]
    return {"RSI-7 designed start R1": first["designed"]["readings"]["R1"]["p_items"],
            "RSI-7 designed start R2": first["designed"]["readings"]["R2"]["p_items"],
            "RSI-7 blank start R1": first["blank"]["readings"]["R1"]["p_items"],
            "RSI-7 blank start R2": first["blank"]["readings"]["R2"]["p_items"],
            "RSI-7 S1a": s1["S1a"]["p_items"], "RSI-7 S2 R1'": s2["R1'"]["p_items"], "RSI-7 S2 R2'": s2["R2'"]["p_items"]}


def from_pairs(P: np.ndarray) -> dict:
    """``P[loop, item]``: the first improver's product against the second's (negative: first better).
    The item-level test is exact when there are at most 20 items."""
    by_loop, items = -P.mean(axis=1), -P.mean(axis=0)
    t = sign_flip_exact(items) if items.shape[0] <= 20 else sign_flip({"all": items})
    ex = sign_flip_exact(by_loop)
    return {"advantage": float(by_loop.mean()), "p_items": t["p"], "n_items": int(items.shape[0]),
            "loops": {"n": int(by_loop.shape[0]), "positive": int((by_loop > 0).sum()), "negative": int((by_loop < 0).sum()),
                      "p": ex["p"], "mean": float(by_loop.mean()), "per_loop": by_loop.tolist()}}


def l1_pairs(z, a: str, b: str) -> np.ndarray:
    return np.tanh((z["scores." + a] - z["scores." + b]) / z["scale"]).mean(axis=1)


def l2_pairs(z, cells, a: str, b: str) -> np.ndarray:
    """One value a cell: the mean over the cell's scoring episodes."""
    return np.array([np.tanh((z[f"scores.{c}.{a}"] - z[f"scores.{c}.{b}"]) / z[f"scale.{c}"]).mean() for c in cells])


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--seeds", type=int, nargs="+", required=True)
    ap.add_argument("--generations", type=int, required=True)
    ap.add_argument("--early", type=int, default=2, help="the generation the late gain is counted from")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    root, S, G = Path(a.root), a.seeds, a.generations
    R = {}

    # ---- A: level-1 swap on the sealed families, at the size the improvers were selected at
    z = Merged(sorted(glob.glob(str(root / "swap_l1_*.npz"))))
    def A(x, y):
        return from_pairs(np.array([l1_pairs(z, x(s), y(s)) for s in S]))
    R["A1"] = A(lambda s: f"rec{s}", lambda s: "m0")
    R["A1b"] = A(lambda s: f"rec{s}", lambda s: "hand:sepcma")
    R["A3"] = A(lambda s: f"rec{s}", lambda s: f"fix{s}")
    R["A4"] = A(lambda s: f"rec{s}", lambda s: f"hnd{s}")
    R["A_tern"] = A(lambda s: f"tern{s}", lambda s: "m0")
    R["A_tern_rec"] = A(lambda s: f"tern{s}", lambda s: f"rec{s}")
    R["A_fix"] = A(lambda s: f"fix{s}", lambda s: "m0")
    R["A_hnd"] = A(lambda s: f"hnd{s}", lambda s: "m0")
    R["A_m0_sepcma"] = from_pairs(l1_pairs(z, "m0", "hand:sepcma")[None, :])
    R["A_early"] = A(lambda s: f"rec{s}g{a.early}", lambda s: "m0")
    R["A_late"] = A(lambda s: f"rec{s}", lambda s: f"rec{s}g{a.early}")
    mids = [g for g in range(1, G) if f"scores.rec{S[0]}g{g}" in z.files]
    gens = [0] + mids + [G]
    by_gen = {0: [0.0] * len(S), G: R["A1"]["loops"]["per_loop"]}
    for g in mids:
        by_gen[g] = [float(-l1_pairs(z, f"rec{s}g{g}", "m0").mean()) for s in S]
    course_l1 = {"generations": gens, "advantage_over_m0": {str(g): float(np.mean(by_gen[g])) for g in gens},
                 "per_loop": {str(g): by_gen[g] for g in gens}}

    # ---- B: level-2 swap: the same improver artifacts, the same budget, different searchers
    zb = Merged(sorted(glob.glob(str(root / "swap_l2_*.npz"))))
    rows = rows_of(sorted(glob.glob(str(root / "swap_l2_*.json"))))
    cells = sorted({f"{r['artifact']}.{r['seed']}" for r in rows})
    def B(x, y):
        return from_pairs(np.array([l2_pairs(zb, cells, x(s), y(s)) for s in S]))
    R["B1"] = B(lambda s: f"rec{s}", lambda s: "m0")
    R["B1b"] = B(lambda s: f"rec{s}", lambda s: "hand:sepcma")
    R["B_m0_sepcma"] = from_pairs(l2_pairs(zb, cells, "m0", "hand:sepcma")[None, :])
    gain = {name: float(-np.mean([l2_pairs(zb, cells, n, "artifact").mean() for n in names]))
            for name, names in (("m0", ["m0"]), ("hand:sepcma", ["hand:sepcma"]), ("rec", [f"rec{s}" for s in S]))}
    by_art = {}
    for art in sorted({r["artifact"] for r in rows}):
        cs = [c for c in cells if c.startswith(art + ".")]
        by_art[art] = {"rec_vs_m0": float(-np.mean([l2_pairs(zb, cs, f"rec{s}", "m0").mean() for s in S])),
                       "rec_vs_sepcma": float(-np.mean([l2_pairs(zb, cs, f"rec{s}", "hand:sepcma").mean() for s in S]))}
    R["B1"]["by_artifact"] = by_art
    R["B1"]["gain_over_the_artifact"] = gain

    # ---- C: RSI-7's improver test (full size, its artifacts and seeds) on RSI-8's improvers
    full = rows_of(sorted(glob.glob(str(root / "full_*.json"))))
    R["C1"] = _improver_reading(full, {s: f"rec{s}" for s in S}, {s: "m0" for s in S}, S)
    R["C1b"] = _improver_reading(full, {s: f"rec{s}" for s in S}, {s: "hand:sepcma" for s in S}, S)
    R["C_tern"] = _improver_reading(full, {s: f"tern{s}" for s in S}, {s: "m0" for s in S}, S)

    # ---- D: the solvers handed on in C (designed artifact, test seed 1), on new instances of the sealed panel
    panel = RD.load(*sorted(glob.glob(str(root / "panel_*.json"))))
    R["D1"] = _panel_reading(panel, [(f"p_rec{s}", "p_m0") for s in S])
    R["D1b"] = _panel_reading(panel, [(f"p_rec{s}", "p_sepcma") for s in S])
    R["D_tern"] = _panel_reading(panel, [(f"p_tern{s}", "p_m0") for s in S])

    def decide(keys, extra=None):
        adj = holm({**{k: R[k]["p_items"] for k in keys}, **(extra or {})})
        for k in keys:
            r = R[k]
            r["p_items_holm"] = adj[k]["holm"]
            r["holds"] = bool(r["advantage"] > 0 and adj[k]["holm"] <= 0.05 and r["loops"]["p"] <= 0.05 and r["loops"]["mean"] > 0)
        return {k: adj[k]["holm"] for k in (extra or {})}
    pair = holm({k: R[k]["p_items"] for k in ("A1", "B1")})
    earlier = earlier_comparisons()
    earlier_adj = decide(["A1", "B1"], earlier)
    for k in ("A1", "B1"):
        R[k]["p_items_holm_of_the_two_alone"] = pair[k]["holm"]
    decide(["A1b", "A3", "A4", "A_late", "A_tern", "A_tern_rec", "B1b", "C1", "C1b", "C_tern", "D1", "D1b", "D_tern"])

    course = {}
    for arm in ("rec", "tern", "fix_init", "hand-sepcma"):
        recs = [json.loads((root / "loops" / f"loop_{arm}_seed{s}.json").read_text()) for s in S]
        course[arm] = {"train": np.mean([[r["monitor0"]["train"]] + [x["monitor"]["train"] for x in r["records"]] for r in recs], axis=0).tolist(),
                       "dev": np.mean([[r["monitor0"]["dev"]] + [x["monitor"]["dev"] for x in r["records"]] for r in recs], axis=0).tolist(),
                       "adopted": [int(sum(x["adopted"] for x in r["records"])) for r in recs],
                       "adopted_at": [[x["generation"] for x in r["records"] if x["adopted"]] for r in recs],
                       "gate_mean": [[x["mean"] for x in r["records"]] for r in recs],
                       "cpu": [float(r["cpu"]) for r in recs],
                       "connections": [r["records"][-1]["connections"] for r in recs]}
    out = {"seeds": S, "generations": G, "readings": R, "course": course, "course_level1": course_l1,
           "earlier_comparisons": {k: {"p_items": earlier[k], "holm_in_the_family_of_nine": earlier_adj[k]} for k in earlier},
           "hypothesis_holds": bool(R["A1"]["holds"] and R["B1"]["holds"]),
           "cpu": {"swap_l1": {k: v for path in sorted(glob.glob(str(root / "swap_l1_*.json")))
                               for k, v in json.loads(Path(path).read_text())["cpu"].items()},
                   "swap_l2": {n: float(np.mean([r["cpu"] for r in rows if r["searcher"] == n])) for n in sorted({r["searcher"] for r in rows})},
                   "full": {n: float(np.mean([r["cpu"] for r in full if r["improver"] == n])) for n in sorted({r["improver"] for r in full})},
                   "panel": panel["cpu"]}}
    # rule 3 of section 14: CPU of the two sides of every comparison, on the same machine in the same run
    c1, c2, cf, cp = out["cpu"]["swap_l1"], out["cpu"]["swap_l2"], out["cpu"]["full"], out["cpu"]["panel"]
    rec_n, tern_n = [f"rec{s}" for s in S], [f"tern{s}" for s in S]
    sides = {"A1": (c1, rec_n, ["m0"]), "A1b": (c1, rec_n, ["hand:sepcma"]), "A3": (c1, rec_n, [f"fix{s}" for s in S]),
             "A4": (c1, rec_n, [f"hnd{s}" for s in S]), "A_late": (c1, rec_n, [f"rec{s}g{a.early}" for s in S]),
             "A_tern": (c1, tern_n, ["m0"]), "A_tern_rec": (c1, tern_n, rec_n),
             "B1": (c2, rec_n, ["m0"]), "B1b": (c2, rec_n, ["hand:sepcma"]),
             "C1": (cf, rec_n, ["m0"]), "C1b": (cf, rec_n, ["hand:sepcma"]), "C_tern": (cf, tern_n, ["m0"]),
             "D1": (cp, [f"p_rec{s}" for s in S], ["p_m0"]), "D1b": (cp, [f"p_rec{s}" for s in S], ["p_sepcma"]),
             "D_tern": (cp, [f"p_tern{s}" for s in S], ["p_m0"])}
    for k, (table, x, y) in sides.items():
        ratio = float(np.mean([table[n] for n in x]) / np.mean([table[n] for n in y]))
        R[k]["cpu_ratio"] = ratio
        R[k]["compute"] = "matched in CPU" if 1 / 1.15 <= ratio <= 1.15 else "matched in units only"
        if R[k]["compute"] != "matched in CPU":
            R[k]["holds"] = False
    out["hypothesis_holds"] = bool(R["A1"]["holds"] and R["B1"]["holds"])
    out["loop_cpu_ratio"] = {arm: float(np.mean(course["rec"]["cpu"]) / np.mean(course[arm]["cpu"])) for arm in course}

    for k, r in R.items():
        if "p_items" in r:
            holm_p = f" (Holm {r['p_items_holm']:.4f})" if "p_items_holm" in r else ""
            print(f"{k:11s} advantage {r['advantage']:+.4f}  items p {r['p_items']:.4f}{holm_p} n {r['n_items']}  "
                  f"loops {r['loops']['positive']}+/{r['loops']['negative']}- p {r['loops']['p']:.4f}  holds {r.get('holds', '-')}"
                  + (f"  cpu x{r['cpu_ratio']:.2f}" if "cpu_ratio" in r else ""))
    print("level 1, the recursive arm's advantage over m0 by generation:", {g: round(v, 4) for g, v in course_l1["advantage_over_m0"].items()})
    print("level 2, mean gain over the artifact by searcher:", {k: round(v, 4) for k, v in R["B1"]["gain_over_the_artifact"].items()},
          " by artifact:", {k: {x: round(y, 4) for x, y in v.items()} for k, v in R["B1"]["by_artifact"].items()})
    for arm, c in course.items():
        print(f"{arm:11s} monitor (train) by generation: " + " ".join(f"{v:+.3f}" for v in c["train"]) + f"  adopted at {c['adopted_at']}")
    print("A1, B1 in the family of nine with the earlier protocols' comparisons (Holm):", {k: round(R[k]["p_items_holm"], 4) for k in ("A1", "B1")},
          "; of the two alone:", {k: round(R[k]["p_items_holm_of_the_two_alone"], 4) for k in ("A1", "B1")})
    print("the claim (A1 and B1):", out["hypothesis_holds"])
    Path(a.out).write_text(json.dumps(out, indent=1))
    print("wrote", a.out)


if __name__ == "__main__":
    main()
