"""Design z: design y's improver only where the record represents the kinds it judges.

    python -m rsi6.tests.test_design_z
"""
from __future__ import annotations

import json
import sys
import unittest

from rsi6.learner import design_x as X
from rsi6.learner import design_y as Y
from rsi6.learner import design_z as Z
from rsi6.tests.test_design_y import old, planted, young


class TestDesignZ(unittest.TestCase):
    def test_a_kind_counts_only_when_half_of_it_was_proved(self):
        kinds = [0] * 60 + [1] * 60 + [2] * 60
        self.assertEqual(Z.counted_kinds(kinds, {0: 1.0, 1: 0.6, 2: 0.4}), [0, 1])
        self.assertEqual(Z.counted_kinds(kinds, {0: 1.0, 1: 0.2, 2: 0.9}), [0, 2])
        self.assertEqual(Z.counted_kinds([0] * 60 + [1] * 30, {0: 1.0, 1: 1.0}), [0])    # too few events

    def test_a_kind_barely_reached_leaves_design_x(self):
        ev = planted(150, young, seed=1, names="a") + planted(150, old, seed=2, names="b")
        kinds = [0] * 150 + [1] * 150
        z = Z.make(ev, kinds, {0: 1.0, 1: 0.2}, start=[("age",)])
        x = X.make(ev, start=[("age",)])
        self.assertEqual(json.dumps(z.state(), sort_keys=True), json.dumps(x.state(), sort_keys=True))

    def test_kinds_that_are_represented_get_design_y(self):
        ev = planted(150, young, seed=1, names="a") + planted(150, old, seed=2, names="b")
        kinds = [0] * 150 + [1] * 150
        z = Z.make(ev, kinds, {0: 1.0, 1: 0.8}, start=[("age",)])
        y = Y.make(ev, kinds, start=[("age",)])
        self.assertEqual(json.dumps(z.state(), sort_keys=True), json.dumps(y.state(), sort_keys=True))
        self.assertNotIn(("age",), z.specs)


if __name__ == "__main__":
    sys.setrecursionlimit(20000)
    unittest.main()
