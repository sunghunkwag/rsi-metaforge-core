import json
import unittest
from unittest.mock import patch

import numpy as np

from rsi6.experiments import paired, transfer_reading as study


PREVIOUS = {str(i): 0.5 for i in range(8)}


def fixture(n=4):
    def arms():
        return {"full": [[g / 10] * n for g in range(7)],
                **{arm: [[0.0] * n for _ in range(7)] for arm in study.CONTROLS}}

    return {p: {d: arms() for d in study.FLOORS} for p in study.PANELS}


class TestTransferReading(unittest.TestCase):
    def test_seed_and_statistic_match_paired_sign_flip(self):
        differences = np.array([[0.1, -0.3, 0.0], [0.2, -0.1, 0.0], [-0.1, -0.2, 0.0],
                                [0.3, 0.1, 0.0], [0.0, 0.1, 0.0]])
        expected = [paired.sign_flip({"domain": col})["p"] for col in differences.T]
        np.testing.assert_array_equal(study._sign_flips(differences), expected)

    def test_family_and_endpoint_controls(self):
        panels = fixture(24)
        panels["B"]["forecasting"]["batch"][-1] = [0.8, 0.6] * 12
        result = study.reading(panels, PREVIOUS)
        json.dumps(result, allow_nan=False)
        self.assertEqual(len(result["holm"]), 64)
        self.assertEqual(result["longest_significant_streak"], 6)
        self.assertTrue(result["inferential_passed"])
        self.assertTrue(result["practical_passed"])
        cell = result["panels"]["B"]["forecasting"]
        self.assertEqual(cell["means"]["full"][0], 0)
        control = cell["controls"]["batch"]
        self.assertEqual([control[k] for k in ("wins", "ties", "losses")], [0, 12, 12])
        self.assertAlmostEqual(control["gain"], -0.1)
        self.assertEqual(control["adjusted"], result["holm"]["B/forecasting/batch"]["adjusted"])

    @patch.object(study, "RESAMPLES", 127)
    def test_two_noncoincident_streaks_and_negative_endpoint_fail(self):
        panels = fixture()
        panels["A"]["forecasting"]["full"] = [[x] * 4 for x in (0, .1, .2, .2, .2, .2, .2)]
        panels["B"]["regression"]["full"] = [[x] * 4 for x in (0, 0, 0, .1, .2, .3, .4)]
        self.assertFalse(study.reading(panels, PREVIOUS)["descriptive_passed"])
        panels["B"]["regression"]["full"] = [[x] * 4 for x in (.1, .2, .3, .4, .5, .6, .05)]
        result = study.reading(panels, PREVIOUS)
        self.assertEqual(result["longest_common_streak"], 2)
        self.assertFalse(result["descriptive_passed"])

    @patch.object(study, "RESAMPLES", 127)
    def test_roundoff_and_small_effects_are_distinguished(self):
        panels = fixture()
        panels["A"]["regression"]["full"] = [[x] * 4 for x in (0, 1e-13, 1e-5, 2e-5, 2e-5, 2e-5, 2e-5)]
        result = study.reading(panels, PREVIOUS)
        self.assertEqual(result["longest_common_streak"], 2)
        self.assertTrue(result["descriptive_passed"])
        self.assertFalse(result["practical_passed"])
        self.assertFalse(result["inferential_passed"])

    def test_refuse_missing_scores_and_bad_values(self):
        for wrong in ([[0.0]] * 7, [[0.0] * 4] * 6, [[float("nan")] * 4] * 7, [[1.2] * 4] * 7):
            panels = fixture()
            panels["A"]["forecasting"]["anchor"] = wrong
            with self.assertRaises(ValueError):
                study.reading(panels, PREVIOUS)
        with self.assertRaises(ValueError):
            study.reading(fixture(), {})
