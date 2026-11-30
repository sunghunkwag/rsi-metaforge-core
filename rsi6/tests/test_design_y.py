"""Design y: an improver that judges observers across the kinds of its record.

    python -m rsi6.tests.test_design_y
"""
from __future__ import annotations

import json
import sys
import unittest

import numpy as np

from rsi6.learner import design_x as X
from rsi6.learner import design_y as Y


def planted(n_events, kind_rule, seed=0, names="t"):
    """Ten candidates with random primitives; ``kind_rule(codes, k)`` plants what the used candidate looks like."""
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n_events):
        n = 10
        codes = {p: rng.integers(0, X.CAND[p], n).astype(np.intp) for p in X.CAND}
        for g in X.GOAL:
            codes[g] = int(rng.integers(0, X.GOAL[g]))
        k = int(rng.integers(0, n))
        kind_rule(codes, k)
        out.append((codes, k, f"{names}{i % 41}"))
    return out


def fit3(codes, k):
    codes["fit2"] = np.where(codes["fit2"] == 3, 0, codes["fit2"])
    codes["fit2"][k] = 3


def young(codes, k):
    fit3(codes, k)
    codes["age"] = np.where(codes["age"] == 0, 1, codes["age"])
    codes["age"][k] = 0


def old(codes, k):
    fit3(codes, k)
    codes["age"] = np.where(codes["age"] == 6, 5, codes["age"])
    codes["age"][k] = 6


class TestKinds(unittest.TestCase):
    def test_folds_need_two_kinds_that_count(self):
        ev = planted(120, fit3)
        rec = X.Record(ev)
        self.assertIsNone(Y.kind_folds(rec, [0] * 120))
        self.assertIsNone(Y.kind_folds(rec, [0] * 100 + [1] * 20))          # the second kind does not count
        folds = Y.kind_folds(rec, [0] * 60 + [1] * 60)
        self.assertEqual(len(folds), 1)
        tr, te = folds[0]
        self.assertEqual(int(tr.sum()), 60)
        self.assertTrue(np.all(tr[:60]) and np.all(te[60:]))

    def test_three_kinds_are_read_in_order(self):
        rec = X.Record(planted(180, fit3))
        folds = Y.kind_folds(rec, [0] * 60 + [1] * 60 + [2] * 60)
        self.assertEqual([int(tr.sum()) for tr, _ in folds], [60, 120])
        self.assertEqual([int(te.sum()) for _, te in folds], [60, 60])


class TestImprover(unittest.TestCase):
    def test_one_kind_is_design_x(self):
        ev = planted(150, young)
        a = Y.make(ev, [0] * len(ev))
        b = X.make(ev)
        self.assertEqual(json.dumps(a.state(), sort_keys=True), json.dumps(b.state(), sort_keys=True))

    def test_what_does_not_carry_is_removed_and_what_does_is_kept(self):
        ev = planted(150, young, seed=1, names="a") + planted(150, old, seed=2, names="b")
        kinds = [0] * 150 + [1] * 150
        m = Y.make(ev, kinds, start=[("age",)])
        self.assertNotIn(("age",), m.specs)                                   # inherited, and wrong on the later kind
        self.assertTrue(any("fit2" in s for s in m.specs))                    # right on both
        self.assertTrue(any("remove" in c for c in m.chosen))
        x = X.make(ev, start=[("age",)])
        self.assertIn(("age",), x.specs)                                      # design x keeps what it inherits

    def test_the_model_is_handed_on_unchanged(self):
        ev = planted(150, young, seed=3, names="a") + planted(150, fit3, seed=4, names="b")
        m = Y.make(ev, [0] * 150 + [1] * 150)
        again = X.XModel.from_state(json.loads(json.dumps(m.state())))
        codes, _, _ = planted(1, fit3, seed=9)[0]
        self.assertTrue(np.allclose(m.costs(codes, None, 10), again.costs(codes, None, 10), atol=1e-5))


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    unittest.main()
