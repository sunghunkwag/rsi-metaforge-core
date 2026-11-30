"""Design k: design z's improver with every kind of the record weighed alike.

    python -m rsi6.tests.test_design_k
"""
from __future__ import annotations

import json
import sys
import unittest

import numpy as np

from rsi6.learner import design_k as K
from rsi6.learner import design_x as X
from rsi6.tests.test_design_y import fit3, old, planted, young


class TestDesignK(unittest.TestCase):
    def test_every_counted_kind_weighs_the_same(self):
        kinds = np.array([0] * 300 + [1] * 100 + [2] * 50)
        w = K.balanced(kinds, [0, 1])
        self.assertAlmostEqual(w[kinds == 0].sum(), w[kinds == 1].sum())
        self.assertAlmostEqual(w[kinds == 0].sum() + w[kinds == 1].sum(), 400.0)
        self.assertTrue(np.all(w[kinds == 2] == 1.0))

    def test_unit_weights_are_design_x_fit(self):
        rec = X.Record(planted(120, young, seed=5))
        sub = rec.subset(np.ones(rec.n, dtype=bool))
        a = X.fit(sub, [("fit2",), ("age",)], 1.0)
        b = K.wfit(sub, [("fit2",), ("age",)], 1.0, np.ones(sub.n))
        for s in a:
            self.assertTrue(np.allclose(a[s], b[s], atol=1e-6))

    def test_fewer_than_two_counted_kinds_is_design_x(self):
        ev = planted(150, young, seed=1, names="a") + planted(150, old, seed=2, names="b")
        kinds = [0] * 150 + [1] * 150
        k = K.make(ev, kinds, {0: 1.0, 1: 0.2}, start=[("age",)])
        x = X.make(ev, start=[("age",)])
        self.assertEqual(json.dumps(k.state(), sort_keys=True), json.dumps(x.state(), sort_keys=True))

    def test_a_small_kind_is_not_drowned(self):
        big = planted(400, young, seed=3, names="a")      # the used candidate is the youngest
        small = planted(80, old, seed=4, names="b")       # here the oldest
        rec = X.Record(big + small)
        kinds = np.array([0] * 400 + [1] * 80)
        sub = rec.subset(np.ones(rec.n, dtype=bool))
        plain = K.wfit(sub, [("age",)], 1.0, np.ones(sub.n))[("age",)]
        even = K.wfit(sub, [("age",)], 1.0, K.balanced(kinds, [0, 1]))[("age",)]
        self.assertGreater(even[6] - even[0], plain[6] - plain[0])   # the small kind's preference counts more


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    unittest.main()
