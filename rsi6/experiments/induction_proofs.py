"""Chronological root decisions and fresh searches on Track A's G7 training section.

Only the first 240 attempted theorems contribute witnesses. A single verified
library is then frozen. No proof, new axiom or search state from a later
attempt enters that library. Candidate features never include labels.
"""
from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from rsi6.experiments import dev_countermodels as stage, independent_check, pred_sections
from rsi6.kernel.ledger import digest
from rsi6.kernel.problem import Meter
from rsi6.learner import countermodels as cm, countermodels_mm as mm, design_x as design


TRAIN = 240
FEATURES = tuple(sorted(design.CAND)) + tuple(sorted(design.GOAL))


def matrix(codes, n):
    """Each row is in the candidate library's original order, before ranking."""
    return np.column_stack([np.broadcast_to(codes[key], (n,)) for key in FEATURES]).astype(float)


class Guide(design.XModel):
    """Use the same uniform exploration mass and bit floor as Design X."""

    def __init__(self, predict):
        super().__init__()
        self.predict = predict

    def costs(self, codes, ctx, n):
        values = np.asarray(self.predict(matrix(codes, n)), dtype=float)
        if (values.shape != (n,) or not np.isfinite(values).all()
                or np.any(values < 0) or np.any(values > 1)):
            raise ValueError("expected one probability per candidate")
        total = values.sum()
        weights = values / total if total else np.full(n, 1. / n)
        return np.maximum(self.floor, -np.log2((1 - self.eps) * weights + self.eps / n))


def _verify(db, checker, library, label, proof):
    if not proof or not db.verify(label, proof) or not checker.verify(label, proof):
        raise ValueError(f"unverified proof of {label}")
    for step in proof:
        rule = db.assertions.get(step)
        if rule is not None and rule.typecode == "|-" and step not in library.entries:
            raise ValueError(f"rule outside the available library in {label}")


def _invent(db, library):
    statements = mm.statements(db, library.entries)
    if len(statements) != len(library.entries):
        raise ValueError("incomplete semantic library")
    interps, _ = cm.find(mm.signature(db), statements, cap=stage.CAP)
    if not interps:
        raise ValueError("no valid countermodel tables")
    return mm.Filter(db, interps)


@lru_cache(maxsize=1)
def _world():
    text, sha = stage.setmm_text()
    bounds = pred_sections.boundaries(text)
    # Stop before the original panel. Neither checker needs any further section.
    lo = pred_sections.count_before(text, bounds["pred_start"])
    pool_end = pred_sections.count_before(text, bounds["pool_end"])
    prefix = text[:bounds["sections"][1]]
    db = stage.Database.read(prefix)
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "train.mm"
        path.write_bytes(prefix.encode())
        checker = independent_check.Database(path)
    if db.order != checker.order:
        raise ValueError("checker ordering mismatch")
    # Only explicitly submitted witnesses can be checked.
    for label, assertion in db.assertions.items():
        assertion.proof = checker.asr[label]["proof"] = None

    archive = json.loads((Path(stage.RAW) / "gen_S.json").read_bytes())
    if archive["set.mm sha256"] != sha or archive["arm"] != "S" or archive["stage"] != "gen":
        raise ValueError("wrong source archive")
    library = stage.base_library(db, {"kept": (pool_end, lo)})
    filt = _invent(db, library)
    train, probes, rows, verified = [], [], {}, {}
    for label, assertion, entry in stage.typed_theorems(db, lo, len(db.order)):
        if entry is None:
            continue
        if len(train) == TRAIN:
            if assertion.kind == "p":
                probes.append(label)
            continue
        if assertion.kind == "p":
            train.append(label)
            proof = archive["proofs"].get(label)
            if proof is None:
                continue
            _verify(db, checker, library, label, proof)
            verified[label] = proof
            # Build before adding this theorem, using the exact root context of TypedXProver.
            prover = mm.CMProver(db, library, design.XModel(), record=True)
            ctx = ("^h" if assertion.essentials else "^c", 0)
            candidates, _, _, codes = prover._ordered(entry.concl, {}, ctx)
            names = [item.label for item in candidates]
            if len(names) > 1 and proof[-1] in names:
                rows[label] = (matrix(codes, len(names)), names.index(proof[-1]), names)
        stage.add(library, entry, filt)
        if not filt.interps:
            filt = _invent(db, library)

    if len(probes) != 114 or set(probes).intersection(library.entries):
        raise ValueError("wrong chronological boundary")
    states = [it.state() for it in filt.interps]
    info = dict(train_labels=train, probe_labels=probes, features=list(FEATURES), setmm_sha256=sha,
                train_witnesses=len(verified), witnesses_sha256=digest(verified),
                examples=len(rows), library_size=len(library.entries),
                library_sha256=digest(list(library.entries)), interpretations_sha256=digest(states))
    return db, checker, library, tuple(filt.interps), rows, info


def load():
    """Return copies of the training matrices, chosen indices, names and provenance."""
    return deepcopy(_world()[-2:])


def prove(predict, labels, budget):
    """Charge each theorem its own unification meter. Only static inputs are cached.

    As in Track A, meter.used includes the failed charge on budget exhaustion.
    A syntax symbol outside the filter's known language disables pruning for that
    query rather than fitting its meaning to any evaluation statement.
    """
    db, checker, library, interps, _, info = _world()
    labels = list(labels)
    if (not labels or len(labels) != len(set(labels)) or not set(labels) <= set(info["probe_labels"])
            or not np.isfinite(budget) or budget <= 0):
        raise ValueError("expected distinct probe labels and a positive finite budget")
    result = {}
    guide = Guide(predict)
    for label in labels:
        statement = mm.statement(db, label)
        use = [it for it in interps if statement is not None and it.covers(statement.constructors)]
        meter = Meter(budget)
        # Recording makes _ordered compute codes even without a fixed observer list.
        prover = mm.CMProver(db, library, guide, interps=use, record=True, check_new=False)
        proof = prover.prove(label, meter)
        if proof is not None:
            proof = list(proof)
            _verify(db, checker, library, label, proof)
        result[label] = dict(proof=proof, units=meter.used)
    return result
