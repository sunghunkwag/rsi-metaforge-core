"""Portable continuation with a gated change of momentum rule.

The digest catches accidental edits. The caller must keep case IDs stable
and supply the original retention objective whenever learning resumes.
"""
import math

from rsi6.kernel.ledger import digest
from rsi6.learner import optimizer_session as legacy, projected_momentum as opt
from rsi6.learner.optimizer_session import Batch


def _ids(keys):
    return (isinstance(keys, list) and bool(keys)
            and all(isinstance(k, str) and k.strip() for k in keys)
            and len(keys) == len(set(keys)))


def verify(record):
    if (not isinstance(record, dict) or record.get("format") != 2
            or record.get("digest") != digest({k: v for k, v in record.items() if k != "digest"})):
        raise ValueError("corrupt momentum session")
    state = record.get("state")
    if not isinstance(state, dict) or state.get("mode") not in ("plain", "project"):
        raise ValueError("missing or unsupported momentum mode")
    try:
        opt.base.parameters(state)
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("invalid optimizer state") from error
    scale = record.get("scale")
    if (type(scale) not in (float, int) or not math.isfinite(scale) or scale <= 0
            or type(record.get("generation")) is not int or record["generation"] < 0):
        raise ValueError("invalid scale or generation")
    if (not _ids(record.get("consumed")) or not _ids(record.get("retention"))
            or not set(record["retention"]).issubset(record["consumed"])):
        raise ValueError("invalid case history")


def _record(parent, state, seen, generation, decision):
    theta, velocity = opt.base.parameters(state)
    data = dict(format=2, previous=parent["digest"], generation=generation,
                state=dict(version=1, mode=state["mode"], theta=theta.tolist(),
                           velocity=velocity.tolist()), scale=parent["scale"],
                retention=list(parent["retention"]), consumed=sorted(seen), decision=decision)
    record = dict(**data, digest=digest(data))
    verify(record)
    return record


def upgrade(record):
    """Import a plain format-1 session without counting an update."""
    legacy.verify(record)
    if "mode" in record["state"]:
        raise ValueError("expected a legacy checkpoint without a mode")
    return _record(record, dict(record["state"], mode="plain"), record["consumed"],
                   record["generation"], None)


def advance(record, train: Batch, validation: Batch, guard: Batch):
    """Each loss takes (theta, mode). Rejected attempts also consume both blocks."""
    verify(record)
    if list(guard.ids) != record["retention"]:
        raise ValueError("changed retention block")
    seen = set(record["consumed"])
    fresh = set(train.ids) | set(validation.ids)
    if fresh & seen or len(fresh) != len(train.ids) + len(validation.ids):
        raise ValueError("proposal and validation require fresh, disjoint cases")
    state, decision = opt.advance(record["state"], train.loss, validation.loss, guard.loss,
                                  record["scale"], "project")
    decision.update(training=list(train.ids), validation=list(validation.ids))
    return _record(record, state, seen | fresh, record["generation"] + 1, decision)


def solve(record, start, gradient, scale, steps, project=opt.base.identity, *, batch=False):
    """Start a new task with the admitted rule. Task velocity always starts at zero."""
    verify(record)
    return opt.solve(record["state"], start, gradient, scale, steps, project, batch=batch)
