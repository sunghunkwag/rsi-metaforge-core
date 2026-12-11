import unittest

from rsi6.experiments.score_frozen_panels import endpoint


class TestFrozenPanels(unittest.TestCase):
    def test_first_transition_is_excluded_and_scores_are_unrounded(self):
        report = endpoint([0, 14, 20, 24, 29], [12.43, 11.35, 11.065234, 11.067928, 11.00])
        self.assertEqual(report["eligible_joint_transitions"], [True, False, True])
        self.assertFalse(report["success"])

    def test_either_eligible_pair_can_pass_but_both_domains_must_improve_together(self):
        self.assertTrue(endpoint([0, 1, 2, 3, 3], [9, 8, 7, 6, 6])["success"])
        self.assertTrue(endpoint([0, 1, 1, 2, 3], [9, 8, 8, 7, 6])["success"])
        self.assertFalse(endpoint([0, 1, 2, 3, 3], [9, 8, 8, 7, 6])["success"])
        self.assertFalse(endpoint([0, 1, 2, 3, 4], [5, 4, 3, 2, 5])["success"])

    def test_incomplete_or_nonfinite_curves_are_rejected(self):
        with self.assertRaises(ValueError):
            endpoint([0, 1, 2, 3], [5, 4, 3, 2, 1])
        with self.assertRaises(ValueError):
            endpoint([0, 1, 2, 3, 4], [5, float("nan"), 3, 2, 1])
