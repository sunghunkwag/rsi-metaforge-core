"""Design x: its primitives, the conditional logit, the observers the improver chooses, and the search, against set.mm.

    python -m rsi6.tests.test_design_x      (fetches set.mm by hash on first use)
"""
from __future__ import annotations

import json
import math
import sys
import unittest

import numpy as np

from rsi6.kernel.problem import Meter
from rsi6.learner.design_x import (CAND, GOAL, SIZE, XModel, XProver, Record, fit, grammar, heldout, make, select,
                                   slot_code, width)
from rsi6.learner.prover import Entry, Library
from rsi6.tests.test_proof import database


def first_pass(model, limit: int, budget: float):
    """The first ``limit`` theorems of the pool, one attempt each, the library the axioms and what was proved;
    the model is never changed. Returns the rows and the events of the accepted proofs."""
    db = database()
    lib, rows, events, n = Library(), [], [], 0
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
        prover = XProver(db, lib, model, record=True)
        proof = prover.prove(label, meter)
        ok = proof is not None and db.verify(label, proof)
        rows.append((label, ok, meter.used, tuple(proof or ())))
        if ok:
            events.extend((c, k, label) for c, k in prover.events)
            lib.add(e)
    return rows, events


def planted(n_events: int, seed: int = 0):
    """Events in which the candidate used is the one whose ``fit2`` is 3, among ten with random primitives."""
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n_events):
        n = 10
        codes = {p: rng.integers(0, CAND[p], n).astype(np.intp) for p in CAND}
        for g in GOAL:
            codes[g] = int(rng.integers(0, GOAL[g]))
        codes["fit2"] = np.where(codes["fit2"] == 3, 0, codes["fit2"])
        k = int(rng.integers(0, n))
        codes["fit2"][k] = 3
        out.append((codes, k, f"t{i % 37}"))
    return out


class TestGrammar(unittest.TestCase):
    def test_the_grammar_is_singles_and_pairs(self):
        g = grammar()
        self.assertEqual(len(g), len(CAND) + len(CAND) * (len(CAND) - 1) // 2 + len(CAND) * len(GOAL))
        self.assertEqual(len(set(g)), len(g))
        for spec in g:
            self.assertIn(spec[0], CAND)                      # every observer sees the candidate
            self.assertEqual(width(spec), math.prod(SIZE[p] for p in spec))

    def test_slots_are_in_range(self):
        for ctx in (("^h", 0), ("^c", 0), ((1, 0), 1), ((3, 2), 4), ((3, 7), 9)):
            self.assertTrue(0 <= slot_code(ctx) < GOAL["slot"])


class TestModel(unittest.TestCase):
    def test_no_observers_is_uniform(self):
        codes = {p: np.zeros(8, dtype=np.intp) for p in CAND}
        codes.update({g: 0 for g in GOAL})
        self.assertTrue(np.allclose(XModel().costs(codes, None, 8), 3.0))

    def test_fit_finds_the_planted_preference(self):
        rec = Record(planted(200))
        w = fit(rec.subset(np.ones(rec.n, dtype=bool)), [("fit2",)], 1.0)[("fit2",)]
        self.assertEqual(int(np.argmax(w)), 3)

    def test_selection_adds_what_the_record_supports_and_stops(self):
        rec = Record(planted(200))
        specs, chosen = select(rec, gain=2.0)
        self.assertTrue(any("fit2" in s for s in specs))
        self.assertLess(len(specs), 10)                       # noise is not added
        self.assertTrue(all(c["heldout_gain_scored"] > 2.0 for c in chosen))
        self.assertGreater(heldout(rec, specs, 1.0), heldout(rec, [], 1.0))

    def test_nothing_to_learn_from_adds_nothing(self):
        rng = np.random.default_rng(1)
        ev = planted(120, seed=1)
        ev = [(c, int(rng.integers(0, 10)), t) for c, _, t in ev]   # the used candidate at random
        self.assertEqual(make(ev).specs, [])

    def test_costs_are_a_distribution_above_the_floor(self):
        m = make(planted(150))
        m.floor = 0.0
        codes, _, _ = planted(1, seed=5)[0]
        c = m.costs(codes, None, 10)
        self.assertAlmostEqual(float(np.sum(2.0 ** -c)), 1.0, places=9)

    def test_a_model_handed_on_is_the_same_model(self):
        m = make(planted(150))
        again = XModel.from_state(json.loads(json.dumps(m.state())))
        codes, _, _ = planted(1, seed=7)[0]
        self.assertTrue(np.allclose(m.costs(codes, None, 10), again.costs(codes, None, 10), atol=1e-5))
        self.assertEqual(again.specs, m.specs)


class TestSearch(unittest.TestCase):
    def test_every_proof_is_accepted_and_the_meter_holds(self):
        rows, events = first_pass(XModel(), limit=60, budget=20000)
        proved = [r for r in rows if r[1]]
        self.assertGreaterEqual(len(proved), 40)
        self.assertGreater(len(events), len(proved))
        for label, ok, used, proof in rows:
            self.assertLessEqual(used, 20001)
            if ok:
                self.assertTrue(database().verify(label, list(proof)))

    def test_the_search_is_deterministic(self):
        self.assertEqual(first_pass(XModel(), 40, 5000)[0], first_pass(XModel(), 40, 5000)[0])

    def test_a_model_from_proofs_keeps_its_proofs_cheap_and_is_frozen(self):
        _, events = first_pass(XModel(), 60, 20000)
        m = make(events)
        self.assertTrue(m.specs)
        before = json.dumps(m.state(), sort_keys=True)
        rows, _ = first_pass(m, 60, 20000)
        self.assertEqual(before, json.dumps(m.state(), sort_keys=True))
        self.assertGreaterEqual(sum(1 for r in rows if r[1]), 40)

    def test_the_cost_of_a_proof_is_what_its_steps_cost(self):
        db = database()
        lib = Library()
        for label in ("ax-mp", "ax-1", "ax-2", "ax-3"):
            lib.add(Entry(db, label))
        prover = XProver(db, lib, XModel())
        self.assertIsNotNone(prover.prove("mp2", Meter(20000)))
        per_step = [max(0.5, math.log2(len(codes["fit2"]))) for codes, _ in prover.events]   # 0.5: the floor
        self.assertAlmostEqual(prover.bits, sum(per_step), places=6)


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    unittest.main()
