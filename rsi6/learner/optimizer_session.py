"""Portable state for an open-ended sequence of independently checked edits.

A caller supplies fresh problem identities and loss callables, never a table
of desired coefficients. The record detects accidental corruption and reuse
of named cases. It cannot detect a caller relabelling a repeated example.
"""
from dataclasses import dataclass
import math
from typing import Callable

from rsi6.kernel.ledger import digest
from rsi6.learner import recursive_optimizer as opt


@dataclass(frozen=True)
class Batch:
    ids: tuple[str, ...]
    loss: Callable

    def __post_init__(self):
        if (not isinstance(self.ids, tuple) or not self.ids or not callable(self.loss)
                or any(not isinstance(k, str) or not k.strip() for k in self.ids)
                or len(set(self.ids)) != len(self.ids)):
            raise ValueError("expected unique case IDs and a learning-curve loss")


def _record(state, scale, retention, seen, generation, previous, decision):
    theta, velocity = opt.parameters(state)
    if not math.isfinite(scale) or scale <= 0:
        raise ValueError("invalid outer scale")
    data = dict(format=1, state=dict(version=1, theta=theta.tolist(), velocity=velocity.tolist()),
                scale=float(scale), retention=list(retention), consumed=sorted(seen),
                generation=generation, previous=previous, decision=decision)
    return {**data, "digest": digest(data)}


def start(guard, scale):
    """Fix a retention block once. Keep its inputs outside of the JSON checkpoint."""
    return _record(opt.initial(), scale, guard.ids, guard.ids, 0, None, None)


def verify(record):
    if (record.get("format") != 1 or record.get("digest") != digest(
            {k: v for k, v in record.items() if k != "digest"})):
        raise ValueError("corrupt optimizer session")
    opt.parameters(record["state"])
    if not set(record["retention"]).issubset(record["consumed"]):
        raise ValueError("lost retention identities")


def advance(record, train, validation, guard):
    """Advance exactly one generation. A rejected proposal consumes its cases."""
    verify(record)
    if list(guard.ids) != record["retention"]:
        raise ValueError("changed retention block")
    previous = set(record["consumed"])
    fresh = set(train.ids) | set(validation.ids)
    if len(fresh) != len(train.ids) + len(validation.ids) or fresh & previous:
        raise ValueError("proposal and validation require fresh, disjoint cases")
    child, decision = opt.advance(record["state"], train.loss, validation.loss, guard.loss,
                                  record["scale"])
    decision.update(training=list(train.ids), validation=list(validation.ids))
    return _record(child, record["scale"], guard.ids, previous | fresh, record["generation"] + 1,
                   record["digest"], decision)
