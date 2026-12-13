"""Score the archived fourth and fifth studies without starting new proof searches."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

from rsi6.experiments import dev_forecast_blends, dev_residual_curriculum
from rsi6.experiments.audit_skeleton_transfer import observation
from rsi6.experiments.dev_proof_m import World
from rsi6.experiments.dev_skeleton_transfer import admit, panel, summarize
from rsi6.learner.proof_skeletons import SkeletonBank


def endpoint(solved, smape):
    """G0 is an empty bank. Only transitions starting at G1 or later count."""
    if (len(solved) != 5 or len(smape) != 5
            or any(type(n) is not int or n < 0 for n in solved)
            or any(not math.isfinite(s) or s < 0 for s in smape)):
        raise ValueError("expected five valid proof counts and five finite sMAPE scores")
    joint = [solved[i + 1] > solved[i] and smape[i + 1] < smape[i] for i in (1, 2, 3)]
    consecutive = joint[1] and (joint[0] or joint[2])
    return dict(smape=smape, eligible_joint_transitions=joint,
                success=consecutive and solved[-1] > solved[0] and smape[-1] < smape[0])


def checked(path, replay):
    # JSON serializes frequency specifications (horizon, period) as lists.
    if json.loads(path.read_text(encoding="utf-8")) != json.loads(json.dumps(replay, allow_nan=False)):
        raise ValueError(f"replay differs from {path.name}")
    return replay


def proof_records(directory):
    world = World()
    raw = dev_forecast_blends.artifact_bytes(directory / "relative.json")
    source = json.loads(raw)
    train, _ = panel(world, relative=True)
    if [[row["label"] for row in block] for block in source["train"]] != [
            train[start:start + 48] for start in range(0, 192, 48)]:
        raise ValueError("unexpected proof training cohorts")
    bank = SkeletonBank(world, relative=True)
    sizes, sources = [len(bank)], []
    for cohort in source["train"]:
        counts = {"skeleton": 0, "m3": 0}
        for row in cohort:
            proof, _ = observation(world.db, row["label"], row, 3000)
            if proof is not None:
                counts[row["source"]] += 1
        admit(bank, cohort)
        sizes.append(len(bank))
        sources.append(counts)
    reports = {}
    for name, stem in ((None, "relative"), ("A", "frozen-proof-a"), ("B", "frozen-proof-b")):
        record = json.loads((directory / f"{stem}.json").read_text(encoding="utf-8"))
        _, expected = panel(world, relative=True, frozen_panel=name)
        if (record.get("frozen_panel") != name or record["corpus"] != world.sha
                or record["relative_max_rank"] != 15 or record["bank_sizes"] != sizes
                or record["budget"] != 3000 or record["train_skeleton_budget"] != 1000
                or [r["label"] for r in record["rows"]] != expected):
            raise ValueError(f"incorrect cohort or proof parameters in {stem}")
        if name and ("train" in record or record.get("source_sha256") != hashlib.sha256(raw).hexdigest()):
            raise ValueError(f"incorrect source lineage in {stem}")
        for row in record["rows"]:
            if len(row["stages"]) != 5:
                raise ValueError("incomplete proof trajectory")
            for attempt in [row["control"], *row["stages"]]:
                observation(world.db, row["label"], attempt, 3000)
            for old, new in zip(row["stages"], row["stages"][1:]):
                if old["proof"] is not None and old != new:
                    raise ValueError(f"lost or changed proof at {row['label']}")
        summary = summarize(record["rows"])
        if summary != record["summary"]:
            raise ValueError(f"incorrect proof counts or costs in {stem}")
        report = dict(targets=len(expected), bank_sizes=sizes, training_sources=sources,
                      retained=summary["solved"][:-1], **summary)
        reports[name] = checked(directory / f"{stem}-audit.json", report)
    return reports


def run(directory):
    proofs = proof_records(directory)
    blends = directory / "forecast-blends.json"
    policies = directory / "residual-policies.json"
    fourth = checked(blends, dev_forecast_blends.run())
    checked(policies, dev_residual_curriculum.fit(blends))
    forecast = checked(directory / "residual-panels.json",
                       dev_residual_curriculum.score(policies, ["first", "second"]))
    proof = proofs[None]
    discovery = dict(proof_targets=proof["targets"], solved=proof["solved"],
                     m3_solved=proof["control_solved"], series=len(fourth["test_labels"]),
                     **endpoint(proof["solved"], fourth["scores"]))
    panels = {}
    for name, frequency_panel in (("A", "first"), ("B", "second")):
        proof = proofs[name]
        sample = forecast["panels"][frequency_panel]
        panels[name] = dict(proof_targets=proof["targets"], solved=proof["solved"],
                            m3_solved=proof["control_solved"], series=sample["size"],
                            residual=endpoint(proof["solved"], sample["residual"]["scores"]),
                            frozen_blend=endpoint(proof["solved"], sample["fourth"]["scores"]))
    return dict(eligible=["G1->G2", "G2->G3", "G3->G4"], fourth=discovery, fifth=panels,
                replicated=all(panel["residual"]["success"] for panel in panels.values()),
                frozen_blend_replicated=all(panel["frozen_blend"]["success"] for panel in panels.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f"output exists: {args.out}")
    sys.setrecursionlimit(20000)
    result = run(args.directory)
    with args.out.open("x", encoding="utf-8", newline="\n") as output:
        json.dump(result, output, allow_nan=False, indent=2)
        output.write("\n")
