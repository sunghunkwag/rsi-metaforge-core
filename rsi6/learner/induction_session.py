"""Carry an acquired split program to new tasks with a fixed retention check.

Episodes are named support/query pairs of supervised arrays. The program
sees only anonymous cut statistics, even when tasks have different schemas.
The caller owns the data and must not relabel previously used rows as new.
"""
import numpy as np

from rsi6.kernel.ledger import digest
from rsi6.learner import recursive_induction as induction


def _episode(task):
    x, y = induction._arrays(*task["support"])
    q, t = induction._arrays(*task["query"])
    if (not len(x) or not len(q) or x.shape[1] != q.shape[1] or y.shape[1] != t.shape[1]
            or np.any(y < 0) or np.any(y > 1) or np.any(t < 0) or np.any(t > 1)):
        raise ValueError("incompatible task or targets outside [0, 1]")
    return x, y, q, t


def _key(arrays):
    return digest([a.tolist() for a in arrays])


def _pack(learner, guards, seen, parent, decision):
    result = dict(version=1, learner=learner, guards=guards, seen=sorted(seen),
                  previous=parent, decision=decision)
    return dict(**result, digest=digest(result))


def start(guards, *, learner=None):
    """Bind the retention data by content, leaving private observations outside the record."""
    if not guards:
        raise ValueError("empty retention set")
    old = induction.start() if learner is None else learner
    keys = {name: _key(_episode(task)) for name, task in guards.items()}
    return _pack(old, keys, set(keys.values()), None, None)


def verify(record):
    if record.get("version") != 1 or record.get("digest") != digest(
            {k: v for k, v in record.items() if k != "digest"}):
        raise ValueError("changed induction session")


def acquire(record, x, y, q):
    """Train from scratch using only the current learning program and supplied examples."""
    verify(record)
    model, _ = induction.induce(record["learner"]["policy"], x, y)
    return induction.predict(model, q)


def advance(record, train, validation, guards):
    """Compare the inherited and founder builders on the exact same observations.

    Only the inherited builder is eligible. Always persist the returned record.
    A rejection consumes the attempted cases and leaves the previous program in use.
    """
    verify(record)
    old = record["learner"]
    retained = {k: _episode(v) for k, v in guards.items()}
    if {k: _key(v) for k, v in retained.items()} != record["guards"]:
        raise ValueError("changed retention tasks")
    ids = list(train) + list(validation)
    if (not train or not validation or len(ids) != len(set(ids))
            or set(ids).intersection(set(guards) | set(old["consumed"]))):
        raise ValueError("supply distinct unused task IDs")
    tasks = {k: _episode(v) for k, v in {**train, **validation}.items()}
    keys = {_key(v) for v in tasks.values()}
    if len(keys) != len(ids) or keys.intersection(record["seen"]):
        raise ValueError("repeated task content")
    evidence = []
    for k in train:
        x, y, q, t = tasks[k]
        _, trace = induction.induce(old["policy"], x, y, feedback=(q, t))
        evidence.extend(trace)
    if not evidence:
        raise ValueError("the new tasks contained no branching decisions")
    tape = np.vstack([m for m, _ in evidence]), np.concatenate([v for _, v in evidence])

    def loss(policy, arrays):
        x, y, q, t = arrays
        model, _ = induction.induce(policy, x, y)
        return float(np.square(induction.predict(model, q)-t).sum(axis=1).mean())

    def evaluate(policy):
        return (np.mean([loss(policy, tasks[k]) for k in validation]),
                np.mean([loss(policy, data) for data in retained.values()]))

    args = old, list(train), list(validation), tape, evaluate
    child, decision = induction.advance(*args)
    _, baseline = induction.advance(*args, fixed_builder=True)
    decision.update(counterfactual=baseline, evidence=_key(tape))
    return _pack(child, record["guards"], keys.union(record["seen"]), record["digest"], decision)
