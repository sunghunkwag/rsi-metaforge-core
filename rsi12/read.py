"""Reads the outputs of a run by the rules of rsi12/PLAN.md:  python -m rsi12.read DIR  ->  DIR/reading.json and a table."""
from __future__ import annotations

import gzip
import json
import os
import sys
from pathlib import Path

import numpy as np

from rsi12 import chain as C, stats as S, world as W
from rsi12.run import name as part_name, panel, parts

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

    def exam(self, seed, mind, which, purse=None, seed_=99, note=""):
        part = which if isinstance(which, str) else part_name(which)
        for e in self.exams[seed]:
            if e["mind"] == mind and e["part"] == part and e["seed"] == seed_ and (e["note"].startswith(note) if note else not e["note"]) and (purse is None or e["purse"] == purse):
                return e
        return None

    def tries(self, seed, level, arm) -> list:
        return self.arms.get((seed, level, arm), [])


def pair(a: dict, b: dict, models: list) -> dict:
    """Two exams on the same panel: the test of the gates, and beside it the test in which whole models flip their sign."""
    m = S.mcnemar(right(a), right(b))
    m["p by model"] = S.by_group(right(a).astype(int) - right(b).astype(int), models)["p"]
    return {**m, "cpu": [a["cpu"], b["cpu"]], "purse of the second": b["purse"]}


def gate_one(run: Run, seed: int, g: int) -> dict:
    """R1 at level g: the mind that improver g - 1 found, against the mind before it and against one generation with the whole budget, on two panels of its own."""
    purse, out = run.plan["purse"], {}
    for k, which in enumerate(run.plan["panels"][g - 1]):
        pool, items = panel(run.plan, which)
        models = [W.model_of(pool, int(q)) for q in items]
        a, row = run.exam(seed, str(g), which, purse), {}
        for name, other in (("before", str(g - 1)), ("once", f"once{g}")):
            b = run.exam(seed, other, which, None, 99, f"matched to the time of {g}") or run.exam(seed, other, which, purse)      # with more to spend, if the first side took more time
            if b:
                row[name] = pair(a, b, models)
        again, lot = run.exam(seed, str(g), which, purse, 98, "itself"), run.exam(seed, f"by lot {g}", which, purse, 99, "the mind before")
        row["null: itself under another seed"], row["null: a change by lot"] = pair(again, a, models), pair(lot, run.exam(seed, str(g - 1), which, purse), models)
        out[f"S{k + 1}"] = row
    return out


TWO = (("before", "new", "old"), ("more", "new", "more"), ("null: other seeds", "again", "new"), ("null: a change by lot", "by lot", "old"))


def gate_two(run: Run, seed: int, g: int) -> dict:
    """R2 at level g: improver g, which improver g - 1 made of itself, against improver g - 1, from the same snapshot; and against improver g - 1 with all that went into making the new one on top.
    What share of the tries beat the parent on the examiner's panel of the level? A try beats it if it finds out at least ``bar`` quantities more. The bar is set before any of these tries is
    made: what half of the chain's own tries at work on this level reach, but never less than one point of the panel."""
    l = run.chain[seed]["levels"][g]
    parent, own = int(right(l["parent"]).sum()), [int(right(t["judged"]).sum()) for t in l["tries"] if t["own"]]
    bar = max(float(np.median(own)) - parent, len(l["judge"]) / 100)
    def side(arm):
        t = run.tries(seed, g, arm)
        more = [int(right(x["judged"]).sum()) - parent for x in t]
        return {"beat": sum(m >= bar for m in more), "of": len(t), "more": more, "units": t[0]["units"], "cpu": round(sum(sum(x["cpu"][:2]) for x in t), 1)} if t else None
    out = {"parent": parent, "bar": bar}
    for name, x, y in TWO:
        a, b = side(x), side(y)
        if a and b:
            out[name] = {"first": a, "second": b, "p": S.fisher(a["beat"], a["of"], b["beat"], b["of"]), "rank": S.rank(a["more"], b["more"])}
    return out


def ahead(r: dict) -> bool:
    """Is the first side the better one?"""
    return r["points"] >= 1 if "points" in r else r["first"]["beat"] * r["second"]["of"] > r["second"]["beat"] * r["first"]["of"]


def decide(chains: dict, rounds: list) -> dict:
    """The rules of the plan. Round g is R2(g) and R1(g + 1). Deciding tests: in every chain and round two of R2 and, on S1, two of R1; Holm's procedure over all of them, with every deciding test of the
    earlier protocols counted as if it stood before these. S2 is a second hurdle, not a second chance: there the same comparisons have to come out again, each at 0.05."""
    tests = {}
    for s, c in chains.items():
        for g in rounds:
            tests.update({(s, "R2", g, k): c["R2"][g][k]["p"] for k in ("before", "more")})
            tests.update({(s, "R1", g + 1, k): c["R1"][g + 1]["S1"][k]["p"] for k in ("before", "once")})
    order, level, corrected = sorted(tests, key=tests.get), 0.0, {}
    for i, k in enumerate(order):
        level = max(level, min(1.0, (EARLIER + len(order) - i) * tests[k]))
        corrected[k] = level
    out = {"tests": len(tests), "earlier": EARLIER, "corrected": {" ".join(map(str, k)): v for k, v in corrected.items()}, "chains": {}}
    for s, c in chains.items():
        two = {g: all(corrected[s, "R2", g, k] <= ALPHA and ahead(c["R2"][g][k]) for k in ("before", "more")) for g in rounds}
        one = {}
        for g in rounds:
            r = c["R1"][g + 1]
            one[g + 1] = all(corrected[s, "R1", g + 1, k] <= ALPHA and ahead(r["S1"][k]) and all(r[t][k]["p"] <= ALPHA and ahead(r[t][k]) for t in r if t != "S1") for k in ("before", "once"))
        holds = {g: two[g] and one[g + 1] for g in rounds}
        run = best = 0
        for g in rounds:
            run = run + 1 if holds[g] else 0
            best = max(best, run)
        out["chains"][s] = {"R2": two, "R1": one, "rounds": holds, "rounds in a row": best, "R3": best >= 3}
    n = sum(v["R3"] for v in out["chains"].values())
    out["chains with R3"], out["R3"] = n, n >= 2
    return out


def nulls(chains: dict, tests: int) -> dict:
    """Would the gates have passed something that is no improvement? The first level of Holm's procedure for all, as for a single test among as many."""
    at, out = ALPHA / (EARLIER + tests), {}
    for gate, names in (("R2", ("null: other seeds", "null: a change by lot")), ("R1", ("null: itself under another seed", "null: a change by lot"))):
        for name in names:
            rows = [(s, g, (r if gate == "R2" else r["S1"])[name]) for s, c in chains.items() for g, r in c[gate].items()]
            out[f"{gate}, {name[6:]}"] = {"of": len(rows), "p below 0.05": sum(r["p"] < ALPHA for *_, r in rows), "passed": [[s, g] for s, g, r in rows if r["p"] <= at and ahead(r)]}
    return out


SHARE = 0.30                                                     # efficiency: what a mind takes until it has found out this share of the quantities


def whole(run: Run, seed: int, mind: str, purse: float) -> tuple:
    """All panels together: what every quantity took (inf: not found out), and how many answers were wrong."""
    e = [run.exam(seed, mind, p, purse, 99, "all parts") for p in parts(run.plan)]
    return np.concatenate([np.where(right(x), np.array(x["units"], float), np.inf) for x in e]), sum(x["right"].count("2") for x in e)


SIZES = ((2, 3), (4, 5), (6, 7), (8, 10), (11, 15), (16, 20), (21, 30), (31, 50), (51, 100), (101, 300))


def by_size(run: Run) -> dict:
    """The share found out by the number of variables, mean over the chains, at every purse."""
    d = np.concatenate([[W.rows(panel(run.plan, p)[0])[int(k)]["d"] for k in panel(run.plan, p)[1]] for p in parts(run.plan)])
    out, G = {"quantities": {f"{a}-{b}": int(((d >= a) & (d <= b)).sum()) for a, b in SIZES}}, len(run.plan["units"])
    for p in run.plan["purses"]:
        got = {n: np.mean([whole(run, s, n, p)[0] < np.inf for s in run.seeds], 0) for n in ("0", str(G), f"once{G}")}
        out[f"{p:.0e}"] = {n: [round(100 * float(v[(d >= a) & (d <= b)].mean()), 1) for a, b in SIZES] for n, v in got.items()}
    return out


def growth(run: Run) -> dict:
    """Every mind of every chain on all panels: found out by purse; the units that it takes for SHARE of them; and what a round brought for what it took: r = growth of efficiency over growth of all the
    effective units so far, both in logarithms (units count as many times as the explorer is more efficient than the mind of birth). With r at 1 or more, rounds of the same size would come faster and faster."""
    purses, most, out = run.plan["purses"], max(run.plan["purses"]), {}
    for s in run.seeds:
        rows, G = {}, len(run.plan["units"])
        for n in [str(g) for g in range(G + 1)] + [f"once{g}" for g in range(2, G + 1)]:
            u, wrong = whole(run, s, n, most)
            rows[n] = {"found": {f"{p:.0e}": round(100 * float((whole(run, s, n, p)[0] < np.inf).mean()), 2) for p in purses}, "wrong": wrong, "of": len(u), "units for the share": float(np.sort(u)[int(np.ceil(SHARE * len(u))) - 1])}
            f = run.exam(s, n, "physics", most)
            if f:
                rows[n]["physics"] = {f"{p:.0e}": round(100 * float(right(run.exam(s, n, "physics", p)).mean()), 2) for p in purses}
                rows[n]["physics wrong"] = f["right"].count("2")
        eff = [rows["0"]["units for the share"] / rows[str(g)]["units for the share"] for g in range(G + 1)]
        put = np.cumsum([u * e for u, e in zip(run.plan["units"], eff)])
        out[s] = {"minds": rows, "times as efficient": [round(e, 2) for e in eff], "r": [round(float(np.log(eff[g + 1] / eff[g]) / np.log(put[g] / put[g - 1])), 3) for g in range(1, G)]}
    r = np.array([v["r"] for v in out.values()], float)
    last = r[:, -2:].mean(1)
    return {"share": SHARE, "chains": out, "r, mean over chains": [round(float(x), 3) for x in r.mean(0)], "take-off": bool((last >= 1).all())}


def beside(run: Run) -> dict:
    """What other systems found of the same quantities (beside.py), and what the last minds here found of them."""
    out, G = {}, len(run.plan["units"])
    where = {(panel(run.plan, p)[0], int(k)): (p, i) for p in parts(run.plan) for i, k in enumerate(panel(run.plan, p)[1])}
    def ours(items, purse):
        r = {(s, p): right(run.exam(s, str(G), p, purse, 99, "all parts")) for s in run.seeds for p in parts(run.plan)}
        return round(100 * float(np.mean([[r[s, where[i][0]][where[i][1]] for i in items] for s in run.seeds])), 2)
    for name in ("former", "operon"):
        f = run.d / f"{name}.json.gz"
        if not f.exists():
            continue
        x = load(f)
        if name == "former":
            items = [(q, k) for q, k, _ in next(iter(x.values()))["exam"]]
            out[name] = {"quantities": len(items), **{f"{p:.0e}": {"RSI-11": [round(100 * float(np.mean([u is not None and u <= p for *_, u in v["exam"]])), 2) for v in x.values()], "last minds": ours(items, p)} for p in run.plan["purses"]}}
        else:
            items = [(r["pool"], r["quantity"]) for r in x["quantities"]]
            out[name] = {"quantities": len(items), "found": round(100 * float(np.mean([r["right"] for r in x["quantities"]])), 2), "explained to 0.1%": round(100 * float(np.mean([(r["one_minus_r2"] or 1) < 1e-3 for r in x["quantities"]])), 2),
                         "cpu of one": round(float(np.mean([r["cpu"] for r in x["quantities"]])), 1), "last minds": {f"{p:.0e}": ours(items, p) for p in run.plan["purses"]}}
    return out


def main() -> None:
    d = Path(sys.argv[1])
    run = Run(d)
    G, out = len(run.plan["units"]), {"plan": run.plan, "chains": {}}
    for s in run.seeds:
        L = run.chain[s]["levels"]
        c = {"R1": {}, "R2": {}, "cost": [l["cost"] for l in L], "explored": np.cumsum(run.plan["units"]).tolist(), "wall": [l["wall"] for l in L]}
        for g in range(1, G + 1):
            if s in run.exams and run.plan["panels"][g - 1]:
                c["R1"][g] = gate_one(run, s, g)
            if g < G and run.tries(s, g, "old"):
                c["R2"][g] = gate_two(run, s, g)
        out["chains"][s] = c
        print(f"== chain {s}: cost by level", " ".join(f"{x:.1e}" for x in c["cost"]))
        for g in range(1, G + 1):
            for t, r in c["R1"].get(g, {}).items():
                print(f"   R1({g}) {t}", "; ".join(f"{k}: {v['points']:+.1f} ({100 * v['first']:.1f} vs {100 * v['second']:.1f}) p {v['p']:.1e}/{v['p by model']:.1e}" for k, v in r.items()))
            r = c["R2"].get(g)
            if r:
                m = lambda v: f"{v['beat']}/{v['of']} ({np.mean(v['more']):+.1f})"
                print(f"   R2({g}) parent {r['parent']}, bar {r['bar']:g}; " + "; ".join(f"{k}: {m(v['first'])} vs {m(v['second'])} p {v['p']:.1e} rank {v['rank']['chance']:.2f}" for k, v in r.items() if k not in ("parent", "bar")))
    if all(c["R1"] and c["R2"] for c in out["chains"].values()):
        out["decisions"] = decide(out["chains"], run.plan["rounds"])
        out["nulls"] = nulls(out["chains"], out["decisions"]["tests"])
        for s, c in out["decisions"]["chains"].items():
            print(f"chain {s}: R2", c["R2"], "R1", c["R1"], "rounds in a row", c["rounds in a row"])
        print("R3 in", out["decisions"]["chains with R3"], "chains:", out["decisions"]["R3"])
        print("nulls", json.dumps(out["nulls"]))
        out["growth"] = growth(run)
        for s, v in out["growth"]["chains"].items():
            print(f"chain {s}: times as efficient", v["times as efficient"], "r", v["r"], "|", "; ".join(f"{n} {m['found']} {m.get('physics', '')}" for n, m in v["minds"].items()))
        print("r", out["growth"]["r, mean over chains"], "take-off", out["growth"]["take-off"])
        out["by size"] = by_size(run)
        print("by size", json.dumps(out["by size"]))
        out["beside"] = beside(run)
        print("beside", json.dumps(out["beside"]))
    (d / "reading.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
