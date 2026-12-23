"""Reads the outputs of a run by the rules of rsi12/PLAN.md:  python -m rsi12.read DIR  ->  DIR/reading.json and a table."""
from __future__ import annotations

import gzip
import json
import os
import sys
from pathlib import Path

import numpy as np

from rsi12 import chain as C, stats as S, world as W

EARLIER = 25                                                     # deciding tests of the protocols RSI-7 to RSI-11
ALPHA = 0.05


def load(p: Path):
    with gzip.open(p, "rt") as f:
        return json.load(f)


def right(e: dict) -> np.ndarray:
    return np.array([c == "1" for c in e["right"]])


def area(e: dict, purse: float) -> float:
    return C.area(np.where(right(e), np.array(e["units"], float), np.inf), purse)


class Run:
    def __init__(self, d: Path):
        self.d = d
        self.chain = {int(p.name.split("_")[1].split(".")[0]): load(p) for p in sorted(d.glob("chain_*.json.gz"))}
        self.seeds = sorted(self.chain)
        self.plan = self.chain[self.seeds[0]]["plan"]
        self.once = {s: load(d / f"once_{s}.json.gz") for s in self.seeds if (d / f"once_{s}.json.gz").exists()}
        self.exams = {s: load(d / f"exams_{s}.json.gz")["exams"] for s in self.seeds if (d / f"exams_{s}.json.gz").exists()}
        self.arms = {}
        for p in d.glob("arm_*.json.gz"):
            a = load(p)
            self.arms[a["seed"], a["level"], a["arm"]] = a["tries"]

    def exam(self, seed, mind, part, purse=None, seed_=99, note=""):
        for e in self.exams[seed]:
            if e["mind"] == mind and e["part"] == part and e["seed"] == seed_ and (e["note"].startswith(note) if note else not e["note"]) and (purse is None or e["purse"] == purse):
                return e
        return None

    def tries(self, seed, level, arm) -> list:
        """The tries at work: of the chain's own improver (``new``) or of another."""
        return [t for t in self.chain[seed]["levels"][level]["tries"] if t["own"]] if arm == "new" else self.arms.get((seed, level, arm), [])


def gate_one(run: Run, seed: int, g: int, first: str | None = None, seed_=99, note="") -> dict:
    """R1 at level g: the mind that improver g - 1 found, against the mind before it and against one generation with the whole budget, on two sealed parts."""
    purse, out = run.plan["purse"], {}
    first = first or str(g)
    for k, part in enumerate(run.plan["parts"][g - 1]):
        pool = "uncurated" if run.plan["pool"] == "sealed" else "curated"
        a = run.exam(seed, first, part, purse, seed_, note)
        for other in [str(g - 1)] + ([f"once{g}"] if g > 1 else []):
            b = run.exam(seed, other, part, None, 99, "matched") if not note and seed_ == 99 else None
            b = b if b is not None and b["note"] == f"matched to the time of {g}" else run.exam(seed, other, part, purse)
            m = S.mcnemar(right(a), right(b))
            models = [W.model_of(pool, int(q)) for q in panel(run.plan, part)]
            m["p by model"] = S.by_group(right(a).astype(int) - right(b).astype(int), models)["p"]
            m["time"] = [a["cpu"], b["cpu"]]
            m["purse of the second"] = b["purse"]
            m["area"] = [round(area(a, purse), 4), round(area(b, purse), 4)]
            out[f"S{k + 1} against {'the mind before' if other == str(g - 1) else 'once'}"] = m
    return out


def panel(plan, part):
    from rsi12.run import panel as f
    return f(plan, part)[1]


def beats(look: dict, parent: dict) -> bool:
    """By the gates' own rule, on the panel that the improver itself looked at: more found out by the exact paired test, and by at least 1% of the panel."""
    m = S.mcnemar(right(look), right(parent))
    return m["p"] < ALPHA and m["points"] >= 1


def gate_two(run: Run, seed: int, g: int, first: str = "new") -> dict:
    """R2 at level g: improver g, which improver g - 1 made of itself, against improver g - 1, from the same snapshot. What share of the tries beat the parent?"""
    purse, l = run.plan["purse"], run.chain[seed]["levels"][g]
    def side(arm):
        t = run.tries(seed, g, arm)
        return {"beat": sum(beats(x["look"], l["parent look"]) for x in t), "of": len(t), "judged": [round(area(x["judged"], purse), 4) for x in t], "units": t[0]["units"]} if t else None
    out = {"parent": round(area(l["parent"], purse), 4), first: side(first)}
    for other in ("old", "more", "again", "shuffled"):
        if other != first and (b := side(other)):
            a = out[first]
            out[other] = {**b, "p": S.fisher(a["beat"], a["of"], b["beat"], b["of"]), "rank": S.rank(a["judged"], b["judged"])}
    return out


def main() -> None:
    d = Path(sys.argv[1])
    run = Run(d)
    G, out = len(run.plan["units"]), {"plan": run.plan, "chains": {}}
    for s in run.seeds:
        L = run.chain[s]["levels"]
        c = {"R1": {}, "R2": {}, "cost": [l["cost"] for l in L], "wall": [l["wall"] for l in L]}
        for g in range(1, G + 1):
            if s in run.exams and run.exam(s, str(g), run.plan["parts"][g - 1][0], run.plan["purse"]):
                c["R1"][g] = gate_one(run, s, g)
            if g < G and run.tries(s, g, "old"):
                c["R2"][g] = gate_two(run, s, g)
        out["chains"][s] = c
        print(f"== chain {s}: cost by level", " ".join(f"{x:.1e}" for x in c["cost"]))
        for g in range(1, G + 1):
            r = c["R1"].get(g)
            if r:
                print(f"   R1({g})", "; ".join(f"{k}: {v['points']:+.1f} ({100 * v['first']:.1f} vs {100 * v['second']:.1f}) p {v['p']:.1e}/{v['p by model']:.1e}" for k, v in r.items()))
            r = c["R2"].get(g)
            if r:
                m = lambda v: f"{np.mean(v['judged']):.3f} {v['beat']}/{v['of']}"
                print(f"   R2({g}) parent {r['parent']:.3f}; new {m(r['new'])};", "; ".join(f"{k} {m(v)} p {v['p']:.1e} rank {v['rank']['chance']:.2f} units {v['units']:.1e}" for k, v in r.items() if k in ("old", "more", "again", "shuffled")))
    (d / "reading.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
