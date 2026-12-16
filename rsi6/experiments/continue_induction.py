"""Test a learned procedure as the builder of its own descendants."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from rsi6.experiments import dev_recursive_induction as first, induction_pool
from rsi6.experiments import continued_induction_reading as stats
from rsi6.kernel.ledger import digest
from rsi6.learner import recursive_induction as core


POOL = "1ab6537bfb34bf78aabf8e06b2b5bab55ebe79dd77e339cc3430393132289f6a"
START = "55d42af68bb5aaca0c7b109e082e1387c51dd18dd55fc3b46dd2a3c7265b83e3"
FOLDER = first.FOLDER


def files():
    extra = ("experiments/continue_induction.py", "experiments/continued_induction_reading.py",
             "experiments/induction_pool.py", "results/recursive_induction/CONTINUATION.md")
    return {**first.fingerprints(), **{
        k: hashlib.sha256((first.ROOT/k).read_text(encoding="utf-8").encode()).hexdigest()
        for k in extra}}


def data():
    parent = first.read_fit(FOLDER / "fit.json")
    examples, source, old = first.source()
    rows, meta = induction_pool.load()
    if (parent["digest"] != START or digest(meta) != POOL or parent["split"] != old
            or parent["source"] != source or set(rows).intersection(
                source["train_labels"] + source["probe_labels"])):
        raise ValueError("wrong lineage or reused theorem")
    keys = meta["train_labels"]
    for k in keys:
        x, choice, names = rows[k]
        other = [j for j in range(len(x)) if j != choice]
        negatives = sorted(other, key=lambda j: digest(["alternative", k, names[j]]))[:8]
        examples[k] = x[[choice]*8 + negatives], np.repeat([1., 0.], 8)
    split = dict(old, train=[keys[i:i+80] for i in range(0, 800, 100)],
                 valid=[keys[i+80:i+100] for i in range(0, 800, 100)],
                 guide={p: keys[800+j::2] for j, p in enumerate(first.stats.PANELS)})
    return parent, examples, meta, split


def fit():
    parent, examples, meta, split = data()
    states = {a: [rows[-1]] for a, rows in parent["states"].items()}
    logs = {a: [] for a in states}
    for train, valid in zip(split["train"], split["valid"]):
        folds = [first.stack(examples, train[j::5]) for j in range(5)]
        evaluate = first.gate(examples, split, valid)
        for a in ("full", "ordinary", "reset"):
            base = states[a][-1] if a != "reset" else core.start()
            start = first.process_time()
            tape = core.evidence(base["policy"], folds)
            cpu = first.process_time()-start
            for arm in (("full", "same_evidence") if a == "full" else (a,)):
                start = first.process_time()
                child, log = core.advance(base, train, valid, tape, evaluate, fixed_builder=arm != "full")
                log.update(build_cpu=first.process_time()-start, trace_cpu=cpu,
                           tape_digest=first.tape_hash(tape))
                states[arm].append(child)
                logs[arm].append(log)
        x, y = (logs[a][-1] for a in ("full", "same_evidence"))
        if x["parent"] != y["parent"] or x["tape_digest"] != y["tape_digest"]:
            raise ValueError("unequal evidence")
        states = json.loads(json.dumps(states, allow_nan=False))
    record = dict(parent=START, code=files(), source=meta, split=split, states=states, logs=logs)
    return dict(**record, digest=digest(record))


def guide(rule, examples, keys, limit):
    tree, _ = core.induce(rule, *first.stack(examples, keys[:27]), limit=limit)
    x, y = first.stack(examples, keys[27:])
    errors = np.square(core.predict(tree, x)[:, 0]-y).reshape(-1, 16).mean(axis=1)
    return dict(scores=(-errors).tolist(), tree=tree)


def read_fit(path):
    record = json.loads(path.read_bytes())
    if (record["digest"] != digest({k: v for k, v in record.items() if k != "digest"})
            or record["parent"] != START or record["code"] != files()):
        raise ValueError("changed fit record")
    return record


def score(record):
    parent, examples, meta, split = data()
    initial = json.loads((FOLDER / "scores.json").read_bytes())
    targets, info = first.transfer.load()
    if (initial["fit_digest"] != START or initial["inputs"] != info or record["source"] != meta
            or record["split"] != split or digest(info) != first.TARGETS):
        raise ValueError("wrong frozen linkage")
    rules = {f"G{i}": s["policy"] for i, s in enumerate(record["states"]["full"], 4)}
    rules.update({a: v[-1]["policy"] for a, v in record["states"].items() if a != "full"})
    rules.update(frozen=None, skills=None)
    arms = list(rules)
    raw, scores, cpu = ({p: {} for p in first.stats.PANELS} for _ in range(3))
    for j, p in enumerate(first.stats.PANELS):
        for k, d in enumerate((*first.stats.DOMAINS, "guide")):
            units = first.BUDGET if d == "proof" else core.CUTS

            def evaluate(a, limit):
                rule = rules[a]
                if d == "proof":
                    support = split["final"]
                    if a == "skills":
                        support = sum(parent["split"]["train"] + split["train"], []) + support
                    result = first.timed(lambda: first.proof_search(
                        rule, examples, support, split["probes"][p], limit), 1)
                elif d == "guide":
                    result = first.timed(lambda: guide(rule, examples, split["guide"][p], limit), 40)
                else:
                    result = first.timed(lambda: first.classification(rule, targets[p][d], limit), 40)
                return dict(**result, arm=a)

            runs, cache = {}, {}
            if d != "guide":
                for a in ("G4", "frozen"):
                    runs[a] = dict(**initial["raw"][p][d][a], origin="original/"+a)
                    cache[digest(rules[a])] = a
            offset = (5*j+3*k) % len(arms)
            for a in arms[offset:]+arms[:offset]:
                if a in runs:
                    continue
                key = digest(rules[a])
                if a == "skills" and d == "proof":
                    runs[a] = evaluate(a, units)
                elif key in cache:
                    runs[a] = dict(runs[cache[key]], arm=a, origin=cache[key])
                else:
                    runs[a] = evaluate(a, units)
                    cache[key] = a
            raw[p][d] = runs
            scores[p][d] = dict(full=[runs[f"G{i}"]["scores"] for i in range(4, 13)],
                                **{a: [runs[a]["scores"]] for a in first.stats.CONTROLS})
            pairs = [(f"G{i}", f"G{i-1}") for i in range(5, 13)] + [
                ("G12", a) for a in first.stats.CONTROLS]
            cpu[p][d] = {a+"/"+b: first.match(runs[a], runs[b], evaluate, units) for a, b in pairs}
    return dict(fit_digest=record["digest"], original_digest=digest(initial), raw=raw, matched=cpu,
                reading=stats.reading(scores, initial["reading"]["holm"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("fit", "score"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--fit", type=Path, default=FOLDER / "continuation.json")
    args = parser.parse_args()
    if args.out.exists():
        parser.error("choose a new output file")
    result = fit() if args.stage == "fit" else score(read_fit(args.fit))
    first.save_new(args.out, result)
    print(result.get("digest", result.get("fit_digest")))
