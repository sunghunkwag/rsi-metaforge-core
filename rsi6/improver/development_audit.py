"""Replay the recorded development decision, without loading any builder.

    python -m rsi6.improver.development_audit --plan PLAN FILE [FILE ...]

This checks recorded CPU accounting, not the provenance of measurements. A
positive development result is exploratory and cannot certify a sealed gate.
"""
import argparse
import json
from math import ceil, comb, isfinite
from pathlib import Path
import re
import sys

from rsi6.experiments.pred_sections import boundaries
from rsi6.improver import check, panels
from rsi6.improver.screen_audit import B0 as BASE
from rsi6.kernel.metamath import Database


ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / ("results/track_r/run01_20261214/raw/runner_partial/"
                    "track-r-p0-calibration-reproduce/reproduce/reproduce.json")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def populations():
    reference = check.load(str(REFERENCE))
    train, test = ([r["label"] for r in reference[k]["rows"]] for k in ("generation", "test"))
    text = panels.setmm_text()
    db = Database.read(text[:boundaries(text)["pool_end"]])
    pool = panels._readable(db, 0, len(db.order))
    registered = json.loads((ROOT / "registry/track_r.json").read_bytes())["panels"]["development"]
    for name, labels in (("train_part", train), ("pool", pool), ("screening_panel", test)):
        require(panels.labels_digest(labels) == registered[name]["sha256"], "changed " + name)
    require(len(train) == 354 and len(pool) == 1620 and len(test) == 504
            and len(set(train + pool + test)) == len(train + pool + test),
            "overlapping or incomplete populations")
    return train, set(train + pool), test


def coverage(block):
    rows = block["rows"]
    require(all(type(r["proved"]) is bool and 0 <= r["units"] < float("inf") for r in rows),
            "invalid outcome or units")
    require(sum(r["units"] for r in rows) == block["units"], "wrong unit total")
    solved = [r["label"] for r in rows if r["proved"]]
    proofs = block["proofs"]
    require(len(solved) == len(proofs) == block["proved"] and set(solved) == set(proofs)
            and all(isinstance(p, list) and p for p in proofs.values()), "proof coverage mismatch")
    return len(solved)


def verify_arm(run, name, data):
    train, allowed, test = data
    scale, chain, final = run["scale"], run["generations"], run["test"]
    require(len(chain) == (1 if name == "QF" else 3), "wrong generation count")
    cpu, count = 0., 0
    for stage in chain:
        rows, n = stage["rows"], stage["theorems"]
        first = [r["label"] for r in rows[:n]]
        failed = [r["label"] for r in rows[:n] if not r["proved"]]
        retries = [r["label"] for r in rows[n:]]
        require(len(set(first)) == n and allowed.issuperset(first)
                and retries == failed[:len(retries)]
                and all(r["try"] == (1 if i < n else 2) for i, r in enumerate(rows)), "invalid curriculum")
        allowance = 20000 * len(train) * scale
        require(stage["allowance"] == allowance and stage["units"] <= allowance + 1
                and (not rows or stage["units"] - rows[-1]["units"] < allowance), "training budget")
        if name == "B0":
            require(first == train and not retries and all(r["units"] <= 20000 * scale + int(not r["proved"])
                                                         for r in rows), "changed baseline")
        count += coverage(stage)
        require(stage["cpu_seconds"] >= 0 and stage["builder_cpu_seconds"] >= 0, "negative CPU")
        cpu += stage["cpu_seconds"] + stage["builder_cpu_seconds"]
    cpu += final["cpu_seconds"]
    require(0 < final["cpu_seconds"] and isfinite(cpu) and round(cpu, 2) == run["cpu_seconds"], "CPU total")
    require(final["of"] == len(test) and [r["label"] for r in final["rows"]] == test, "wrong test labels")
    budget = (20000 / (3 if name == "QF" else 1)) * scale
    require(all(r["units"] <= budget + int(not r["proved"]) for r in final["rows"]), "test budget")
    return count + coverage(final)


def matched(arms, other, control):
    pair = {k: arms[k] for k in ("F", other)}
    cpu = {k: run["cpu_seconds"] for k, run in pair.items()}

    def inside():
        return abs(cpu["F"] - cpu[other]) <= .10 * cpu["F"]

    if inside():
        require(control is None, "unnecessary CPU control")
        return pair, False
    cheaper = min(cpu, key=cpu.get)
    require(control and control["arm"] == cheaper, "missing or incorrect CPU control")
    trials, run = control["tried"], control["run"]
    require(1 <= len(trials) <= 20, "wrong trial count")
    scale = pair[cheaper]["scale"]
    for trial in trials:
        scale *= 1.1
        require(not inside() and trial["scale"] == scale, "skipped first match or wrong scale")
        cpu[cheaper] = trial["cpu_seconds"]
        require(0 < cpu[cheaper] < float("inf") and 0 <= trial["proved"] <= 504, "invalid trial")
    require(trial == dict(scale=run["scale"], cpu_seconds=run["cpu_seconds"], proved=run["test"]["proved"]),
            "last trial differs from compared run")
    void = not inside()
    require(control["void"] is void and (not void or len(trials) == 20), "incorrect CPU stop")
    pair[cheaper] = run
    return pair, void


def comparison(pair, other):
    a, b = (set(pair[k]["test"]["proofs"]) for k in ("F", other))
    won, lost = len(a - b), len(b - a)
    n = won + lost
    p = min(1., 2 * sum(comb(n, i) for i in range(min(won, lost) + 1)) / (2 ** n))
    return dict(a=len(a), b=len(b), gained=won, lost=lost, difference=won-lost, p=p)


def _verify(rec, data, checked):
    require(rec.get("stage") == "development" and rec["base"] == BASE and rec["generations"] == 3
            and re.fullmatch("[a-f0-9]{64}", rec["found"]), "wrong development job")
    arms, controls = rec["arms"], rec["controls"]
    require(set(arms) == {"F", "B0", "QF"} and set(controls) <= {"B0", "QF"}, "unexpected arms")
    count = 0
    for name, run in arms.items():
        require(run["scale"] == (3 if name == "QF" else 1), "initial scale")
        count += verify_arm(run, name, data)
    tests, void, cpu = {}, {}, {}
    for other in ("B0", "QF"):
        control = controls.get(other)
        pair, void[other] = matched(arms, other, control)
        if control:
            count += verify_arm(control["run"], control["arm"], data)
        cpu[other] = {k: v["cpu_seconds"] for k, v in pair.items()}
        tests["F_vs_" + other] = comparison(pair, other)
    require(tests == rec["tests"] and void == rec["void"], "McNemar or void mismatch")
    corrected, adjusted = {}, 0.
    for factor, key in zip((2, 1), sorted(tests, key=lambda k: tests[k]["p"])):
        p = tests[key]["p"]
        adjusted = max(adjusted, min(1., p * factor))
        corrected[key] = dict(p=p, adjusted=adjusted, rejected=adjusted <= .05)
    need = ceil(len(data[2]) / 100)
    holds = not any(void.values()) and tests["F_vs_B0"]["difference"] >= need and all(
        corrected[k]["rejected"] and v["difference"] > 0 for k, v in tests.items())
    require(corrected == rec["holm"] and rec["need"] == need and rec["holds"] is holds, "decision mismatch")
    require(checked["proofs"] == count and not checked["refused_kernel"] and not checked["refused_independent"],
            "incomplete or rejected certificates")
    return dict(stage="development", found=rec["found"], verification=checked, comparisons=tests,
                holm=corrected, cpu=cpu, void=void, need=need, holds=holds)


def check_plan(plan, records):
    """Bind a complete set of candidate results to the frozen development jobs."""
    expected = []
    for job in plan["jobs"]:
        args = job["args"]
        if args[0] != "development":
            continue
        require(job["module"] == "rsi6.improver.run" and len(args) == 9
                and args[1] == "--found" and args[3:8] == ["--base", BASE, "--gens", "3", "--out"],
                "unexpected development protocol")
        expected.append(args[2])
    actual = [r["found"] for r in records]
    require(expected and len(expected) == len(set(expected)) and sorted(expected) == sorted(actual),
            "development outputs differ from the plan")


def audit(paths, *, plan=None):
    """Check all submitted records together. Return decisions only after both checkers accept."""
    paths = [str(p) for p in paths]
    require(paths and len(set(paths)) == len(paths), "expected distinct record paths")
    records = {path: check.load(path) for path in paths}
    require(all(r.get("stage") == "development" for r in records.values()), "development records only")
    if plan is not None:
        check_plan(json.loads(Path(plan).read_bytes()), records.values())
    data = populations()
    checked = check.check(paths)
    return {p: _verify(r, data, checked[p]) for p, r in records.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path)
    parser.add_argument("files", nargs="+")
    args = parser.parse_args()
    print(json.dumps(audit(args.files, plan=args.plan), indent=2, sort_keys=True))


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    main()
