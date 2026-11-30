"""The typed search: predicate calculus of set.mm (setvar and class variables, distinct-variable conditions).

    python -m rsi6.tests.test_typed      (fetches set.mm by hash on first use)
"""
from __future__ import annotations

import os
import sys
import unittest

from rsi6 import fetch
from rsi6.experiments.pred_sections import dev_text, ranges
from rsi6.kernel.metamath import Database, MetamathError
from rsi6.kernel.problem import Meter
from rsi6.learner.design_x import XModel, make
from rsi6.learner.typed import TEntry, TypedXProver, entry, library_c
from rsi6.tests.test_proof import SETMM

_DB = None


def database():
    global _DB
    if _DB is None:
        if not os.path.exists(SETMM):
            fetch.fetch("setmm", quiet=True)
        text = open(SETMM).read()
        _DB = (Database.read(dev_text(text)), ranges(text))
    return _DB


def first(n: int, model, budget: float = 20000):
    db, r = database()
    lo, _ = r["dev"]
    out, events = [], []
    labels = [l for l in db.order[lo:] if db.assertions[l].kind == "p" and entry(db, l) is not None][:n]
    for label in labels:
        lib = library_c(db, db.assertions[label].index, skip=[r["kept"]])
        p = TypedXProver(db, lib, model)
        proof = p.prove(label, Meter(budget))
        out.append((label, proof))
        if proof is not None:
            events.extend((c, k, label) for c, k in p.events)
    return out, events


class TestTyped(unittest.TestCase):
    def test_every_human_proof_of_the_development_sections_is_accepted(self):
        db, r = database()
        lo, hi = r["dev"]
        labels = [l for l in db.order[lo:hi] if db.assertions[l].kind == "p"]
        self.assertEqual(len(labels), 860)
        for label in labels:
            self.assertTrue(db.verify(label))

    def test_a_variable_parses_only_as_its_type(self):
        db, _ = database()
        self.assertEqual(db.parse("class", ["x"]), ("cv", "x"))
        with self.assertRaises(MetamathError):
            db.parse("wff", ["x"])

    def test_entries_keep_types_and_distinct_variables(self):
        db, _ = database()
        e = TEntry(db, "ax-5")
        self.assertEqual(e.types, {"ph": "wff", "x": "setvar"})
        self.assertEqual(e.dvs, (("ph", "x"),))
        self.assertIsNone(entry(db, "weq"))                 # a syntax theorem, not an assertion about truth

    def test_proofs_are_accepted_by_the_kernel_and_the_model_helps(self):
        db, _ = database()
        rows, events = first(30, XModel())
        proved = [l for l, p in rows if p is not None]
        self.assertGreaterEqual(len(proved), 8)
        for label, proof in rows:
            if proof is not None:
                self.assertTrue(db.verify(label, proof))
        m = make(events)
        again, _ = first(30, m)
        self.assertGreaterEqual(sum(1 for _, p in again if p is not None), len(proved))


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    unittest.main()
