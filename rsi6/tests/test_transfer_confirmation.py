import unittest
from unittest.mock import patch

import numpy as np

from rsi6.experiments import confirm_skill_transfer as confirmation
from rsi6.experiments import transfer_confirmation as inputs
from rsi6.experiments import transfer_reading


class TestTransferConfirmation(unittest.TestCase):
    def test_context_and_query_exclusions_ignore_outcomes(self):
        validation = np.column_stack((np.arange(768), np.zeros(768)))
        test = np.column_stack((np.arange(800) + 1000, np.zeros(800)))
        test[512:517, 0] = [702, 100, 1256, 1900, 1900]
        previous = np.array([[1900]])
        selected = inputs.new_indices(validation, test, previous)
        self.assertEqual(selected, list(range(517, 645)))
        test[:, -1] = np.arange(len(test)) * -10
        self.assertEqual(inputs.new_indices(validation, test, previous), selected)
        with self.assertRaisesRegex(ValueError, "overlaps"):
            inputs.new_indices(validation, test, np.array([[620]]))

    @patch.object(transfer_reading, "RESAMPLES", 127)
    def test_earlier_streak_cannot_replace_frozen_interval(self):
        curves = {name: {domain: {arm: [[g / 10] * 4 for g in range(7)]
                                 for arm in ("full", *transfer_reading.CONTROLS)}
                         for domain in transfer_reading.FLOORS} for name in ("A", "B")}
        previous = {str(i): 1 for i in range(8)}
        original = transfer_reading.reading(curves, previous)
        checks = confirmation.verify_interval(original, original)
        self.assertTrue(checks["fixed_window_passed"])
        self.assertEqual(len(checks["holm_116"]), 116)
        curves["B"]["regression"]["full"][5] = [.4] * 4
        new = transfer_reading.reading(curves, previous)
        self.assertTrue(new["descriptive_passed"])
        self.assertFalse(confirmation.verify_interval(original, new)["fixed_window_passed"])

    def test_sensitivity_counts_single_item_dependency(self):
        rows = [[0.0] * 3 for _ in range(4)] + [[.3, 0, 0], [.4, .1, .1], [.5, .2, .2]]
        result = confirmation.sensitivity({"A": {"regression": {"full": rows}}})
        self.assertEqual(result["A"]["regression"]["retained"], 2)
