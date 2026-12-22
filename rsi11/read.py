"""The readings of a run, by the rules of ``rsi11/PLAN.md``: ``python -m rsi11.read DIR`` (DIR: what the jobs of a run left behind)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from rsi7 import stats

PURSES = (1e4, 1e5, 1e6)
RATES, OTHERS = ("biology",), ("physics", "dynamics")
EARLIER = 22                                 # deciding tests of the protocols RSI-7 to RSI-10 (rsi10/PLAN.md counts them)
RESAMPLES = 200_000


class Run:
    def __init__(self, where: Path):
        self.lives = {}
        for f in sorted(where.rglob("seed_*/*.json")):
            if f.name != "laws.json":
                d = json.loads(f.read_text())
                self.lives[(d["seed"], d["arm"])] = d
        self.seeds = sorted({s for s, _ in self.lives})
        self.arms = [a for a in ("self", "once", "tongue", "way", "hand", "ready") if (self.seeds[0], a) in self.lives]
        self.laws = {f.parent.name: json.loads(f.read_text()) for f in where.rglob("seed_*/laws.json")}
        born = list(where.rglob("birth.json"))
        self.birth = json.loads(born[0].read_text()) if born else None
        out = list(where.rglob("outside.json"))
        self.outside = json.loads(out[0].read_text()) if out else None

    def units(self, seed, arm, fields, day=-1) -> dict:
        """law -> the units at which it was found (infinity: not)."""
        exam, laws = self.lives[(seed, arm)]["days"][day]["exam"], self.laws[f"seed_{seed}"]
        return {k: float("inf") if u is None else u for f in fields for k, u in zip(laws[f], exam[f]["units"])}

    def born(self, fields) -> dict:
        return {k: float("inf") if u is None else u for f in fields for k, u in zip(self.birth["laws"][f], self.birth["exam"][f]["units"])}


def compare(first: list, second: list, purse: float = 1e6) -> dict:
    """``first`` and ``second``: one dictionary a life. Over laws: a law's advantage is averaged over the lives; over lives: a life's over the laws."""
    laws = sorted(set.intersection(*(set(d) for d in first + second)))
    D = np.array([[(a[k] <= purse) - (b[k] <= purse) for k in laws] for a, b in zip(first, second)], dtype=float) * 100
    items = stats.sign_flip({"laws": D.mean(0)}, resamples=RESAMPLES)
    return {"advantage": round(float(D.mean()), 2), "first": round(float(np.mean([[a[k] <= purse for k in laws] for a in first]) * 100), 2),
            "second": round(float(np.mean([[b[k] <= purse for k in laws] for b in second]) * 100), 2), "laws": len(laws), "p_laws": items["p"],
            "p_lives": stats.sign_flip_exact(D.mean(1))["p"], "lives_in_favour": int((D.mean(1) > 0).sum()), "by_life": D.mean(1).round(2).tolist()}


def multiplier(grown: dict, born: dict, at: float = 1e5) -> dict:
    """How many times the units a law the mind of birth needs to find as many laws as the grown mind with ``at`` units."""
    n = sum(u <= at for u in grown.values())
    u = np.sort([v for v in born.values() if np.isfinite(v)])
    return {"found": int(n), "times": round(float(u[n - 1] / at), 1) if n <= len(u) else None, "born_at_most": int(len(u))}


def cpu(run: Run, arm: str, fields) -> float:
    return float(np.mean([sum(run.lives[(s, arm)]["days"][-1]["exam"][f]["cpu"] for f in fields) for s in run.seeds]))


def reading(run: Run) -> dict:
    S = run.seeds
    of = lambda arm, fields, day=-1: [run.units(s, arm, fields, day) for s in S]
    born = lambda fields: [run.born(fields)] * len(S)
    out = {"seeds": S, "tests": {}, "tables": {}}
    first = {"A1": (of("self", RATES), born(RATES)), "A2": (of("self", OTHERS), born(OTHERS)), "B1": (of("self", RATES), of("once", RATES))}
    second = {"B2": (of("self", RATES), of("tongue", RATES)), "B3": (of("self", RATES), of("way", RATES)), "B4": (of("self", OTHERS), of("once", OTHERS)),
              "C1": (of("self", RATES), of("hand", RATES)), "C2": (of("self", RATES), of("ready", RATES))}
    for family, tests, before in (("deciding", first, EARLIER), ("second", second, 0)):
        rows = {k: compare(*v) for k, v in tests.items()}
        order = sorted(rows, key=lambda k: rows[k]["p_laws"])
        level = 0.0
        for i, k in enumerate(order):                            # Holm, with every earlier test counted as if it stood before these
            level = max(level, min(1.0, (before + len(order) - i) * rows[k]["p_laws"]))
            rows[k]["p_laws_corrected"] = level
        for k, r in rows.items():
            r["holds"] = bool(r["advantage"] > 0 and r["p_laws_corrected"] <= 0.05 and r["p_lives"] <= 0.05)
            r["family"] = family
        out["tests"].update(rows)
    out["multiplier"] = {f"seed {s}": multiplier(run.units(s, "self", RATES), run.born(RATES)) for s in S}
    # the course of the life
    days = [d["day"] for d in run.lives[(S[0], "self")]["days"]]
    share = lambda d, p, fields: [100 * np.mean([u <= p for u in run.units(s, "self", fields, i).values()]) for s in S for i in [d]]
    out["tables"]["days"] = {f"day {day}": {"rates": [round(float(np.mean(share(i, p, RATES))), 2) for p in PURSES], "others": [round(float(np.mean(share(i, p, OTHERS))), 2) for p in PURSES],
                                          "knows": round(float(np.mean([run.lives[(s, "self")]["days"][i]["known"] for s in S])), 1),
                                          "operations": round(float(np.mean([len(run.lives[(s, "self")]["days"][i]["mind"]["operations"]) for s in S])), 1)} for i, day in enumerate(days)}
    curve = np.array([[100 * np.mean([u <= 1e6 for u in run.units(s, "self", RATES, i).values()]) for i in range(len(days))] for s in S])
    half = len(days) // 2
    out["take_off"] = {"gain of the first half": round(float((curve[:, half] - curve[:, 0]).mean()), 2), "gain of the second half": round(float((curve[:, -1] - curve[:, half]).mean()), 2),
                       "p_lives": stats.sign_flip_exact((curve[:, -1] - curve[:, half]) - (curve[:, half] - curve[:, 0]))["p"]}
    out["take_off"]["holds"] = bool(out["take_off"]["gain of the second half"] >= out["take_off"]["gain of the first half"] and out["take_off"]["p_lives"] <= 0.05)
    # every arm in every field
    fields = {"rates": RATES, "others": OTHERS, "made up": ("formulas",)}
    for name, f in fields.items():
        row = {a: [round(100 * float(np.mean([u <= p for d in of(a, f) for u in d.values()])), 2) for p in PURSES] for a in run.arms}
        if run.birth:
            row["birth"] = [round(100 * float(np.mean([u <= p for u in run.born(f).values()])), 2) for p in (*PURSES, 1e7) if p <= run.birth["plan"]["birth"]]
        out["tables"][name] = row
    out["cpu_of_the_exam"] = {a: round(cpu(run, a, RATES + OTHERS), 1) for a in run.arms}
    out["cpu_of_the_life"] = {a: round(float(np.mean([run.lives[(s, a)]["cpu_of_the_life"] for s in S])), 1) for a in run.arms}
    out["units_of_the_life"] = {a: float(np.mean([sum(d["laws"] + d["ways"] for d in run.lives[(s, a)]["days"]) for s in S])) for a in run.arms}
    out["wrong"] = {a: int(sum(run.lives[(s, a)]["days"][-1]["exam"][f]["wrong"] for s in S for f in run.lives[(s, a)]["days"][-1]["exam"])) for a in run.arms}
    if run.outside:
        rows = {}
        for r in run.outside["laws"]:
            c = r["law"].split("/")[0]
            t = rows.setdefault(c, {"laws": 0, "right": 0, "r2 above 0.999": 0, "cpu": 0.0, "keys": []})
            t["laws"] += 1; t["right"] += r["right"]; t["r2 above 0.999"] += r["one_minus_r2"] is not None and r["one_minus_r2"] < 1e-3; t["cpu"] += r["cpu"]; t["keys"].append(r["law"])
        for c, t in rows.items():
            keys = t.pop("keys")
            t["cpu"] = round(t["cpu"] / t["laws"], 2)
            t["self finds of the same"] = round(float(np.mean([sum(run.units(s, "self", (c,)).get(k, float("inf")) <= 1e6 for k in keys) for s in S])), 1)
        out["outside"] = rows
    return out


if __name__ == "__main__":
    print(json.dumps(reading(Run(Path(sys.argv[1]))), indent=1))
