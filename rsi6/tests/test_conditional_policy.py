import unittest

from rsi6.learner.conditional_policy import choose, learn


def row(value, losses):
    return {"x": [value, 0.0, 0.0, 0.0], "loss": losses}


class TestConditionalPolicy(unittest.TestCase):
    def test_frozen_prefix_conditional_override_and_first_tie(self):
        left = row(1, [2.0, 0.0, 0.0, 3.0, 3.0])
        right = row(2, [0.0, 3.0, 3.0, 3.0, 3.0])
        block = [left, right] * 4
        policies = learn(block * 4)
        self.assertEqual(policies[0], [])
        self.assertEqual(policies[1], [dict(feature=0, side="<=", threshold=1, action=1)])
        self.assertEqual(choose(policies[1], left["x"]), 1)
        self.assertEqual(choose(policies[1], right["x"]), 0)
        self.assertEqual(policies[1:], [policies[1]] * 4)
        changed_suffix = [row(99, [99.0, 99.0, 0.0, 99.0, 99.0])] * 24
        self.assertEqual(learn(block + changed_suffix)[:2], policies[:2])

    def test_minimum_region_size_and_no_parent_change_on_tie(self):
        few = [row(1, [1, 0, 2, 2, 2])] * 3
        many = [row(2, [0, 2, 2, 2, 2])] * 5
        policies = learn((few + many) * 4)
        self.assertEqual(policies[1], [])
        self.assertEqual(choose(policies[2], few[0]["x"]), 1)
        self.assertEqual(learn([row(1, [0.1] * 5)] * 16), [[]] * 5)

    def test_last_matching_override_wins(self):
        policy = [dict(feature=None, side=None, threshold=None, action=3),
                  dict(feature=0, side=">", threshold=2, action=4)]
        self.assertEqual(choose(policy, [2, 0, 0, 0]), 3)
        self.assertEqual(choose(policy, [3, 0, 0, 0]), 4)
