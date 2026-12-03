"""Rebuild every schedule, verify proofs and compare prefix scoring to live search."""
import argparse
import json
import sys
from pathlib import Path

from rsi6.experiments.audit_anchored_chain import check_panel, consecutive_gains
from rsi6.experiments.dev_proof_m import World
from rsi6.learner.proof_portfolio import fit_schedule


ARMS = [f"G{i}" for i in range(5)]
SEED = (("G0", 3000),)


def prefix(arms, schedule):
    used = 0
    for arm, limit in schedule:
        run = arms[arm]
        used += min(int(run["units"]), limit)
        if run["proof"] is not None and run["units"] <= limit:
            return {"units": used, "proof": run["proof"]}
    return {"units": used, "proof": None}


def validate_schedule(raw, rows, parent, generation):
    schedule = tuple(tuple(s) for s in raw)
    if (not 1 <= len(schedule) <= 2 or len({k for k, _ in schedule}) != len(schedule)
            or any(k not in ARMS[:generation + 1] or type(n) is not int or n <= 0 or n % 500 for k, n in schedule)
            or sum(n for _, n in schedule) != 3000):
        raise ValueError(f"invalid schedule in generation {generation}")
    expected = fit_schedule(rows, parent, generation) if generation else SEED
    if schedule != tuple(tuple(s) for s in expected):
        raise ValueError(f"calibration does not reproduce generation {generation}")
    for arms in rows:
        if prefix(arms, parent)["proof"] is not None and prefix(arms, schedule)["proof"] is None:
            raise ValueError("lost a previously solved calibration theorem")
    return schedule


def deltas(before, after):
    return dict(gained=sorted(after - before), lost=sorted(before - after), net=len(after) - len(before))


def summarize(rows, groups, policies, live):
    strategies = ("contextual", "global", "newest")
    solved = {name: [set() for _ in ARMS] for name in strategies}
    units = {name: [0] * len(ARMS) for name in strategies}
    oracle = [0] * len(ARMS)
    for row in rows:
        label, arms = row["label"], row["arms"]
        if live and (row["group"] != groups[label] or len(row["live"]) != len(ARMS)):
            raise ValueError(f"incorrect group or number of live runs at {label}")
        for i, policy in enumerate(policies):
            schedules = (policy["by_group"][groups[label]], policy["global"], [(ARMS[i], 3000)])
            for name, schedule in zip(strategies, schedules):
                result = prefix(arms, schedule)
                if live and name == "contextual" and row["live"][i] != result:
                    raise ValueError(f"live search differs from the archived prefix at {label}, {ARMS[i]}")
                if result["proof"] is not None:
                    solved[name][i].add(label)
                units[name][i] += result["units"]
            oracle[i] += any(arms[k]["proof"] is not None for k in ARMS[:i + 1])
    result = {name: dict(solved=[len(s) for s in solved[name]], units=units[name],
                         adjacent=[deltas(a, b) for a, b in zip(solved[name], solved[name][1:])],
                         final_vs_seed=deltas(solved[name][0], solved[name][-1]))
              for name in strategies}
    result["oracle_full_budget_union"] = oracle
    return result


def audit(path):
    world = World()
    record = json.loads(path.read_text(encoding="utf-8"))
    shadow_path = Path(__file__).resolve().parents[1] / "results/anchored_generations/shadow.json"
    shadow = json.loads(shadow_path.read_text(encoding="utf-8"))
    if not record["corpus"] == shadow["corpus"] == world.sha:
        raise ValueError("unexpected corpus")

    model_hashes = {"G0": shadow["seed_hash"]}
    development = (world.theorems[1][320:] + world.theorems[2][48:])[:128]
    if len(shadow["generations"]) != 4 or len(record["policies"]) != 5:
        raise ValueError("incomplete shadow lineage or policy history")
    for i, generation in enumerate(shadow["generations"]):
        train = [r["label"] for r in generation["train"]]
        test = [r["label"] for r in generation["audit"]]
        start = i * 32
        if (generation["parent_hash"] != model_hashes[ARMS[i]] or train != development[start:start + 16]
                or test != development[start + 16:start + 32]):
            raise ValueError("shadow lineage or training labels changed")
        model_hashes[ARMS[i + 1]] = generation["candidate_hash"]
    section = world.theorems[3]
    if len(section) <= 48 or set(development) & set(section) or len(set(section)) != len(section):
        raise ValueError("invalid disjoint target panel")
    calibration, heldout = shadow["final"], record["rows"]
    check_panel(world, calibration, section[:48], model_hashes)
    check_panel(world, heldout, section[48:], model_hashes)
    groups = {label: ("with_hyp" if world.db.assertions[label].essentials else "no_hyp") for label in section}
    with_hyp = sum(groups[label] == "with_hyp" for label in section[:48])
    if min(with_hyp, 48 - with_hyp) < 8:
        groups = dict.fromkeys(section, "all")
    if record["calibration_groups"] != {label: groups[label] for label in section[:48]}:
        raise ValueError("incorrect calibration groups")
    buckets = {group: [r["arms"] for r in calibration if groups[r["label"]] == group]
               for group in set(groups.values())}
    parents = dict.fromkeys(buckets, SEED)
    global_parent = SEED
    for i, policy in enumerate(record["policies"]):
        if set(policy["by_group"]) != set(buckets):
            raise ValueError("incorrect policy groups")
        for bucket, rows in buckets.items():
            parents[bucket] = validate_schedule(policy["by_group"][bucket], rows, parents[bucket], i)
        global_parent = validate_schedule(policy["global"], [r["arms"] for r in calibration], global_parent, i)

    calibration_scores = summarize(calibration, groups, record["policies"], live=False)
    scores = summarize(heldout, groups, record["policies"], live=True)
    changes = [d["net"] for d in scores["contextual"]["adjacent"]]
    return dict(calibration_size=len(calibration), heldout_size=len(heldout),
                calibration=calibration_scores, heldout=scores,
                success=consecutive_gains(changes) and scores["contextual"]["final_vs_seed"]["net"] > 0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    args = parser.parse_args()
    sys.setrecursionlimit(20000)
    print(json.dumps(audit(args.record), indent=2))
