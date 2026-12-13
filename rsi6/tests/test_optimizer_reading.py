import json
import unittest
from unittest.mock import patch

import numpy as np

from rsi6.experiments import optimizer_reading as study, paired, transfer_reading


PRIOR = {str(i): dict(p=0.7, adjusted=1.0) for i in range(356)}


def fixture(n=4):
    def arms():
        rows = {arm: [[-8.] * n for _ in range(9)] for arm in study.ARMS}
        rows["recursive"] = [[g - 8.] * n for g in range(9)]
        return rows
    return {panel: {d: arms() for d in study.DOMAINS} for panel in study.PANELS}


def set_steps(scores, panel, domain, steps):
    row = scores[panel][domain]["recursive"]
    for i, delta in enumerate(steps, 1):
        row[i] = [row[i-1][0] + delta] * len(row[0])


class TestOptimizerReading(unittest.TestCase):
    def test_paired_signs_and_holm_family(self):
        scores = fixture(24)
        scores["B"]["digits"]["skills"][-1] = [-1., 0., 0.5] * 8
        scores["B"]["feasible"]["ordinary"][-1] = [1.] * 24
        result = study.reading(scores, PRIOR)
        json.dumps(result, allow_nan=False)
        self.assertEqual(len(result["holm"]), 476)
        self.assertEqual(result["method"]["family_size"], 476)
        self.assertEqual(result["holm"]["prior/355"]["p"], .7)
        self.assertEqual(result["all_primary"]["significant_window"], [0, 8])
        self.assertTrue(result["two_domain_significant"])
        self.assertTrue(result["self_update_passed"])
        self.assertFalse(result["domains"]["feasible"]["self_update_passed"])
        cell = result["panels"]["B"]["digits"]
        self.assertEqual(cell["n"], 24)
        self.assertEqual(cell["means"]["recursive"], list(range(-8, 1)))
        self.assertEqual(len(cell["steps"]), 8)
        self.assertEqual(set(cell["controls"]), set(study.CONTROLS))
        self.assertEqual(cell["endpoint"]["gain"], 8)
        row = cell["controls"]["skills"]
        self.assertEqual((row["wins"], row["ties"], row["losses"]), (8, 8, 8))
        self.assertEqual(row["p"], paired.sign_flip({"example": [1., 0., -.5] * 8})["p"])
        self.assertEqual(row["adjusted"], result["holm"]["B/digits/skills"]["adjusted"])

    @patch.object(transfer_reading, "_sign_flips", return_value=np.full(15, .0002))
    def test_prior_changes_decision_and_ordinary_is_distinct(self, _):
        scores = fixture()
        result = study.reading(scores, PRIOR)
        self.assertAlmostEqual(result["holm"]["A/chess/G1-G0"]["adjusted"], 476 * .0002)
        self.assertTrue(result["two_domain_passed"])
        self.assertFalse(result["two_domain_significant"])
        self.assertTrue(result["self_update_positive"])
        self.assertFalse(result["self_update_passed"])
        scores["B"]["chess"]["ordinary"][-1] = [0.] * 4
        result = study.reading(scores, PRIOR)
        self.assertTrue(result["all_primary"]["descriptive_passed"])
        self.assertFalse(result["self_update_positive"])
        self.assertFalse(result["domains"]["chess"]["self_update_positive"])

    @patch.object(transfer_reading, "RESAMPLES", 63)
    def test_a_streak_cannot_switch_domains_or_count_the_feasible_diagnostic(self):
        scores = fixture()
        for panel in study.PANELS:
            set_steps(scores, panel, "digits", (1, 1, 0, 0, 0, 0, 0, 0))
            set_steps(scores, panel, "chess", (0, 1, 1, 0, 0, 0, 0, 0))
            set_steps(scores, panel, "bound", (0, 0, 1, 1, 0, 0, 0, 0))
        result = study.reading(scores, PRIOR)
        for domain in study.PRIMARY:
            self.assertTrue(result["domains"][domain]["descriptive_passed"])
        self.assertEqual(result["longest_pair_streak"], 1)
        self.assertEqual(result["longest_common_streak"], 0)
        self.assertIsNone(result["all_primary"]["window"])
        self.assertFalse(result["two_domain_passed"])

    @patch.object(transfer_reading, "RESAMPLES", 63)
    def test_panel_intersection_stalls_ties_and_endpoint(self):
        scores = fixture()
        set_steps(scores, "B", "digits", (1, 1, 0, 1, 1, 0, 0, 0))
        set_steps(scores, "A", "digits", (0, 1, 0, 1, 1, 0, 0, 0))
        set_steps(scores, "B", "chess", (0, 0, 0, 1, 1, 0, 1, 1))
        set_steps(scores, "B", "bound", (1, 1, 1, 0, 0, 0, 0, -3))
        result = study.reading(scores, PRIOR)
        self.assertEqual(result["domains"]["chess"]["window"], [3, 5])
        self.assertEqual(result["domains"]["digits"]["window"], [3, 5])
        self.assertTrue(result["pairs"]["digits+chess"]["descriptive_passed"])
        self.assertTrue(result["two_domain_passed"])
        self.assertFalse(result["all_primary"]["descriptive_passed"])
        self.assertFalse(result["domains"]["bound"]["descriptive_passed"])
        set_steps(scores, "B", "digits", (1, 1, 0, 1, 1, 0, 0, -4))
        self.assertFalse(study.reading(scores, PRIOR)["two_domain_passed"])

    def test_incomplete_inputs_and_changed_frozen_baseline_are_rejected(self):
        scores = fixture()
        with self.assertRaises(ValueError):
            study.reading({"A": scores["A"]}, PRIOR)
        for bad in ({}, {**PRIOR, "2": {"p": float("nan")}}, {**PRIOR, "2": {"adjusted": .01}}):
            with self.assertRaises(ValueError):
                study.reading(scores, bad)
        scores["B"]["bound"]["frozen"][5][0] = -7
        with self.assertRaisesRegex(ValueError, "frozen"):
            study.reading(scores, PRIOR)
        scores = fixture()
        for bad in ([[0.]] * 9, [[0.] * 4] * 8, [[float("inf")] * 4] * 9):
            scores["A"]["chess"]["skills"] = bad
            with self.assertRaises(ValueError):
                study.reading(scores, PRIOR)
        del scores["A"]["chess"]["skills"]
        with self.assertRaises(ValueError):
            study.reading(scores, PRIOR)
