"""The readings of a run, by the rules of ``rsi11/PLAN.md``: ``python -m rsi11.read DIR`` (DIR: what the jobs of a run left behind)."""
from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

import numpy as np

from rsi7 import stats

PURSES = (1e4, 1e5, 1e6)
RATES, OTHERS = ("biology",), ("physics", "dynamics")
EARLIER = 22                                 # deciding tests of the protocols RSI-7 to RSI-10 (rsi10/PLAN.md counts them)
RESAMPLES = 200_000


def files(where: Path, name: str) -> list:
    """Outputs of that name, packed or not."""
    return sorted([*where.rglob(name + ".json"), *where.rglob(name + ".json.gz")])


def text(f: Path):
    return json.loads(gzip.decompress(f.read_bytes()) if f.suffix == ".gz" else f.read_bytes())


class Run:
    def __init__(self, where: Path):
        self.lives = {}
        for arm in ("self", "once", "tongue", "way", "hand", "ready"):
            for f in files(where, arm):
                d = text(f)
                self.lives[(d["seed"], d["arm"])] = d
        self.seeds = sorted({s for s, _ in self.lives})
        self.arms = [a for a in ("self", "once", "tongue", "way", "hand", "ready") if (self.seeds[0], a) in self.lives]
        self.laws = {f.parent.name: text(f) for f in files(where, "laws")}
        born, out = files(where, "birth"), files(where, "outside")
        self.birth, self.outside = text(born[0]) if born else None, text(out[0]) if out else None

    def units(self, seed, arm, fields, day=-1) -> dict:
        """law -> the units at which it was found (infinity: not)."""
        exam, laws = self.lives[(seed, arm)]["days"][day]["exam"], self.laws[f"seed_{seed}"]
        return {k: float("inf") if u is None else u for f in fields for k, u in zip(laws[f], exam[f]["units"])}

    def born(self, fields) -> dict:
        return {k: float("inf") if u is None else u for f in fields for k, u in zip(self.birth["laws"][f], self.birth["exam"][f]["units"])}


def compare(first: list, second: list, ratio: float = 1.0, purse: float = 1e6) -> dict:
    """``first`` and ``second``: one dictionary a life. Over laws: a law's advantage is averaged over the lives; over lives: a life's over the laws.
    ``ratio``: the CPU that the first side's exams took over that of the second's; above 1.15 the first side's purse is made smaller by it."""
    own = purse / ratio if ratio > 1.15 else purse
    mine, theirs, by_law = [], [], {}
    for a, b in zip(first, second):                              # in a rehearsal every life has left out other laws; the sealed ones are the same for all
        laws = sorted(set(a) & set(b))
        x, y = np.array([a[k] <= own for k in laws]) * 100.0, np.array([b[k] <= purse for k in laws]) * 100.0
        mine.append(x.mean()); theirs.append(y.mean())
        for k, d in zip(laws, x - y):
            by_law.setdefault(k, []).append(d)
    items, lives = [float(np.mean(v)) for _, v in sorted(by_law.items())], np.array(mine) - np.array(theirs)
    return {"advantage": round(float(lives.mean()), 2), "first": round(float(np.mean(mine)), 2), "second": round(float(np.mean(theirs)), 2), "laws": len(items),
            "p_laws": stats.sign_flip({"laws": items}, resamples=RESAMPLES)["p"], "p_lives": stats.sign_flip_exact(lives)["p"], "cpu_ratio": round(ratio, 3),
            "lives_in_favour": int((lives > 0).sum()), "by_life": lives.round(2).tolist()}


def share(units: dict, purse: float) -> float:
    return 100 * float(np.mean([u <= purse for u in units.values()]))


def multiplier(grown: dict, born: dict, at: float = 1e5) -> dict:
    """How many times the units a law the mind of birth needs to find as large a share of the laws as the grown mind with ``at`` units; None: more than it had."""
    s, u = share(grown, at), np.sort(list(born.values()))
    need = u[max(0, int(np.ceil(s / 100 * len(u) - 1e-9)) - 1)]
    return {"finds": round(s, 2), "times": round(float(need / at), 1) if np.isfinite(need) else None}


def cpu(run: Run, arm: str, fields) -> float:
    return float(np.mean([sum(run.lives[(s, arm)]["days"][-1]["exam"][f]["cpu"] for f in fields) for s in run.seeds]))


def reading(run: Run) -> dict:
    S = run.seeds
    of = lambda arm, fields, day=-1: [run.units(s, arm, fields, day) for s in S]
    born = lambda fields: [run.born(fields)] * len(S)
    out = {"seeds": S, "tests": {}, "tables": {}}
    ratio = lambda arm, f: cpu(run, "self", f) / cpu(run, arm, f)
    first = {"A1": (of("self", RATES), born(RATES)), "A2": (of("self", OTHERS), born(OTHERS)), "B1": (of("self", RATES), of("once", RATES), ratio("once", RATES))}
    second = {"B2": ("tongue", RATES), "B3": ("way", RATES), "B4": ("once", OTHERS), "C1": ("hand", RATES), "C2": ("ready", RATES)}
    second = {k: (of("self", f), of(arm, f), ratio(arm, f)) for k, (arm, f) in second.items()}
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
    at = lambda i, p, fields: round(float(np.mean([share(run.units(s, "self", fields, i), p) for s in S])), 2)
    out["tables"]["days"] = {f"day {day}": {"rates": [at(i, p, RATES) for p in PURSES], "others": [at(i, p, OTHERS) for p in PURSES],
                                          "knows": round(float(np.mean([run.lives[(s, "self")]["days"][i]["known"] for s in S])), 1),
                                          "operations": round(float(np.mean([len(run.lives[(s, "self")]["days"][i]["mind"]["operations"]) for s in S])), 1)} for i, day in enumerate(days)}
    curve = np.array([[share(run.units(s, "self", RATES, i), 1e6) for i in range(len(days))] for s in S])
    half = len(days) // 2
    out["take_off"] = {"gain of the first half": round(float((curve[:, half] - curve[:, 0]).mean()), 2), "gain of the second half": round(float((curve[:, -1] - curve[:, half]).mean()), 2),
                       "p_lives": stats.sign_flip_exact((curve[:, -1] - curve[:, half]) - (curve[:, half] - curve[:, 0]))["p"]}
    out["take_off"]["holds"] = bool(out["take_off"]["gain of the second half"] >= out["take_off"]["gain of the first half"] and out["take_off"]["p_lives"] <= 0.05)
    # the three decisions
    a, more = out["tests"], [share(run.units(s, "self", RATES), 1e5) > share(run.born(RATES), 1e7) for s in S]
    out["decisions"] = {"the leap": bool(a["A1"]["holds"] and a["A2"]["holds"] and a["A1"]["first"] >= 2 * a["A1"]["second"] and np.mean(more) >= 0.75),
                        "lives that find more with 100,000 units than birth with 10,000,000": int(sum(more)), "the recursion pays": a["B1"]["holds"], "take-off": out["take_off"]["holds"]}
    # every arm in every field
    fields = {"rates": RATES, "others": OTHERS, "made up": ("formulas",)}
    for name, f in fields.items():
        row = {a: [round(100 * float(np.mean([u <= p for d in of(a, f) for u in d.values()])), 2) for p in PURSES] for a in run.arms}
        if run.birth:
            row["birth"] = [round(100 * float(np.mean([u <= p for u in run.born(f).values()])), 2) for p in (*PURSES, 1e7, 1e8) if p <= run.birth["plan"]["birth"]]
        out["tables"][name] = row
    out["cpu_of_the_exam"] = {a: round(cpu(run, a, RATES + OTHERS), 1) for a in run.arms}
    out["cpu_of_the_life"] = {a: round(float(np.mean([run.lives[(s, a)]["cpu_of_the_life"] for s in S])), 1) for a in run.arms}
    out["units_of_the_life"] = {a: float(np.mean([sum(d["laws"] + d["ways"] for d in run.lives[(s, a)]["days"]) for s in S])) for a in run.arms}
    if out["units_of_the_life"]["self"] > out["units_of_the_life"]["once"] or out["cpu_of_the_life"]["self"] > 1.15 * out["cpu_of_the_life"]["once"]:
        out["decisions"]["the recursion pays"] = False           # then the control had less to work with
        out["decisions"]["the control had less"] = True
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
