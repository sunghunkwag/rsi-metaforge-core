"""Design w: shapes, the observers' counts, the consensus, and the search they bound, against set.mm.

    python -m rsi6.tests.test_design_w      (fetches set.mm by hash on first use)
"""
from __future__ import annotations

import json
import math
import sys
import unittest

import numpy as np

from rsi6.kernel.problem import Meter
from rsi6.learner.design_w import FIT_NONE, OBSERVERS, SIZES, GuidedProver, Model, fit, skeleton
from rsi6.learner.prover import Entry, Library
from rsi6.tests.test_proof import database


def first_pass(model, limit: int, budget: float, learn: bool = True):
    """The first ``limit`` theorems of the pool, one attempt each, the library the axioms and what was proved."""
    db = database()
    lib, rows, n = Library(), [], 0
    for label in db.order:
        a = db.assertions[label]
        if a.typecode != "|-":
            continue
        e = Entry(db, label)
        if a.kind == "a":
            lib.add(e)
            continue
        if n >= limit:
            break
        n += 1
        meter = Meter(budget)
        prover = GuidedProver(db, lib, model)
        proof = prover.prove(label, meter)
        ok = proof is not None and db.verify(label, proof)
        rows.append((label, ok, meter.used, tuple(proof or ())))
        if ok:
            if learn:
                model.learn(prover.events)
            lib.add(e)
    return rows


class TestShapes(unittest.TestCase):
    def test_skeleton_keeps_constructors_and_tells_open_from_fixed(self):
        t = ("wi", ("wb", "ph", "ps"), ("wi", "ph", 7))
        self.assertEqual(skeleton(t, {}, 0), "wi")
        self.assertEqual(skeleton(t, {}, 1), ("wi", "wb", "wi"))
        self.assertEqual(skeleton(t, {}, 2), ("wi", ("wb", "*", "*"), ("wi", "*", "?")))
        self.assertEqual(skeleton(t, {7: ("wn", "ch")}, 2), ("wi", ("wb", "*", "*"), ("wi", "*", "wn")))

    def test_fit_counts_agreeing_constructors(self):
        goal = ("wi", ("wb", "*", "*"), ("wi", "*", "*"))
        self.assertEqual(fit(goal, "*"), 0)                                   # a bare variable fits anything
        self.assertEqual(fit(goal, ("wi", "*", "*")), 1)
        self.assertEqual(fit(goal, ("wi", "*", ("wi", "*", "*"))), 2)
        self.assertEqual(fit(goal, ("wi", ("wb", "*", "*"), ("wi", "*", "*"))), 3)

    def test_fit_refuses_what_cannot_unify(self):
        goal = ("wi", ("wb", "*", "*"), "*")
        self.assertEqual(fit(goal, ("wi", ("wn", "*"), "*")), FIT_NONE)       # a different constructor
        self.assertEqual(fit(goal, ("wi", "*", ("wn", "*"))), FIT_NONE)       # a variable of the theorem is fixed
        self.assertEqual(fit(("wi", "?", "*"), ("wi", ("wn", "*"), "*")), 1)  # an open variable is not


class TestModel(unittest.TestCase):
    def codes(self, n):
        return {o: np.zeros(n, dtype=np.intp) for o in OBSERVERS}

    def test_nothing_learned_is_uniform(self):
        for m in (Model(), Model(use=())):
            c = m.costs(self.codes(8), "^c", 8)
            self.assertTrue(np.allclose(c, 3.0))
        m = Model()
        self.assertTrue(np.allclose(m.ratio("fit"), 0.0))

    def test_what_proofs_use_becomes_cheap(self):
        m = Model()
        codes = self.codes(8)
        codes["fit"] = np.array([FIT_NONE] * 7 + [3], dtype=np.intp)
        for _ in range(20):
            m.learn([(codes, "^c", 7)])
        r = m.ratio("fit")
        self.assertGreater(r[3], 0.0)
        self.assertLess(r[FIT_NONE], 0.0)
        c = m.costs(codes, "^c", 8)
        self.assertLess(c[7], 3.0)
        self.assertGreater(c[0], 3.0)
        self.assertEqual(int(np.argmin(c)), 7)

    def test_costs_are_a_distribution_above_the_floor(self):
        m = Model(floor=0.0)
        codes = self.codes(16)
        codes["hyps"] = np.arange(16, dtype=np.intp) % SIZES["hyps"]
        m.learn([(codes, (2, 1), 5)])
        c = m.costs(codes, (2, 1), 16)
        self.assertAlmostEqual(float(np.sum(2.0 ** -c)), 1.0, places=9)
        self.assertTrue(np.all(Model().costs(self.codes(1), "^c", 1) >= 0.5))

    def test_a_model_handed_on_is_the_same_model(self):
        m = Model()
        codes = self.codes(6)
        codes["age"] = np.arange(6, dtype=np.intp)
        m.learn([(codes, (1, 0), 2), (codes, "^h", 0)])
        again = Model.from_state(m.state())
        self.assertEqual(again.events, 2)
        for ctx in ((1, 0), "^h", "^c"):
            self.assertTrue(np.allclose(m.costs(codes, ctx, 6), again.costs(codes, ctx, 6)))
        self.assertEqual(m.state(), again.state())


class TestSearch(unittest.TestCase):
    def test_every_proof_is_accepted_and_the_meter_holds(self):
        rows = first_pass(Model(), limit=60, budget=20000)
        proved = [r for r in rows if r[1]]
        self.assertGreaterEqual(len(proved), 40)
        for label, ok, used, proof in rows:
            self.assertLessEqual(used, 20001)
            if ok:
                self.assertTrue(database().verify(label, list(proof)))

    def test_the_search_is_deterministic(self):
        self.assertEqual(first_pass(Model(), 40, 5000), first_pass(Model(), 40, 5000))

    def test_a_frozen_model_does_not_change(self):
        m = Model()
        first_pass(m, 30, 5000)
        before = json_state(m)
        first_pass(m, 30, 5000, learn=False)
        self.assertEqual(before, json_state(m))

    def test_the_cost_of_a_proof_is_what_its_steps_cost(self):
        db = database()
        lib = Library()
        for label in ("ax-mp", "ax-1", "ax-2", "ax-3"):
            lib.add(Entry(db, label))
        prover = GuidedProver(db, lib, Model(use=()))
        self.assertIsNotNone(prover.prove("mp2", Meter(20000)))
        per_step = [max(0.5, math.log2(len(codes["fit"]))) for codes, _, _ in prover.events]   # 0.5: the floor
        self.assertAlmostEqual(prover.bits, sum(per_step), places=6)


def json_state(m: Model) -> str:
    return json.dumps(m.state(), sort_keys=True)


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    unittest.main()
