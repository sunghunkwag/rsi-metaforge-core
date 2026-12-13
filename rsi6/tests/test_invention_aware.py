"""Track A, attempt 4 (instruction 34): design x with the primitive ``inv`` (whether a candidate is a step the system
invented). The grammar, the improver on synthetic records (with no invented candidate it is design x's improver; with
invented candidates that the record prefers it can choose an observer of ``inv``), the model's state, and on the proof
form: with a model that holds no observer of ``inv`` the search is design x's search (fetches set.mm by hash on first
use).

    python -m rsi6.tests.test_invention_aware
"""
from __future__ import annotations

import sys
import unittest

import numpy as np

from rsi6.learner import design_x as X
from rsi6.learner import design_xi as XI


def synthetic(n_events=120, n_cands=8, seed=0, invented=False, prefer_invented=False):
    """Events (codes, k, theorem) with random primitives; the chosen candidate is the one with the best ``fit2``, or
    with ``prefer_invented`` the invented one."""
    rng = np.random.default_rng(seed)
    events = []
    for e in range(n_events):
        codes = {p: rng.integers(0, XI.CAND[p], size=n_cands).astype(np.intp) for p in X.CAND}
        codes["inv"] = np.zeros(n_cands, dtype=np.intp)
        if invented:
            codes["inv"][rng.integers(0, n_cands)] = 1
        for g in X.GOAL:
            codes[g] = int(rng.integers(0, X.GOAL[g]))
        if prefer_invented and invented:
            k = int(np.flatnonzero(codes["inv"])[0])
        else:
            k = int(np.argmin(codes["fit2"]))
        events.append((codes, k, f"th{e % 40}"))
    return events


class Grammar(unittest.TestCase):
    def test_the_grammar_is_design_x_rule_over_eleven_candidate_primitives(self):
        g = XI.grammar()
        self.assertEqual(len(g), 11 + 55 + 44)
        self.assertEqual(len(set(g)), len(g))
        self.assertTrue(set(X.grammar()) <= set(g))
        self.assertEqual(sum(1 for s in g if XI.has_inv(s)), 1 + 10 + 4)
        self.assertEqual(XI.width(("inv", "fit2")), 2 * X.CAND["fit2"])


class Improver(unittest.TestCase):
    def test_without_invented_candidates_the_improver_is_design_x(self):
        ev = synthetic(invented=False)
        a = XI.make(ev, start=())
        b = X.make([({p: v for p, v in c.items() if p != "inv"}, k, t) for c, k, t in ev], start=())
        self.assertIs(type(a), X.XModel)
        self.assertEqual(a.state(), b.state())

    def test_a_record_that_prefers_invented_steps_gets_an_observer_of_inv(self):
        ev = synthetic(invented=True, prefer_invented=True)
        m = XI.make(ev, start=())
        self.assertIsInstance(m, XI.XIModel)
        self.assertTrue(any(XI.has_inv(s) for s in m.specs), m.specs)
        # the model puts the invented candidate first on a fresh event
        codes, k, _ = synthetic(n_events=1, invented=True, prefer_invented=True, seed=7)[0]
        cost = m.costs(codes, ("^c", 0), len(codes["inv"]))
        self.assertEqual(int(np.argmin(cost)), k)

    def test_the_state_round_trips(self):
        m = XI.make(synthetic(invented=True, prefer_invented=True), start=())
        st = m.state()
        self.assertEqual(st["primitives"], "xi")
        back = XI.load_model(st)
        self.assertIsInstance(back, XI.XIModel)
        codes, _, _ = synthetic(n_events=1, invented=True, seed=3)[0]
        self.assertTrue(np.allclose(back.scores(codes, 8), m.scores(codes, 8), atol=1e-5))
        plain = X.make([({p: v for p, v in c.items() if p != "inv"}, k, t) for c, k, t in synthetic()], start=())
        self.assertIs(type(XI.load_model(plain.state())), X.XModel)


class ProofForm(unittest.TestCase):
    """On ``set.mm``'s development text with attempt 3's kept lemmas: design xi's search with M6 (no observer of
    ``inv``) proves what design x's search proves, with the same events, and marks exactly the lemmas."""

    @classmethod
    def setUpClass(cls):
        from rsi6.experiments import dev_lemma_invention_4 as D
        from rsi6.experiments.dev_lemma_invention import m6_state, setmm_text
        from rsi6.experiments.pred_sections import dev_text, ranges
        from rsi6.kernel.metamath import Database
        text, _ = setmm_text()
        full = D.arm_text(text, "L")
        cls.db, cls.r = Database.read(dev_text(full)), ranges(full)
        cls.lemmas = set(D.lemma_labels("L"))
        cls.m6 = X.XModel.from_state(m6_state())
        cls.D = D

    def test_the_search_without_observers_of_inv_is_design_x_search(self):
        from rsi6.experiments.dev_proof_p import Attempts, base_library, typed_theorems
        D, db, r = self.D, self.db, self.r
        plain = Attempts(db, self.m6, record=True)
        aware = D.AwareAttempts(db, self.m6, record=True, invented=self.lemmas)
        lib_p, lib_a = base_library(db, r), base_library(db, r)
        tried, marked = 0, 0
        for label, a, e in typed_theorems(db, r["dev"][0], r["section_starts"][1]):
            if e is None:
                continue
            if label in self.lemmas or a.kind == "a":
                lib_p.add(e)
                lib_a.add(e)
                continue
            if tried >= 12:
                break
            p = plain(label, 2000.0, lib_p)
            q = aware(label, 2000.0, lib_a)
            self.assertEqual(p, q, label)
            tried += 1
            lib_p.add(e)
            lib_a.add(e)
        self.assertEqual(plain.proofs, aware.proofs)
        self.assertEqual(len(plain.events), len(aware.events))
        for (c1, k1, t1), (c2, k2, t2) in zip(plain.events, aware.events):
            self.assertEqual((k1, t1), (k2, t2))
            for p in c1:
                self.assertTrue(np.array_equal(np.asarray(c1[p]), np.asarray(c2[p])), p)
            self.assertIn("inv", c2)
            marked += int(np.sum(c2["inv"]))
        self.assertGreater(tried, 5)

    def test_inv_marks_exactly_the_invented_steps(self):
        from rsi6.experiments.dev_proof_p import base_library, typed_theorems
        db, r = self.db, self.r
        lib = base_library(db, r)
        for label, a, e in typed_theorems(db, r["dev"][0], r["section_starts"][1]):
            if e is not None:
                lib.add(e)
        prover = XI.TypedXIProver(db, lib, self.m6, invented=self.lemmas, record=True)
        seen = 0
        for head in list(lib.by_head)[:20]:
            block = X._XBlock(lib.candidates(head), None)
            v = prover._inv_codes(head, block)
            self.assertEqual([int(x) for x in v], [int(c.label in self.lemmas) for c in block.cands])
            seen += int(v.sum())
        self.assertGreater(seen, 0)


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    unittest.main(verbosity=2)
