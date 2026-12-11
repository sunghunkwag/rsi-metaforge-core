"""Rebuild a proof-skeleton lineage and replay its held-out searches in order."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

from rsi6.experiments.dev_capsule_chain import search
from rsi6.experiments.dev_proof_m import World
from rsi6.experiments.dev_shape_transfer import PACKAGE
from rsi6.learner.design_x import XModel
from rsi6.learner.proof_skeletons import SkeletonBank


def observation(db, label, row, limit):
    proof, units = row["proof"], row["units"]
    if type(units) not in (int, float) or not 0 <= units <= limit or units != int(units):
        raise ValueError(f"invalid search units at {label}")
    if "cpu_seconds" in row and (not math.isfinite(row["cpu_seconds"]) or row["cpu_seconds"] < 0):
        raise ValueError(f"invalid CPU measurement at {label}")
    if proof is not None:
        if not isinstance(proof, list) or not proof or not all(isinstance(t, str) for t in proof):
            raise ValueError(f"missing explicit proof at {label}")
        if proof[0] == "(" or not db.verify(label, proof):
            raise ValueError(f"expected a kernel-checked normal proof at {label}")
    return proof, int(units)


def audit(path, *, relative=False, source=None, frozen_panel=None):
    world = World()
    record = json.loads(path.read_text(encoding="utf-8"))
    if relative and (type(record.get("relative_max_rank")) is not int or record["relative_max_rank"] != 15):
        raise ValueError("missing or incorrect relative rule rank")
    if not relative and "relative_max_rank" in record:
        raise ValueError("relative records require --relative")
    db = world.db
    end = world.kept[0][0]
    pool = [label for label in db.order[:end]
            if label in world.full.entries and db.assertions[label].kind == "p"
            and db.assertions[label].typecode == "|-"]
    start, stop = (704, 1088) if relative else (448, 704)
    if (source is None) != (frozen_panel is None):
        raise ValueError("--source and --panel must be supplied together")
    if source is not None:
        raw = source.read_text(encoding="utf-8").encode("utf-8")
        primary = json.loads(raw)
        if (not relative or frozen_panel not in ("A", "B") or record.get("frozen_panel") != frozen_panel
                or "train" in record or record.get("source_sha256") != hashlib.sha256(raw).hexdigest()
                or primary.get("relative_max_rank") != 15 or primary["corpus"] != world.sha
                or primary["budget"] != 3000 or primary["train_skeleton_budget"] != 1000
                or [r["label"] for r in primary["rows"]] != pool[704:1088]
                or record["bank_sizes"] != primary["bank_sizes"]):
            raise ValueError("fifth-study audit requires the exact frozen fourth-study lineage")
        start, stop = (1088, 1344) if frozen_panel == "A" else (1344, 1600)
        cohorts = primary["train"]
    else:
        if "source_sha256" in record or "frozen_panel" in record:
            raise ValueError("frozen-bank audit requires --source and --panel")
        cohorts = record["train"]
    training, targets = pool[256:448], pool[start:stop]
    if (record["corpus"] != world.sha or record["budget"] != 3000 or record["train_skeleton_budget"] != 1000
            or len(training) != 192 or len(targets) != stop - start
            or len(set(training + targets)) != len(training) + len(targets)
            or max(db.assertions[t].index for t in training) >= min(db.assertions[t].index for t in targets)):
        raise ValueError("incorrect corpus, budgets or chronological split")
    if (len(cohorts) != 4 or [r["label"] for r in record["rows"]] != targets
            or any(len(row["stages"]) != 5 for row in record["rows"])):
        raise ValueError("incorrect target order, cohort count or number of generations")

    bank = SkeletonBank(world, relative=relative)
    if relative:
        seed = json.loads((PACKAGE / "runs/dev-proof-p-chain.json").read_text(encoding="utf-8"))
        if seed["set.mm sha256"] != world.sha:
            raise ValueError("incorrect source model corpus")
        model = XModel.from_state(seed["generations"]["M3"]["model_state"])
    sizes, solved, units = [], [], []
    control = set()
    control_units = 0
    for row in record["rows"]:
        witness, cost = observation(db, row["label"], row["control"], 3000)
        if relative and search(db, world.library(row["label"]), row["label"], model, 3000) != row["control"]:
            raise ValueError(f"fixed M3 control differs at {row['label']}")
        if witness is not None:
            control.add(row["label"])
        control_units += cost

    training_sources = []
    for stage in range(5):
        if stage:
            cohort = cohorts[stage - 1]
            if [r["label"] for r in cohort] != training[(stage - 1) * 48:stage * 48]:
                raise ValueError(f"incorrect training labels or order at G{stage}")
            admitted = []
            sources = {"skeleton": 0, "m3": 0}
            for row in cohort:
                label = row["label"]
                witness, cost = observation(db, label, row, 3000)
                prefix, sk_cost = bank.prove(label, limit=1000)
                if row["skeleton_units"] != sk_cost or sk_cost > cost:
                    raise ValueError(f"incorrect training prefix at {label}")
                expected_source = "skeleton" if prefix is not None else ("m3" if witness is not None else None)
                if relative and prefix is None:
                    fallback = search(db, world.library(label), label, model, 3000 - sk_cost)
                    if (fallback["proof"], sk_cost + fallback["units"]) != (witness, cost):
                        raise ValueError(f"M3 fallback differs at {label}")
                if (row["source"] != expected_source
                        or (prefix is not None and (witness != prefix or cost != sk_cost))):
                    raise ValueError(f"training source or witness differs at {label}")
                if witness is not None:
                    sources[expected_source] += 1
                    admitted.append((label, witness))
            for label, witness in admitted:
                bank.add(label, witness)
            training_sources.append(sources)
        sizes.append(len(bank))
        success, total = set(), 0
        for row in record["rows"]:
            label, run = row["label"], row["stages"][stage]
            witness, cost = observation(db, label, run, 3000)
            if bank.prove(label, limit=3000) != (witness, cost):
                raise ValueError(f"skeleton witness or units differ on {label} at G{stage}")
            if stage and label in solved[-1]:
                prev = row["stages"][stage - 1]
                if witness != prev["proof"] or cost != prev["units"]:
                    raise ValueError(f"previous witness or cost changed at {label}, G{stage}")
            if witness is not None:
                success.add(label)
            total += cost
        solved.append(success)
        units.append(total)

    if sizes != record["bank_sizes"]:
        raise ValueError("archived and reconstructed bank sizes differ")
    report = dict(solved=[len(s) for s in solved], units=units, control_solved=len(control),
                  control_units=control_units,
                  adjacent=[dict(gained=sorted(b - a), lost=sorted(a - b)) for a, b in zip(solved, solved[1:])],
                  final_vs_control=dict(gained=sorted(solved[-1] - control), lost=sorted(control - solved[-1])))
    if report != record["summary"]:
        raise ValueError("archived summary differs from independently reconstructed results")
    return dict(targets=len(targets), bank_sizes=sizes, training_sources=training_sources,
                retained=[len(a & b) for a, b in zip(solved, solved[1:])], **report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--relative", action="store_true", help="replay the relative-rule study and M3 searches")
    parser.add_argument("--source", type=Path, help="check the exact frozen fourth-study training record")
    parser.add_argument("--panel", choices=("A", "B"), help="require the selected fifth-study panel")
    parser.add_argument("record", type=Path)
    sys.setrecursionlimit(20000)
    args = parser.parse_args()
    print(json.dumps(audit(args.record, relative=args.relative, source=args.source, frozen_panel=args.panel), indent=2))
