"""Recheck the two development nulls from the repository root.

Run python -m rsi6.results.track_r.mg01_20261214.verify_nulls.
Only the first re-run is needed for each adjusted pair in these records.
"""
import json
from math import ceil, comb, isclose
from pathlib import Path
import sys

from rsi6.improver import check


ROOT = Path(__file__).resolve().parent
REFERENCE = ROOT.parent / "run01_20261214/raw/runner_partial/track-r-p0-calibration-reproduce/reproduce/reproduce.json"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def inspect(block, labels, budget, retry=False):
    rows = block["rows"]
    first = rows[:len(labels)]
    require([r["label"] for r in first] == labels, "changed theorem order")
    expected = [r["label"] for r in first if not r["proved"]] if retry else []
    require([r["label"] for r in rows[len(labels):]] == expected, "incorrect retry population")
    for i, row in enumerate(rows):
        attempt = 1 if i < len(labels) else 2
        limit = budget if attempt == 1 else budget / 4
        require(row.get("try", 1) == attempt and type(row["proved"]) is bool, "invalid attempt")
        require(0 <= row["units"] <= limit + int(not row["proved"]), "attempt over budget")
    solved = [r["label"] for r in rows if r["proved"]]
    require(sum(r["units"] for r in rows) == block["units"], "wrong unit total")
    require(len(solved) == len(block["proofs"]) == block["proved"] and set(solved) == set(block["proofs"]),
            "proof coverage or count mismatch")
    require(all(isinstance(p, list) and p for p in block["proofs"].values()), "empty proof")
    return len(solved)


def verify_arm(run, name, edit, train, test):
    scale = run["scale"]
    chain = run["generations"]
    require(len(chain) == (1 if name == "QF" else 3), "wrong generation count")
    count = 0
    cpu = run["test"]["cpu_seconds"]
    for stage in chain:
        require(stage["theorems"] == len(train) and isclose(stage["allowance"], 20000 * scale * len(train))
                and stage["units"] <= stage["allowance"] + 1, "wrong training budget or population")
        count += inspect(stage, train, scale * 20000, edit and name != "B0")
        cpu += stage["cpu_seconds"] + stage["builder_cpu_seconds"]
    require(round(cpu, 2) == run["cpu_seconds"] and cpu > 0, "wrong CPU total")
    require(run["test"]["of"] == len(test), "wrong test population")
    return count + inspect(run["test"], test, 20000 * scale / (3 if name == "QF" else 1))


def comparison(pair, other):
    a, b = [set(row["label"] for row in pair[k]["test"]["rows"] if row["proved"]) for k in ("F", other)]
    won, lost = len(a - b), len(b - a)
    n = won + lost
    p = min(1., 2 * sum(comb(n, k) for k in range(min(won, lost) + 1)) / (2 ** n))
    return dict(a=len(a), b=len(b), gained=won, lost=lost, difference=won-lost, p=p)


def audit(rec, job, train, test, checked):
    args = job["args"]
    require(rec["found"] == args[args.index("--found")+1] and rec["base"] == args[args.index("--base")+1]
            and rec["generations"] == int(args[args.index("--gens")+1]) == 3, "wrong job")
    arms = rec["arms"]
    require(set(arms) == {"F", "B0", "QF"} and set(rec["controls"]) <= {"B0", "QF"}, "unexpected arms")
    edit = job["id"] == "null-edit"
    count = 0
    for name, run in arms.items():
        require(run["scale"] == (3 if name == "QF" else 1), "incorrect initial scale")
        count += verify_arm(run, name, edit, train, test)
    costs, tests = {}, {}
    for other in ("B0", "QF"):
        pair = {k: arms[k] for k in ("F", other)}
        cpu = {k: v["cpu_seconds"] for k, v in pair.items()}
        control = rec["controls"].get(other)
        require((abs(cpu["F"] - cpu[other]) > cpu["F"] / 10) == bool(control), "wrong control trigger")
        if control:
            key = control["arm"]
            require(key == min(cpu, key=cpu.get) and not control["void"], "wrong arm or void comparison")
            new = control["run"]
            require(len(control["tried"]) == 1 and isclose(new["scale"], 1.1 * pair[key]["scale"]),
                    "expected one 10 percent step")
            require(control["tried"][0] == dict(scale=new["scale"], cpu_seconds=new["cpu_seconds"],
                                                proved=new["test"]["proved"]), "inconsistent timing trial")
            count += verify_arm(new, key, edit, train, test)
            pair[key] = new
        f, opponent = pair["F"]["cpu_seconds"], pair[other]["cpu_seconds"]
        require(abs(f - opponent) <= f / 10 and not rec["void"][other], "CPU mismatch")
        costs[other] = dict(original=cpu, increased=control["arm"] if control else None,
                            matched_seconds={"F": f, other: opponent})
        tests["F_vs_" + other] = comparison(pair, other)
    require(tests == rec["tests"], "McNemar mismatch")
    corrected = {}
    adjusted = 0.
    for factor, key in zip((2, 1), sorted(tests, key=lambda k: tests[k]["p"])):
        p = tests[key]["p"]
        adjusted = max(adjusted, min(1., p * factor))
        corrected[key] = dict(p=p, adjusted=adjusted, rejected=adjusted <= .05)
    need = ceil(len(test) / 100)
    holds = tests["F_vs_B0"]["difference"] >= need and all(
        corrected[k]["rejected"] and v["difference"] > 0 for k, v in tests.items())
    require(corrected == rec["holm"] and rec["need"] == need and rec["holds"] == holds, "gate mismatch")
    require(count == checked["proofs"] and not checked["refused_kernel"] and not checked["refused_independent"],
            "certificate rejection or incomplete verification")
    return dict(found=rec["found"], verification=checked, comparisons=tests, holm=corrected,
                cpu=costs, need=need, holds=holds)


def main():
    sys.setrecursionlimit(20000)
    ref = check.load(str(REFERENCE))
    train, test = ([r["label"] for r in ref[k]["rows"]] for k in ("generation", "test"))
    require(len(set(train)) == len(train) == 354 and len(set(test)) == len(test) == 504
            and set(train).isdisjoint(test), "invalid reference population")
    plan = json.loads((ROOT.parents[2] / "runs/track-r-mg1.json").read_bytes())
    jobs = {j["id"]: j for j in plan["jobs"] if j["args"][0] == "null"}
    paths = {p.parent.name.removeprefix("track-r-mg1-"): str(p)
             for p in (ROOT / "raw").glob("track-r-mg1-null-*/null_*.json.gz")}
    require(set(jobs) == set(paths) == {"null-edit", "null-salt"}, "need both nulls")
    checked = check.check(list(paths.values()))
    report = {k: audit(check.load(p), jobs[k], train, test, checked[p]) for k, p in sorted(paths.items())}
    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    out = ROOT / "null_audit.json"
    if out.exists():
        require(out.read_text(encoding="utf-8") == payload, "stored report differs")
    else:
        with out.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(payload)
    print(payload)


if __name__ == "__main__":
    main()
