import json
import unittest
from unittest.mock import patch

import numpy as np

from rsi6.experiments import momentum_reading as study, paired, transfer_reading


PRIOR = {str(i): {"p": .8, "adjusted": 1.} for i in range(588)}


def fixture(n=4, confirmation=False):
    def arms(domain):
        base = -1. if domain in study.CLASSES else 0.
        count = 1 if confirmation else 9
        rows = {a: [[base]*n for _ in range(count)] for a in study.ARMS}
        steps = (8,) if confirmation else range(9)
        rows["full"] = [[base + .1*g]*n for g in steps]
        return rows
    metrics = study.ALLOCATION if confirmation else study.DOMAINS
    return {p: {d: arms(d) for d in metrics} for p in study.PANELS}


class TestMomentumReading(unittest.TestCase):
    def test_actual_sign_flips_correct_family_and_control_counts(self):
        scores = fixture(24)
        scores["A"]["bound"]["plain"][-1] = [.6, .8, .9]*8
        result = study.reading(scores, PRIOR)
        json.dumps(result, allow_nan=False)
        self.assertEqual(result["method"]["family_size"], 692)
        self.assertEqual(result["holm"]["prior/587"]["p"], .8)
        self.assertTrue(result["allocation_significant"])
        self.assertTrue(result["retention_passed"])
        self.assertEqual(result["significant_window"], [16, 24])
        cell = result["panels"]["A"]["bound"]
        self.assertEqual(len(cell["steps"]), 8)
        self.assertEqual(cell["endpoint"], cell["controls"]["frozen"])
        self.assertEqual(cell["endpoint"]["adjusted"], result["holm"]["A/bound/endpoint"]["adjusted"])
        row = cell["controls"]["plain"]
        self.assertEqual((row["wins"], row["ties"], row["losses"]), (8, 8, 8))
        self.assertEqual(row["p"], paired.sign_flip({"all": [.2, 0., -.1]*8})["p"])
        self.assertFalse(result["domains"]["bound"]["plain"]["joint_significant"])

    @patch.object(transfer_reading, "RESAMPLES", 31)
    def test_allocation_and_classification_are_separate_gates(self):
        scores = fixture()
        scores["B"]["feasible"]["accelerated"][-1] = [.8]*4
        scores["B"]["digits"]["full"][-1] = [-1.]*4
        result = study.reading(scores, PRIOR)
        self.assertFalse(result["allocation_passed"])
        self.assertTrue(result["retention_passed"])
        self.assertTrue(result["domains"]["bound"]["accelerated"]["joint_positive"])
        scores["B"]["feasible"]["accelerated"][-1] = [.79]*4
        scores["B"]["digits"]["full"][-1] = [-1.1]*4
        result = study.reading(scores, PRIOR)
        self.assertTrue(result["allocation_passed"])
        self.assertFalse(result["allocation_significant"])
        self.assertFalse(result["retention_passed"])

    @patch.object(transfer_reading, "RESAMPLES", 31)
    def test_streak_requires_shared_interval_and_breaks_on_ties(self):
        scores = fixture()
        scores["B"]["chess"]["full"] = [[x]*4 for x in (-1., -1., -.9, -.8, -.8, -.7, -.6, -.5, -.4)]
        scores["A"]["bound"]["full"] = [[x]*4 for x in (0., .1, .2, .3, .4, .5, .6, .6, .7)]
        scores["A"]["feasible"]["full"] = [[0.]*4]*9
        result = study.reading(scores, PRIOR)
        self.assertEqual(result["window"], [17, 19])
        self.assertEqual(result["longest_common_streak"], 2)
        self.assertEqual(result["transitions"][-1]["generation"], 24)
        self.assertIsNone(result["significant_window"])

    @patch.object(transfer_reading, "_sign_flips", side_effect=lambda x: np.full(x.shape[1], .0001))
    def test_confirmation_is_endpoint_only_and_reprices_the_prior(self, _):
        dev = study.reading(fixture(), PRIOR)
        scores = fixture(confirmation=True)
        result = study.confirm(scores, dev["holm"])
        self.assertEqual(len(result["holm"]), 712)
        self.assertAlmostEqual(result["holm"]["prior/B/digits/G17-G16"]["adjusted"], .0712)
        self.assertAlmostEqual(result["holm"]["B/bound/frozen"]["adjusted"], .0712)
        self.assertTrue(result["allocation_passed"])
        self.assertFalse(result["allocation_significant"])
        self.assertNotIn("retention_passed", result)
        cell = result["panels"]["A"]["bound"]
        self.assertEqual(cell["steps"], [])
        self.assertEqual(len(cell["controls"]), 5)

    def test_bad_families_and_misaligned_scores_fail_closed(self):
        for prior in ({}, {**PRIOR, "5": {}}, {**PRIOR, "0": {"p": float("nan")}}):
            with self.assertRaises(ValueError):
                study.reading(fixture(), prior)
        scores = fixture()
        scores["B"]["digits"]["frozen"][2][3] -= .1
        with self.assertRaisesRegex(ValueError, "frozen"):
            study.reading(scores, PRIOR)
        with self.assertRaisesRegex(ValueError, "same allocation"):
            study.reading({p: {**d, "bound": fixture(5)[p]["bound"]} for p, d in fixture().items()}, PRIOR)
        for bad in ([], [[0.]*4]*8, [[float("inf")]*4]*9):
            scores = fixture()
            scores["A"]["chess"]["ordinary"] = bad
            with self.assertRaises(ValueError):
                study.reading(scores, PRIOR)
        with self.assertRaises(ValueError):
            study.confirm(fixture(), PRIOR)
        scores = fixture(confirmation=True)
        scores["B"]["bound"]["full"] *= 2
        with self.assertRaises(ValueError):
            study.confirm(scores, PRIOR)
