"""Grow a bank of checked proof skeletons and measure transfer to later theorems."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

from rsi6.experiments.dev_capsule_chain import search
from rsi6.experiments.dev_proof_m import World
from rsi6.experiments.dev_shape_transfer import PACKAGE
from rsi6.learner.design_x import XModel
from rsi6.learner.proof_skeletons import SkeletonBank


BUDGET = 3000
TRAIN_SKELETON_BUDGET = 1000


def panel(world, *, relative=False, frozen_panel=None):
    db = world.db
    labels = [name for name in db.order[:world.kept[0][0]]
              if name in world.full.entries and db.assertions[name].kind == "p"
              and db.assertions[name].typecode == "|-"]
    start, stop = (704, 1088) if relative else (448, 704)
    if frozen_panel is not None:
        if not relative or frozen_panel not in ("A", "B"):
            raise ValueError("a frozen panel must be A or B with relative patterns enabled")
        start, stop = (1088, 1344) if frozen_panel == "A" else (1344, 1600)
    train, test = labels[256:448], labels[start:stop]
    if (len(train) != 192 or len(test) != stop - start or len(set(train + test)) != len(train) + len(test)
            or db.assertions[train[-1]].index >= db.assertions[test[0]].index):
        raise ValueError("incomplete, overlapping or nonchronological panel")
    return train, test


def skeleton_attempt(bank, db, label, limit):
    proof, units = bank.prove(label, limit=limit)
    if not 0 <= units <= limit or int(units) != units:
        raise ValueError(f"invalid skeleton meter for {label}")
    if proof is not None and (not proof or not db.verify(label, proof)):
        raise ValueError(f"invalid skeleton proof for {label}")
    return dict(proof=proof, units=int(units))


def admit(bank, cohort):
    for row in cohort:
        if row["proof"] is not None:
            bank.add(row["label"], row["proof"])


def train_bank(world, model, train, *, relative=False):
    bank = SkeletonBank(world, relative=relative)
    cohorts, sizes = [], [len(bank)]
    for start in range(0, len(train), 48):
        cohort = []
        for label in train[start:start + 48]:
            result = skeleton_attempt(bank, world.db, label, TRAIN_SKELETON_BUDGET)
            spent = result["units"]
            source = "skeleton"
            if result["proof"] is None:
                result = search(world.db, world.library(label), label, model, BUDGET - spent)
                result["units"] = int(result["units"]) + spent
                source = "m3" if result["proof"] is not None else None
            cohort.append(dict(label=label, source=source, skeleton_units=spent, **result))
        admit(bank, cohort)
        cohorts.append(cohort)
        sizes.append(len(bank))
        print(f"Froze G{len(cohorts)} with {len(bank)} skeletons.", flush=True)
    return cohorts, sizes


def summarize(rows):
    sets = [{r["label"] for r in rows if r["stages"][g]["proof"] is not None} for g in range(5)]
    control = {r["label"] for r in rows if r["control"]["proof"] is not None}
    return dict(solved=list(map(len, sets)), control_solved=len(control),
                units=[sum(r["stages"][g]["units"] for r in rows) for g in range(5)],
                control_units=sum(int(r["control"]["units"]) for r in rows),
                adjacent=[dict(gained=sorted(b - a), lost=sorted(a - b)) for a, b in zip(sets, sets[1:])],
                final_vs_control=dict(gained=sorted(sets[-1] - control), lost=sorted(control - sets[-1])))


def run(*, relative=False, source=None, frozen_panel=None):
    world = World()
    seed = json.loads((PACKAGE / "runs/dev-proof-p-chain.json").read_text(encoding="utf-8"))
    if seed["set.mm sha256"] != world.sha:
        raise ValueError("M3 and development corpus hash mismatch")
    model = XModel.from_state(seed["generations"]["M3"]["model_state"])
    if (source is None) != (frozen_panel is None):
        raise ValueError("--source and --panel must be supplied together")
    train, test = panel(world, relative=relative, frozen_panel=frozen_panel)
    if source is None:
        cohorts, sizes = train_bank(world, model, train, relative=relative)
    else:
        raw = source.read_text(encoding="utf-8").encode("utf-8")
        primary = json.loads(raw)
        cohorts, sizes = primary["train"], primary["bank_sizes"]
        expected = [train[i:i + 48] for i in range(0, 192, 48)]
        if (primary.get("relative_max_rank") != 15 or primary["corpus"] != world.sha
                or primary["budget"] != BUDGET or primary["train_skeleton_budget"] != TRAIN_SKELETON_BUDGET
                or [r["label"] for r in primary["rows"]] != panel(world, relative=True)[1]
                or [[r["label"] for r in cohort] for cohort in cohorts] != expected):
            raise ValueError("incorrect frozen primary lineage")

    bank = SkeletonBank(world, relative=relative)
    rows = [dict(label=label, stages=[]) for label in test]
    for g in range(5):
        if g:
            admit(bank, cohorts[g - 1])
        if len(bank) != sizes[g]:
            raise ValueError(f"could not reconstruct generation {g}")
        for row in rows:
            label = row["label"]
            attempt = skeleton_attempt(bank, world.db, label, BUDGET)
            if g and row["stages"][-1]["proof"] is not None and row["stages"][-1] != attempt:
                raise ValueError(f"lost a proof or changed its cost at G{g} for {label}")
            row["stages"].append(attempt)
        print(f"Verified G{g} on {len(rows)} targets.", flush=True)
    for row in rows:
        label = row["label"]
        row["control"] = search(world.db, world.library(label), label, model, BUDGET)
    record = dict(corpus=world.sha, budget=BUDGET, train_skeleton_budget=TRAIN_SKELETON_BUDGET,
                  bank_sizes=sizes, train=cohorts, rows=rows, summary=summarize(rows))
    if relative:
        record["relative_max_rank"] = 15
    if source is not None:
        del record["train"]
        record["source_sha256"] = hashlib.sha256(raw).hexdigest()
        record["frozen_panel"] = frozen_panel
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--relative", action="store_true", help="learn recency-relative patterns on the fourth panel")
    parser.add_argument("--source", type=Path, help="load training proofs from the frozen fourth relative record")
    parser.add_argument("--panel", choices=("A", "B"), help="score the selected fifth-study panel without fitting")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f"output exists: {args.out}")
    sys.setrecursionlimit(20000)
    record = run(relative=args.relative, source=args.source, frozen_panel=args.panel)
    with args.out.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(record, out, allow_nan=False, separators=(",", ":"))
        out.write("\n")
