import json
import unittest
from unittest.mock import patch

import numpy as np

from rsi6.experiments import paired, transfer_reading, update_reading as study


PREVIOUS = {str(i): 0.5 for i in range(116)}


def fixture(n=4):
    def arms():
        rows = {arm: [[0.0] * n for _ in range(7)] for arm in study.ARMS}
        rows["full"] = [[g / 10] * n for g in range(7)]
        return rows

    return {panel: {d: arms() for d in study.FLOORS} for panel in study.PANELS}


class TestUpdateReading(unittest.TestCase):
    def test_family_endpoints_and_control_directions(self):
        scores = fixture(24)
        scores["B"]["forecasting"]["isolated"][-1] = [0.8] * 24
        scores["A"]["regression"]["shared"][-1] = [0.2, 0.6, 0.7] * 8
        result = study.reading(scores, PREVIOUS)
        json.dumps(result, allow_nan=False)
        self.assertEqual(result["method"]["family_size"], 164)
        self.assertEqual(len(result["holm"]), 164)
        self.assertEqual(result["holm"]["previous/115"]["p"], 0.5)
        self.assertTrue(result["inferential_passed"])
        self.assertTrue(result["practical_inferential_passed"])
        self.assertTrue(result["recurrence_passed"])
        self.assertFalse(result["transfer_positive"])
        self.assertFalse(result["transfer_passed"])
        self.assertTrue(result["holm"]["B/forecasting/isolated"]["rejected"])
        cell = result["panels"]["A"]["regression"]
        self.assertEqual(cell["means"]["fixed"], [0.0] * 7)
        self.assertEqual(set(cell["controls"]), {"shared", "batch", "reset", "reversed", "isolated"})
        self.assertAlmostEqual(cell["endpoint"]["gain"], 0.6)
        row = cell["controls"]["shared"]
        self.assertEqual((row["wins"], row["ties"], row["losses"]), (8, 8, 8))
        self.assertAlmostEqual(row["gain"], 0.1)
        self.assertEqual(row["p"], paired.sign_flip({"law": [0.4, 0.0, -0.1] * 8})["p"])
        self.assertEqual(row["adjusted"], result["holm"]["A/regression/shared"]["adjusted"])

    @patch.object(transfer_reading, "_sign_flips", return_value=np.full(12, 0.0005))
    def test_historical_family_changes_the_decision(self, _):
        result = study.reading(fixture(), PREVIOUS)
        self.assertAlmostEqual(result["panels"]["A"]["regression"]["steps"][0]["adjusted"], 164 * 0.0005)
        self.assertTrue(result["descriptive_passed"])
        self.assertTrue(result["recurrence_positive"])
        self.assertTrue(result["transfer_positive"])
        self.assertFalse(result["inferential_passed"])
        self.assertFalse(result["recurrence_passed"])
        self.assertFalse(result["transfer_passed"])

    @patch.object(transfer_reading, "RESAMPLES", 127)
    def test_common_transitions_and_endpoint_are_both_required(self):
        scores = fixture()
        scores["A"]["forecasting"]["full"] = [[x] * 4 for x in (0, .1, .2, .2, .2, .2, .2)]
        scores["B"]["regression"]["full"] = [[x] * 4 for x in (0, 1e-12, .1, .2, .3, .4, .5)]
        result = study.reading(scores, PREVIOUS)
        self.assertEqual(result["longest_common_streak"], 1)
        self.assertFalse(result["descriptive_passed"])
        scores["B"]["regression"]["full"] = [[x] * 4 for x in (0, .1, .2, .3, .4, .5, 0)]
        result = study.reading(scores, PREVIOUS)
        self.assertEqual(result["longest_common_streak"], 2)
        self.assertFalse(result["descriptive_passed"])

    @patch.object(transfer_reading, "RESAMPLES", 127)
    def test_both_floors_apply_to_increments_and_endpoints(self):
        scores = fixture()
        for domain, floor in (("forecasting", 1e-5), ("regression", 1e-4)):
            cell = scores["B"][domain]
            cell["full"] = [[x * floor] * 4 for x in (0, 1, 2, 2, 2, 2, 0.5)]
            result = study.reading(scores, PREVIOUS)
            self.assertEqual(result["longest_practical_streak"], 2)
            self.assertTrue(result["descriptive_passed"])
            self.assertFalse(result["practical_passed"])
            cell["full"][-1] = [floor] * 4
            self.assertTrue(study.reading(scores, PREVIOUS)["practical_passed"])
            cell["full"][1] = [0.5 * floor] * 4
            self.assertFalse(study.reading(scores, PREVIOUS)["practical_passed"])
            cell["full"][1] = [floor] * 4

    @patch.object(transfer_reading, "RESAMPLES", 127)
    def test_leave_one_out_tracks_dependence_on_a_single_law(self):
        scores = fixture(3)
        cell = scores["A"]["regression"]
        cell["full"] = [[0.1] * 3, [0.4, 0.0, 0.0]] + [[0.5] * 3 for _ in range(5)]
        cell["fixed"] = [[0.1] * 3 for _ in range(7)]
        result = study.reading(scores, PREVIOUS)
        step = result["panels"]["A"]["regression"]["steps"][0]
        self.assertAlmostEqual(step["loo_min"], -0.1)
        self.assertAlmostEqual(step["loo_max"], 0.1)
        self.assertTrue(result["descriptive_passed"])
        self.assertFalse(result["loo_passed"])

    def test_invalid_panels_arms_shapes_values_and_history(self):
        scores = fixture()
        with self.assertRaises(ValueError):
            study.reading({"A": scores["A"]}, PREVIOUS)
        for prior in ({}, {**PREVIOUS, "0": float("nan")}, {**PREVIOUS, "1": 1.2}):
            with self.assertRaises(ValueError):
                study.reading(scores, prior)
        for bad in ([[0.0]] * 7, [[0.0] * 4] * 6, [[float("inf")] * 4] * 7, [[-0.1] * 4] * 7):
            scores["B"]["regression"]["batch"] = bad
            with self.assertRaises(ValueError):
                study.reading(scores, PREVIOUS)
        del scores["B"]["regression"]["batch"]
        with self.assertRaises(ValueError):
            study.reading(scores, PREVIOUS)

    def test_fixed_arm_matches_full_g0_itemwise_throughout(self):
        scores = fixture()
        cell = scores["A"]["forecasting"]
        cell["full"][0] = [0.2, 0.1, 0.0, 0.0]
        cell["fixed"] = [[0.1, 0.2, 0.0, 0.0] for _ in range(7)]
        with self.assertRaisesRegex(ValueError, "fixed"):
            study.reading(scores, PREVIOUS)
        cell["full"][0] = cell["fixed"][0]
        cell["fixed"][4] = [0.2, 0.1, 0.0, 0.0]
        with self.assertRaisesRegex(ValueError, "fixed"):
            study.reading(scores, PREVIOUS)
