"""Trace induction on the released Track A prefix and blind downstream acquisition."""
import argparse
import hashlib
import json
from pathlib import Path
from time import process_time

import numpy as np

from rsi6.experiments import induction_proofs as proofs, induction_transfer as transfer
from rsi6.experiments import induction_reading as stats
from rsi6.experiments.resume_latent_stream import save_new
from rsi6.kernel.ledger import digest
from rsi6.learner import recursive_induction as core


ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "results/recursive_induction"
SOURCE = "be32126b8a1061761bdbb6e70900996537810bb4987737be7e1f9c5cc77e0dfc"
TARGETS = "d14575ddf79bf22bf9ecfbaae0db50694f2ebf95437aa35955e1b59ad7d7a32c"
BUILDERS = ("full", "ordinary", "reset", "same_evidence")
BUDGET = 1000
FILES = ("learner/recursive_induction.py", "experiments/induction_proofs.py",
         "experiments/induction_transfer.py", "experiments/induction_reading.py",
         "experiments/dev_recursive_induction.py", "experiments/paired.py",
         "experiments/optimizer_reading.py", "learner/countermodels.py",
         "learner/countermodels_mm.py", "learner/design_x.py",
         "results/recursive_induction/PLAN.md")


def fingerprints():
    return {name: hashlib.sha256((ROOT / name).read_text(encoding="utf-8").encode()).hexdigest()
            for name in FILES}


def source():
    rows, info = proofs.load()
    if digest(info) != SOURCE or len(rows) != 175:
        raise ValueError("changed proof prefix")
    keys = [k for k in info["train_labels"] if k in rows]
    split = dict(train=[keys[i:i+20] for i in range(0, 80, 20)],
                 support=keys[80:96], guard=keys[96:108],
                 valid=[keys[i:i+10] for i in range(108, 148, 10)], final=keys[148:])
    order = sorted(info["probe_labels"], key=lambda k: digest(["induction-v1", k]))
    split["probes"] = {p: order[i::2] for i, p in enumerate(stats.PANELS)}
    examples = {}
    for key in keys:
        x, chosen, names = rows[key]
        # Eight alternatives per proof. The chosen action has equal total mass.
        others = [i for i in range(len(x)) if i != chosen]
        negatives = sorted(others, key=lambda j: digest(["alternative", key, names[j]]))[:8]
        if len(negatives) != 8:
            raise ValueError("too few alternative inferences")
        examples[key] = x[[chosen]*8 + negatives], np.repeat([1., 0.], 8)
    return examples, info, split


def stack(examples, keys):
    return tuple(np.concatenate(rows) for rows in zip(*(examples[k] for k in keys)))


def gate(examples, split, valid):
    support = stack(examples, split["support"])
    targets = [stack(examples, keys) for keys in (valid, split["guard"])]

    def evaluate(rule):
        tree, _ = core.induce(rule, *support)
        return [float(np.square(core.predict(tree, x)[:, 0]-y).mean()) for x, y in targets]
    return evaluate


def tape_hash(tape):
    return digest([hashlib.sha256(np.ascontiguousarray(x, dtype="<f8").tobytes()).hexdigest()
                   for x in tape])


def fit():
    examples, info, split = source()
    states = {a: [core.start()] for a in BUILDERS}
    logs = {a: [] for a in BUILDERS}
    for i, (train, valid) in enumerate(zip(split["train"], split["valid"])):
        folds = [stack(examples, train[j::5]) for j in range(5)]
        parent = states["full"][-1]
        evaluate = gate(examples, split, valid)
        # The counterfactual uses the actual parent's observations, bit for bit.
        for a in ("full", "ordinary", "reset"):
            base = core.start() if a == "reset" else states[a][-1]
            begin = process_time()
            tape = core.evidence(base["policy"], folds)
            recorded = process_time() - begin
            for arm in (("full", "same_evidence") if a == "full" else (a,)):
                begin = process_time()
                result, log = core.advance(base, train, valid, tape, evaluate,
                                           fixed_builder=(arm != "full"))
                log.update(build_cpu=process_time()-begin, trace_cpu=recorded,
                           tape_digest=tape_hash(tape))
                states[arm].append(result)
                logs[arm].append(log)
        alternative = logs["same_evidence"][-1]
        step = logs["full"][-1]
        if (alternative["parent"] != digest(parent) or step["tape_digest"] != alternative["tape_digest"]
                or (i == 0 and alternative["proposal"] != step["proposal"])):
            raise ValueError("counterfactual mismatch")
        # Restore JSON data at every generation, including rejected steps.
        states = json.loads(json.dumps(states, allow_nan=False))
    record = dict(code=fingerprints(), source=info, split=split, states=states, logs=logs)
    return dict(**record, digest=digest(record))


def read_fit(path):
    data = json.loads(path.read_bytes())
    if (digest({k: v for k, v in data.items() if k != "digest"}) != data["digest"]
            or data["code"] != fingerprints()):
        raise ValueError("changed learner or checkpoints")
    return data


def classification(policy, task, limit):
    x, y, q, truth = task
    tree, _ = core.induce(policy, x, np.eye(3)[y], limit=limit)
    predicted = core.predict(tree, q)
    return dict(scores=(-np.square(predicted - np.eye(3)[truth]).sum(axis=1)).tolist(),
                correct=int(np.count_nonzero(predicted.argmax(axis=1) == truth)),
                probabilities=predicted.tolist(), tree=tree)


def proof_search(policy, examples, guide_ids, labels, budget):
    tree, _ = core.induce(policy, *stack(examples, guide_ids))
    results = proofs.prove(lambda x: core.predict(tree, x)[:, 0], labels, budget)
    return dict(scores=[int(results[k]["proof"] is not None) for k in labels],
                results=results, tree=tree)


def timed(fn, repeats):
    start = process_time()
    for _ in range(repeats):
        result = fn()
    return dict(**result, cpu=(process_time()-start)/repeats)


def match(one, two, evaluate, units):
    """Increase only the cheaper useful budget. Never select by outcome."""
    small, big = sorted((one, two), key=lambda r: r["cpu"])
    if small["cpu"]*1.15 >= big["cpu"]:
        return dict(status="within", matched=True)
    arm = small["arm"]
    attempts = []
    current = units
    while current < 2*units:
        current = min(2*units, current + max(1, current//10))
        result = evaluate(arm, current)
        cost = result["cpu"]
        attempts.append([current, cost])
        if abs(cost/big["cpu"] - 1) <= .10:
            return dict(status="extra", arm=arm, attempts=attempts, matched=True, result=result)
        if cost > 1.1*big["cpu"]:
            break
    return dict(status="units_only", matched=False, arm=arm, attempts=attempts)


def score(fit):
    examples, info, split = source()
    panels, inputs = transfer.load()
    if fit["source"] != info or fit["split"] != split or digest(inputs) != TARGETS:
        raise ValueError("unexpected evaluation partition")
    rules = {f"G{i}": row["policy"] for i, row in enumerate(fit["states"]["full"])}
    rules.update({k: row[-1]["policy"] for k, row in fit["states"].items() if k != "full"})
    rules.update(frozen=None, skills=None)
    keys = list(rules)
    raw, scores, matched = ({p: {} for p in stats.PANELS} for _ in range(3))
    for j, panel in enumerate(stats.PANELS):
        for k, domain in enumerate(stats.DOMAINS):
            units = BUDGET if domain == "proof" else core.CUTS

            def evaluate(arm, budget):
                if domain == "proof":
                    support = split["final"]
                    if arm == "skills":
                        support = sum(split["train"], []) + support
                    result = timed(lambda: proof_search(rules[arm], examples, support,
                                                        split["probes"][panel], budget), 1)
                else:
                    result = timed(lambda: classification(rules[arm], panels[panel][domain], budget), 40)
                return dict(**result, arm=arm)

            offset = (j*5 + k*3) % len(keys)
            runs = {a: evaluate(a, units) for a in keys[offset:]+keys[:offset]}
            raw[panel][domain] = runs
            scores[panel][domain] = dict(full=[runs[f"G{g}"]["scores"] for g in range(5)],
                                         **{a: [runs[a]["scores"]] for a in stats.CONTROLS})
            pairs = [(f"G{i}", f"G{i-1}") for i in range(1, 5)] + [("G4", a) for a in stats.CONTROLS]
            matched[panel][domain] = {a+"/"+b: match(runs[a], runs[b], evaluate, units)
                                      for a, b in pairs}
    reading = stats.reading(scores)
    return dict(fit_digest=fit["digest"], inputs=inputs, raw=raw, matched=matched, reading=reading)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("fit", "score"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--fit", type=Path, default=FOLDER / "fit.json")
    args = parser.parse_args()
    if args.out.exists():
        parser.error("choose an unused output path")
    report = fit() if args.stage == "fit" else score(read_fit(args.fit))
    save_new(args.out, report)
    print(report.get("digest", report.get("fit_digest")))
