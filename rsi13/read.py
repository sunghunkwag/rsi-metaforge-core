"""Reads the outputs of a run by the rules of rsi13/PLAN.md:  python -m rsi13.read DIR  ->  DIR/reading.json and a table."""
from __future__ import annotations

import gzip
import json
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np

from rsi12 import stats as S
from rsi13 import chain as C, world as W
from rsi13.run import panel, parts

EARLIER = 121                                                    # deciding tests of the protocols RSI-7 to RSI-12; a later plan names its own number
ALPHA = 0.05
OPEN, CLOSED, SMALL = "open", "closed", "-small"                 # kinds of chains: with a memory, without one, and either of them in a small world


def load(p: Path):
    with gzip.open(p, "rt") as f:
        return json.load(f)


def right(e: dict) -> np.ndarray:
    return np.array([c == "1" for c in e["right"]])


class Run:
    def __init__(self, d: Path):
        self.d, self.chain, self.once, self.exams, self.arms = d, {}, {}, {}, {}
        for p in sorted(d.glob("chain_*.json.gz")):
            x = load(p)
            self.chain[x["kind"], x["seed"]] = x
        for p in d.glob("once_*.json.gz"):
            x = load(p)
            self.once[x["kind"], x["seed"]] = x
        for p in d.glob("exams_*.json.gz"):
            x = load(p)
            self.exams[x["kind"], x["seed"]] = {(e["mind"], e["part"], e["purse"], e["seed"], e["note"]): e for e in x["exams"]}
        for p in d.glob("arm_*.json.gz"):
            x = load(p)
            self.arms[x["kind"], x["seed"], x["level"], x["arm"]] = x["tries"]
        self.plan = next(iter(self.chain.values()))["plan"]
        self.G = len(self.plan["units"])

    def seeds(self, kind: str) -> list:
        return sorted(s for k, s in self.exams if k == kind)

    def sat(self, who: tuple, mind: str, where: list, purse=None, seed: int = 99, note: str = "") -> dict | None:
        """An exam on several parts together: found out or not, what it took, computing time. A ``note`` stands for an exam with a purse of its own."""
        e = []
        for p in where:
            some = [x for (m, part, u, s, n), x in self.exams[who].items() if m == mind and part == p and s == seed and n == note and (purse is None or u == purse)]
            if not some:
                return None
            e.append(some[0])
        return {"right": np.concatenate([right(x) for x in e]), "units": np.concatenate([x["units"] for x in e]).astype(float), "wrong": sum(x["right"].count("2") for x in e), "cpu": round(sum(x["cpu"] for x in e), 3), "purse": e[0]["purse"]}

    def models(self, where: list) -> list:
        pool, items = panel(self.plan, where)
        return [W.model_of(pool, int(k)) for k in items]


def pair(a: dict, b: dict, models: list) -> dict:
    """Two exams on the same panel: the test of the gates, and beside it the test in which whole models flip their sign."""
    m = S.mcnemar(a["right"], b["right"])
    m["p by model"] = S.by_group(a["right"].astype(int) - b["right"].astype(int), models)["p"]
    return {**m, "cpu": [a["cpu"], b["cpu"]], "purse of the second": b["purse"]}


def two_panels(plan: dict) -> dict:
    return {"S1": plan["S1"], "S2": plan["S2"]}


def gate_one(run: Run, who: tuple, g: int) -> dict:
    """R1 at level g: the mind that improver g - 1 found, against the mind before it and against one generation with the whole budget, on two panels."""
    purse, out = run.plan["purse"], {}
    for name, where in two_panels(run.plan).items():
        models, a, row = run.models(where), run.sat(who, str(g), where, purse), {}
        for k, other in (("before", str(g - 1)), ("once", f"once{g}")):
            b = run.sat(who, other, where, None, 99, f"matched to the time of {g}") or run.sat(who, other, where, purse)      # with more to spend, if the first side took more time
            if b:
                row[k] = pair(a, b, models)
        row["null: itself under another seed"] = pair(run.sat(who, str(g), where, purse, 98, "itself under another seed"), a, models)
        row["null: a change by lot"] = pair(run.sat(who, f"by lot {g}", where, purse, 99, "the mind before after as large a change by lot"), run.sat(who, str(g - 1), where, purse), models)
        out[name] = row
    return out


TWO = (("before", "new", "old"), ("more", "new", "more"), ("null: other seeds", "again", "new"), ("null: a change by lot", "by lot", "old"))


def gate_two(run: Run, who: tuple, g: int) -> dict:
    """R2 at level g: improver g, which improver g - 1 made of itself, against improver g - 1, from the same snapshot; and against improver g - 1 with all that went into making the new one on top.
    What share of the tries beat the parent on the examiner's panel of the level? A try beats it if it finds out at least ``bar`` quantities more. The bar is set before any of these tries is
    made: what half of the chain's own tries at work on this level reach, but never less than one point of the panel."""
    l = run.chain[who]["levels"][g]
    parent, own = int(right(l["parent"]).sum()), [int(right(t["judged"]).sum()) for t in l["tries"] if t["own"]]
    bar = max(float(np.median(own)) - parent, len(l["judge"]) / 100)
    def side(arm):
        t = run.arms.get((*who, g, arm), [])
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


def against_closed(run: Run) -> dict:
    """Hypothesis 2: the last mind of every open chain against the last one of the closed chain with the same seed, levels and panels, on both panels and at every purse; the purse of the gates decides."""
    out = {}
    for s in run.seeds(OPEN):
        if s not in run.seeds(CLOSED):
            continue
        out[s] = {}
        for name, where in two_panels(run.plan).items():
            m = run.models(where)
            out[s][name] = {f"{p:.0e}": pair(run.sat((OPEN, s), str(run.G), where, p), run.sat((CLOSED, s), str(run.G), where, p), m) for p in run.plan["purses"]}
    return out


def flips(d) -> float:
    """``d``: whole numbers, one for every quantity. If each could as well have had the other sign, how likely is a sum at least so far from 0? Counted, not sampled: the numbers of ways are the coefficients of
    a product of (1 + X ** abs(d)), which is worked out as one large whole number."""
    a = [abs(int(x)) for x in d if x]
    far, most, bits = abs(int(np.sum(d))), sum(a), len(a) + 1
    ways = 1
    for size in set(a):
        ways *= (1 + (1 << (bits * size))) ** a.count(size)
    mask, hit = (1 << bits) - 1, 0
    for k in range(most + 1):
        if abs(2 * k - most) >= far:
            hit += (ways >> (bits * k)) & mask
    return min(1.0, float(Fraction(hit, 1 << len(a))))


def by_world(run: Run) -> dict:
    """Hypothesis 3: the last mind of a chain that lived in the whole world against the last one of the chain with the same seed in the small one, with a memory (open) and without (closed), on both panels at the
    purse of the gates. ``more``: is what the larger world brought the open system more than what it brought the closed one? For every quantity (open - open in the small world) - (closed - closed in the small
    world), where found out is 1 and not found out is 0; the test of ``flips``, and beside it the one in which whole models flip their sign."""
    out, last, purse = {}, str(run.G), run.plan["purse"]
    for s in run.seeds(OPEN + SMALL):
        if any(s not in run.seeds(k) for k in (OPEN, CLOSED, CLOSED + SMALL)):
            continue
        out[s] = {}
        for name, where in two_panels(run.plan).items():
            m, e = run.models(where), {k: run.sat((k, s), last, where, purse) for k in (OPEN, OPEN + SMALL, CLOSED, CLOSED + SMALL)}
            got = {k: e[k]["right"].astype(int) - e[k + SMALL]["right"].astype(int) for k in (OPEN, CLOSED)}
            d = got[OPEN] - got[CLOSED]
            out[s][name] = {OPEN: pair(e[OPEN], e[OPEN + SMALL], m), CLOSED: pair(e[CLOSED], e[CLOSED + SMALL], m), "more": {"points": 100 * float(d.mean()), "p": flips(d), "p by model": S.by_group(d, m)["p"]}}
    return out


def decide(chains: dict, rounds: list, open_closed: dict, purse: str, worlds: dict | None = None, earlier: int = EARLIER) -> dict:
    """The rules of the plan. Round g is R2(g) and R1(g + 1). Deciding tests: in every chain and round two of R2 and, on S1, two of R1; for every seed one of open against closed on S1; for every seed with
    chains in the small world two on S1: the whole world against the small one for the open system, and whether that is more than for the closed one. Holm's procedure over all of them, with every deciding test
    of the earlier protocols counted as if it stood before these. S2 is a second hurdle, not a second chance: there the same comparisons have to come out again, each at 0.05."""
    tests, worlds = {}, worlds or {}
    for s, c in chains.items():
        for g in rounds:
            tests.update({(s, "R2", g, k): c["R2"][g][k]["p"] for k in ("before", "more")})
            tests.update({(s, "R1", g + 1, k): c["R1"][g + 1]["S1"][k]["p"] for k in ("before", "once")})
    tests.update({(s, "open", 0, "closed"): v["S1"][purse]["p"] for s, v in open_closed.items()})
    tests.update({(s, "world", 0, k): v["S1"][k]["p"] for s, v in worlds.items() for k in (OPEN, "more")})
    order, level, corrected = sorted(tests, key=tests.get), 0.0, {}
    for i, k in enumerate(order):
        level = max(level, min(1.0, (earlier + len(order) - i) * tests[k]))
        corrected[k] = level
    out = {"tests": len(tests), "earlier": earlier, "corrected": {" ".join(map(str, k)): v for k, v in corrected.items()}, "chains": {}}
    for s, c in chains.items():
        two = {g: all(corrected[s, "R2", g, k] <= ALPHA and ahead(c["R2"][g][k]) for k in ("before", "more")) for g in rounds}
        one = {}
        for g in rounds:
            r = c["R1"][g + 1]
            one[g + 1] = all(corrected[s, "R1", g + 1, k] <= ALPHA and ahead(r["S1"][k]) and r["S2"][k]["p"] <= ALPHA and ahead(r["S2"][k]) for k in ("before", "once"))
        holds = {g: two[g] and one[g + 1] for g in rounds}
        run = best = 0
        for g in rounds:
            run = run + 1 if holds[g] else 0
            best = max(best, run)
        out["chains"][s] = {"R2": two, "R1": one, "rounds": holds, "rounds in a row": best, "R3": best >= 3}
    n = sum(v["R3"] for v in out["chains"].values())
    out["chains with R3"], out["R3"] = n, n >= 2
    out["open beats closed"] = {s: bool(corrected[s, "open", 0, "closed"] <= ALPHA and all(ahead(v[t][purse]) and v[t][purse]["p"] <= ALPHA for t in ("S1", "S2"))) for s, v in open_closed.items()}
    out["the open frame"] = bool(open_closed) and all(out["open beats closed"].values())
    out["a larger world"] = {s: all(corrected[s, "world", 0, k] <= ALPHA and all(ahead(v[t][k]) and v[t][k]["p"] <= ALPHA for t in ("S1", "S2")) for k in (OPEN, "more")) for s, v in worlds.items()}
    out["the rest is the world's"] = bool(worlds) and 4 * sum(out["a larger world"].values()) >= 3 * len(worlds)
    return out


def nulls(chains: dict, tests: int, earlier: int = EARLIER, levels: dict | None = None) -> dict:
    """Would the gates have passed something that is no improvement? The first level of Holm's procedure for all, as for a single test among as many. ``void``: the gates that pass one of their nulls in more than
    a tenth of the cases. ``levels``: gate -> the levels that count (all, if a plan does not say so)."""
    at, out, void, levels = ALPHA / (earlier + tests), {}, [], levels or {}
    for gate, names in (("R2", ("null: other seeds", "null: a change by lot")), ("R1", ("null: itself under another seed", "null: a change by lot"))):
        for name in names:
            rows = [(s, g, r[name] if gate == "R2" else r["S1"][name]) for s, c in chains.items() for g, r in c[gate].items() if name in (r if gate == "R2" else r["S1"]) and int(g) in levels.get(gate, [int(g)])]
            hit = [[s, g] for s, g, r in rows if r["p"] <= at and ahead(r)]
            out[f"{gate}, {name[6:]}"] = {"of": len(rows), "p below 0.05": sum(r["p"] < ALPHA for *_, r in rows), "passed": hit}
            if 10 * len(hit) > len(rows) and gate not in void:
                void.append(gate)
    return {**out, "void": void}


def claim(decisions: dict, null: dict) -> dict:
    """With a void gate there is no claim, whatever the comparisons say. (The reading of the first registered run was printed without this rule; the plan has it.)"""
    return {**decisions, "void": null["void"], "R3": bool(decisions["R3"]) and not null["void"]}


SHARE = 0.30                                                     # efficiency: what a mind takes until it has found out this share of the quantities
SIZES = ((2, 3), (4, 5), (6, 7), (8, 10), (11, 15), (16, 20), (21, 30), (31, 50), (51, 100), (101, 300))


def by_size(run: Run) -> dict:
    """The share found out by the number of variables, mean over the chains, at every purse."""
    where = list(parts(run.plan))
    pool, items = panel(run.plan, where)
    d = np.array([W.rows(pool)[int(k)]["d"] for k in items])
    out = {"quantities": {f"{a}-{b}": int(((d >= a) & (d <= b)).sum()) for a, b in SIZES}}
    for p in run.plan["purses"]:
        out[f"{p:.0e}"] = {}
        for kind in run.plan["kinds"]:
            for n in ("0", str(run.G)) if kind == OPEN else (str(run.G),):
                got = np.mean([run.sat((kind, s), n, where, p)["right"] for s in run.seeds(kind)], 0)
                out[f"{p:.0e}"][f"{kind} {n}"] = [round(100 * float(got[(d >= a) & (d <= b)].mean()), 1) if ((d >= a) & (d <= b)).any() else None for a, b in SIZES]
    return out


def growth(run: Run) -> dict:
    """Every mind of every chain on all panels: found out by purse; the units that it takes for SHARE of them; and what a round brought for what it took: r = growth of efficiency over growth of all the
    effective units so far, both in logarithms (units count as many times as the explorer is more efficient than the mind of birth). With r at 1 or more, rounds of the same size would come faster and faster."""
    purses, most, where, out = run.plan["purses"], max(run.plan["purses"]), list(parts(run.plan)), {}
    for (kind, s) in sorted(run.exams):
        rows, levels = {}, run.chain[kind, s]["levels"]
        for n in [str(g) for g in range(run.G + 1)] + [f"once{g}" for g in range(2, run.G + 1)]:
            e = run.sat((kind, s), n, where, most)
            if e is None:
                continue
            u = np.sort(np.where(e["right"], e["units"], np.inf))
            rows[n] = {"found": {f"{p:.0e}": round(100 * float(run.sat((kind, s), n, where, p)["right"].mean()), 2) for p in purses}, "wrong": e["wrong"], "of": len(u), "units for the share": float(u[int(np.ceil(SHARE * len(u))) - 1])}
            f = {f"{p:.0e}": run.sat((kind, s), n, ["physics"], p) for p in purses}
            if all(f.values()):
                rows[n]["physics"] = {p: round(100 * float(x["right"].mean()), 2) for p, x in f.items()}
        eff = [rows["0"]["units for the share"] / rows[str(g)]["units for the share"] for g in range(run.G + 1)]
        put = np.cumsum([l["units"] * e for l, e in zip(levels, eff)])
        out[f"{kind} {s}"] = {"minds": rows, "times as efficient": [round(e, 2) for e in eff], "r": [round(float(np.log(eff[g + 1] / eff[g]) / np.log(put[g] / put[g - 1])), 3) for g in range(1, run.G)],
                              "forms": [l["forms"] for l in levels], "used again": [l["forms used again"] for l in levels], "recalled": [l["recalled"] for l in levels], "rules": [len(l["rules"]) for l in levels]}
    r = {kind: np.array([v["r"] for k, v in out.items() if k.split(" ")[0] == kind], float) for kind in run.plan["kinds"]}
    return {"share": SHARE, "chains": out, "r, mean over chains": {k: [round(float(x), 3) for x in v.mean(0)] for k, v in r.items() if len(v)}, "take-off": bool(len(r[OPEN])) and bool((r[OPEN][:, -2:].mean(1) >= 1).all())}


def main() -> None:
    d = Path(sys.argv[1])
    run = Run(d)
    G, out = run.G, {"plan": run.plan, "chains": {}}
    for s in run.seeds(OPEN):
        who, L = (OPEN, s), run.chain[OPEN, s]["levels"]
        c = {"R1": {}, "R2": {}, "cost": [l["cost"] for l in L], "explored": np.cumsum(run.plan["units"]).tolist(), "wall": [l["wall"] for l in L]}
        for g in range(1, G + 1):
            c["R1"][g] = gate_one(run, who, g)
            if g < G and (*who, g, "old") in run.arms:
                c["R2"][g] = gate_two(run, who, g)
        out["chains"][s] = c
        print(f"== chain {s}: cost by level", " ".join(f"{x:.1e}" for x in c["cost"]))
        for g in range(1, G + 1):
            for t, r in c["R1"][g].items():
                print(f"   R1({g}) {t}", "; ".join(f"{k}: {v['points']:+.1f} ({100 * v['first']:.1f} vs {100 * v['second']:.1f}) p {v['p']:.1e}/{v['p by model']:.1e}" for k, v in r.items()))
            r = c["R2"].get(g)
            if r:
                m = lambda v: f"{v['beat']}/{v['of']} ({np.mean(v['more']):+.1f})"
                print(f"   R2({g}) parent {r['parent']}, bar {r['bar']:g}; " + "; ".join(f"{k}: {m(v['first'])} vs {m(v['second'])} p {v['p']:.1e} rank {v['rank']['chance']:.2f}" for k, v in r.items() if k not in ("parent", "bar")))
    out["against closed"] = against_closed(run)
    for s, v in out["against closed"].items():
        print(f"open against closed, seed {s}:", "; ".join(f"{t} {p}: {x['points']:+.1f} ({100 * x['first']:.1f} vs {100 * x['second']:.1f}) p {x['p']:.1e}" for t, y in v.items() for p, x in y.items()))
    out["by world"] = by_world(run)
    for s, v in out["by world"].items():
        print(f"the whole world against the small one, seed {s}:", "; ".join(f"{t} {k}: {x['points']:+.1f} p {x['p']:.1e}/{x['p by model']:.1e}" for t, y in v.items() for k, x in y.items()))
    if out["chains"] and all(set(run.plan["rounds"]) <= set(c["R2"]) for c in out["chains"].values()):
        earlier = run.plan.get("earlier", EARLIER)
        found = decide(out["chains"], run.plan["rounds"], out["against closed"], f"{run.plan['purse']:.0e}", out["by world"], earlier)
        out["nulls"] = nulls(out["chains"], found["tests"], earlier, run.plan.get("nulls count at"))
        out["decisions"] = claim(found, out["nulls"])
        for s, c in out["decisions"]["chains"].items():
            print(f"chain {s}: R2", c["R2"], "R1", c["R1"], "rounds in a row", c["rounds in a row"])
        print("R3 in", out["decisions"]["chains with R3"], "of", len(out["chains"]), "chains; void gates", out["decisions"]["void"], "; claimed:", out["decisions"]["R3"], "| open beats closed", out["decisions"]["open beats closed"], "| a larger world", out["decisions"]["a larger world"])
        print("nulls", json.dumps(out["nulls"]))
    out["growth"] = growth(run)
    for s, v in out["growth"]["chains"].items():
        print(f"{s}: times as efficient", v["times as efficient"], "r", v["r"], "forms", v["forms"], "| " + "; ".join(f"{n} {list(m['found'].values())} {list(m.get('physics', {}).values())} wrong {m['wrong']}" for n, m in v["minds"].items()))
    print("r", out["growth"]["r, mean over chains"], "take-off", out["growth"]["take-off"])
    out["by size"] = by_size(run)
    print("by size", json.dumps(out["by size"]))
    (d / "reading.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
