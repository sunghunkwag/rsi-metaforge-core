import unittest

import numpy as np

from rsi6.learner.anchored_update import fit_child
from rsi6.learner.design_x import CAND, GOAL, XModel


class TestAnchoredUpdate(unittest.TestCase):
    def setUp(self):
        self.spec = ("same",)
        self.codes = {key: np.zeros(2, dtype=int) for key in CAND}
        self.codes.update(dict.fromkeys(GOAL, 0))
        self.codes["same"] = np.array([0, 1])
        self.events = [(self.codes, 1, "example")]
        self.parent = XModel([self.spec], {self.spec: [0.0, 1.0]}, eps=0.02, floor=0.1, events=7)

    def test_update_is_relative_to_inherited_preference(self):
        state = self.parent.state()
        child = fit_child(self.parent, self.events)
        neutral = XModel([self.spec])
        neutral_child = fit_child(neutral, self.events)
        delta = child.weights[self.spec][1] - self.parent.weights[self.spec][1]
        self.assertGreater(delta, 0)
        self.assertLess(delta, neutral_child.weights[self.spec][1])
        self.assertEqual(child.events, 8)
        self.assertEqual((child.eps, child.floor), (self.parent.eps, self.parent.floor))
        self.assertEqual(self.parent.state(), state)
        np.testing.assert_array_equal(child.weights[self.spec],
                                      XModel.from_state(child.state()).weights[self.spec])

    def test_empty_events_and_empty_specs_retain_parent_state(self):
        self.assertEqual(fit_child(self.parent, []).state(), self.parent.state())
        empty = XModel()
        self.assertEqual(fit_child(empty, self.events).state(), empty.state())
