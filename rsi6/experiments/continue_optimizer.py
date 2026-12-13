"""Resume the self-applied optimizer without selecting a checkpoint by probe score."""
import argparse
import hashlib
from itertools import combinations
import json
from pathlib import Path
from time import process_time

import numpy as np

from rsi6.experiments import dev_recursive_optimizer as run, optimizer_stream as source
from rsi6.experiments import optimizer_reading as stats, paired, transfer_reading
from rsi6.experiments.resume_latent_stream import save_new
from rsi6.kernel.ledger import digest
from rsi6.learner import recursive_optimizer as opt


FOLDER = run.FOLDER
END = 16
IDS = "7068f20eb4f0ea70da4e2f673aece1da60ddd796b60c78c0be48cd1b3f5ad9a7"
ARMS = ("recursive", "ordinary", "length")


def files():
    guards = [Path(__file__), FOLDER / "CONTINUATION.md", FOLDER / "rules.json"]
    return {**run.fingerprints(), **{p.name: hashlib.sha256(
        p.read_text(encoding="utf-8").encode()).hexdigest() for p in guards}}


def read_record(path):
    data = json.loads(path.read_bytes())
    if digest({k: v for k, v in data.items() if k != "digest"}) != data["digest"]:
        raise ValueError("invalid checkpoint digest")
    return data


def length_control(parent, batch, validation, guard, length):
    theta, _ = opt.parameters(parent)
    grad = opt.derivative(batch, theta)
    size = np.linalg.norm(grad)
    delta = -grad * (length / size) if size else np.zeros_like(theta)
    proposal = theta + delta
    old, new = validation(theta), validation(proposal)
    past, retained = guard(theta), guard(proposal)
    if not np.isfinite([old, new, past, retained]).all():
        raise ValueError("invalid validation")
    keep = new < old - 1e-12 and retained <= past + 1e-12
    state = dict(version=1, theta=proposal.tolist(), velocity=delta.tolist()) if keep else dict(parent)
    return state, dict(before=old, after=new, retention_before=past, retention_after=retained,
                       proposed=proposal.tolist(), accepted=keep, requested_length=float(length))


def resume_panel(history, ids, original):
    def tasks(keys):
        return source.Curve([history[k][-60:] for k in keys])

    if len(ids) != 2 * END + 1 or len(set(sum(ids, []))) != sum(map(len, ids)):
        raise ValueError("reused source or missing wave")
    scale = original["scale"]
    states = {a: list(original["states"][a]) for a in ARMS[:2]}
    logs = {a: list(original["logs"][a]) for a in ARMS[:2]}
    states["length"], logs["length"] = [opt.initial()], []
    times = {a: [] for a in ARMS}
    if any(len(states[a]) != 9 or len(logs[a]) != 8 for a in ARMS[:2]):
        raise ValueError("expected every checkpoint through G8")
    start = process_time()
    guard = tasks(ids[0])
    setup = process_time() - start
    for g in range(1, END + 1):
        start = process_time()
        batch, validation = tasks(ids[2*g-1]), tasks(ids[2*g])
        setup += process_time() - start
        if g > stats.GENERATIONS:
            for a in run.rotate(ARMS[:2], g):
                parent = states[a][-1]
                (child, record), elapsed = run.timed(
                    lambda: opt.advance(parent, batch, validation, guard, scale, arm=a), 8)
                states[a].append(child)
                logs[a].append(record)
                times[a].append(elapsed)
        proposal = logs["recursive"][g - 1]["proposed"]
        length = np.linalg.norm(np.subtract(proposal, states["recursive"][g - 1]["theta"]))
        (child, record), elapsed = run.timed(
            lambda: length_control(states["length"][-1], batch, validation, guard, length), 8)
        states["length"].append(child)
        logs["length"].append(record)
        times["length"].append(elapsed)
    return dict(states=states, logs=logs, scale=scale, setup_cpu=setup, update_cpu=times)


def fit():
    primary = read_record(FOLDER / "rules.json")
    if primary["code"] != run.fingerprints():
        raise ValueError("original code changed")
    history, info = source.load(END)
    if (info["ids_sha256"] != IDS or info["manifest"] != primary["source"]["manifest"]
            or any(keys[:17] != primary["source"]["ids"][p] for p, keys in info["ids"].items())):
        raise ValueError("changed training stream")
    panels = {p: resume_panel(history, keys, primary["panels"][p]) for p, keys in info["ids"].items()}
    payload = dict(panels=panels, parent_digest=primary["digest"], source=info, code=files())
    return dict(**payload, digest=digest(payload))


def comparisons(early, late):
    trajectory = np.array(early["recursive"] + late["recursive"])
    if trajectory.ndim != 2 or len(trajectory) != 17 or not np.isfinite(trajectory).all():
        raise ValueError("incomplete trajectory")
    pairs = {f"G{g}-G{g-1}": trajectory[g] - trajectory[g-1] for g in range(9, END+1)}
    pairs.update(late=trajectory[-1]-trajectory[8], endpoint=trajectory[-1]-trajectory[0],
                 ordinary=trajectory[-1]-late["ordinary"][-1],
                 accelerated=trajectory[-1]-early["accelerated"][-1],
                 length8=trajectory[8]-late["length"][0], length16=trajectory[-1]-late["length"][1])
    delta = np.column_stack(list(pairs.values()))
    if not np.isfinite(delta).all():
        raise ValueError("invalid control outcome")
    raw = transfer_reading._sign_flips(delta)
    return {k: dict(gain=float(v.mean()), p=float(p), wins=int(np.sum(v > stats.EPSILON)),
                    losses=int(np.sum(v < -stats.EPSILON))) for (k, v), p in zip(pairs.items(), raw)}


def reading(early, late):
    tests = {}
    for p in stats.PANELS:
        for d in stats.DOMAINS:
            row = comparisons(early["scores"][p][d], late[p][d])
            tests.update({f"{p}/{d}/{k}": v for k, v in row.items()})
    family = {"prior/" + k: row["p"] for k, row in early["reading"]["holm"].items()}
    family.update({k: row["p"] for k, row in tests.items()})
    if len(family) != 588:
        raise ValueError("unexpected family size")
    adjusted = paired.holm(family)
    for k, row in tests.items():
        row.update(adjusted[k])

    def group(domains):
        def passed(key, corrected):
            rows = [tests[f"{p}/{d}/{key}"] for p in stats.PANELS for d in domains]
            return all(x["gain"] > stats.EPSILON and (not corrected or x["rejected"]) for x in rows)
        out = {}
        for label, correction in (("positive", False), ("significant", True)):
            flags = [passed(f"G{g}-G{g-1}", correction) for g in range(9, END+1)]
            longest, window = stats._window(flags)
            out[label] = dict(longest=longest, window=[v+8 for v in window] if window else None,
                              continued=longest >= 2 and passed("late", correction),
                              comparisons={key: passed(key, correction) for key in
                                           ("late", "endpoint", "ordinary", "length8", "length16", "accelerated")})
        return out
    groups = [(d,) for d in stats.DOMAINS] + list(combinations(stats.PRIMARY, 2)) + [stats.PRIMARY]
    return dict(holm=adjusted, comparisons=tests, groups={"+".join(ds): group(ds) for ds in groups})


def evaluate(frozen):
    early = json.loads((FOLDER / "scores.json").read_bytes())
    if (early["fit_digest"] != frozen["parent_digest"] or frozen["code"] != files()
            or frozen["digest"] != digest({k: v for k, v in frozen.items() if k != "digest"})):
        raise ValueError("invalid continuation lineage")
    classes, ci = run.cold_classes.load()
    allocations, ai = run.cold_allocation.load()
    if digest(ci) != run.CLASSES or digest(ai) != run.ALLOCATION:
        raise ValueError("probe changed")
    scores, accuracy, times, decisions = {}, {}, {}, {}
    for p in stats.PANELS:
        tasks = {d: run.Classification(*row[:3]) for d, row in classes[p].items()}
        scores[p] = {d: {a: [] for a in ARMS} for d in stats.DOMAINS}
        accuracy[p] = {d: {a: [] for a in ARMS} for d in tasks}
        times[p], decisions[p] = ({a: [] for a in ARMS} for _ in range(2))
        for g in range(8, END+1):
            for a in run.rotate(ARMS, g):
                if (g == 8 and a != "length") or (8 < g < END and a == "length"):
                    continue
                state = frozen["panels"][p]["states"][a][g]
                outcome, elapsed = run.timed(
                    lambda: run.acquire(state, a, tasks, allocations[p], source.STEPS), 3)
                values, rates, selected = run.outcomes(outcome, classes[p], allocations[p])
                times[p][a].append(elapsed)
                decisions[p][a].append(selected)
                for d, row in values.items():
                    scores[p][d][a].append(row)
                for d, rate in rates.items():
                    accuracy[p][d][a].append(rate)
    return dict(scores=scores, accuracy=accuracy, decisions=decisions, cpu=times,
                reading=reading(early, scores), fit_digest=frozen["digest"], primary_digest=digest(early))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("fit", "score"))
    parser.add_argument("--frozen", type=Path, default=FOLDER / "continuation.json")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("choose a new path")
    save_new(args.out, fit() if args.stage == "fit" else evaluate(read_record(args.frozen)))
