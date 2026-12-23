"""Synthetic checks of the induction diagnostic's complete paired family."""
import json
import unittest
from unittest.mock import patch

from rsi6.experiments import induction_reading as study, paired


def fixture(n=12):
    def table(domain):
        if domain == "proof":
            steps = [[int(i < (n*g)//4) for i in range(n)] for g in range(5)]
        else:
            steps = [[-1 + g/4] * n for g in range(5)]
        return dict(full=steps, **{a: [steps[0].copy()] for a in study.CONTROLS})

    return {p: {d: table(d) for d in study.DOMAINS} for p in study.PANELS}


class InductionReading(unittest.TestCase):
    def test_real_paired_tests_and_single_holm_family(self):
        scores = fixture()
        scores["A"]["wine"]["full"][-1] = [-.25, -.5, -.75] * 4
        scores["A"]["wine"]["ordinary"] = [[-.5] * 12]
        result = study.reading(scores)
        json.dumps(result, allow_nan=False)
        self.assertEqual(result["method"]["resamples"], 20_000)
        self.assertEqual(result["method"]["family_size"], 54)
        self.assertEqual(len(result["holm"]), 54)
        self.assertEqual(result["holm"], paired.holm({k: v["p"] for k, v in result["holm"].items()}))
        proof = result["panels"]["A"]["proof"]
        self.assertEqual(proof["means"]["full"], [0, .25, .5, .75, 1])
        self.assertEqual(proof["steps"][0]["p"], .25)
        self.assertEqual(proof["controls"]["frozen"]["p"], 2/4096)
        self.assertEqual(proof["controls"]["frozen"]["adjusted"], result["holm"]["A/proof/frozen"]["adjusted"])
        wine = result["panels"]["A"]["wine"]["controls"]["ordinary"]
        self.assertEqual((wine["wins"], wine["losses"], wine["ties"]), (4, 4, 4))
        self.assertEqual(wine["p"], paired.sign_flip({"wine": [.25, 0., -.25]*4})["p"])
        self.assertFalse(result["endpoints"]["ordinary"]["joint_positive"])
        self.assertFalse(result["endpoint"]["joint_positive"])

    @patch.object(study, "RESAMPLES", 31)
    def test_joint_streak_breaks_on_one_panel_tie(self):
        scores = fixture()
        scores["B"]["iris"]["full"][2] = scores["B"]["iris"]["full"][1].copy()
        scores["A"]["proof"]["same_evidence"] = [[1] * 12]
        result = study.reading(scores)
        self.assertEqual(result["window"], [2, 4])
        self.assertEqual(result["longest_common_streak"], 2)
        self.assertEqual(result["longest_significant_streak"], 0)
        self.assertIsNone(result["significant_window"])
        self.assertTrue(result["endpoints"]["frozen"]["joint_positive"])
        self.assertFalse(result["endpoints"]["same_evidence"]["joint_positive"])
        self.assertFalse(result["endpoint"]["joint_positive"])

    @patch.object(paired, "sign_flip", return_value={"p": 1/20001})
    def test_significant_streak_must_also_have_positive_direction(self, _):
        scores = fixture(64)
        result = study.reading(scores)
        self.assertEqual(result["significant_window"], [0, 4])
        self.assertTrue(result["endpoint"]["joint_significant"])
        scores["A"]["proof"]["full"][3] = [0] * 64
        result = study.reading(scores)
        self.assertTrue(result["panels"]["A"]["proof"]["steps"][2]["rejected"])
        self.assertFalse(result["transitions"][2]["joint_significant"])
        self.assertEqual(result["significant_window"], [0, 2])
        self.assertEqual(result["longest_significant_streak"], 2)

    def test_missing_or_malformed_cells_fail_closed_before_testing(self):
        broken = fixture()
        broken["A"]["proof"]["frozen"][0][0] = 1
        with self.assertRaisesRegex(ValueError, "frozen"):
            study.reading(broken)
        for bad in ({}, {"A": {}}, {**fixture(), "A": {}}, {**fixture(), "C": {}}):
            self.assertRaises(ValueError, study.reading, bad)
        for domain, value in (("proof", .5), ("wine", .5), ("iris", -3), ("iris", float("inf")),
                              ("iris", float("nan")), ("wine", "-.1")):
            bad = fixture()
            bad["B"][domain]["reset"][0][0] = value
            self.assertRaises(ValueError, study.reading, bad)
        for value in ([], [[]], [[0]], [0]*12, [[0]*12]*2):
            bad = fixture()
            bad["B"]["proof"]["reset"] = value
            self.assertRaises(ValueError, study.reading, bad)
        bad = fixture()
        del bad["A"]["wine"]["ordinary"]
        self.assertRaises(ValueError, study.reading, bad)
        bad = fixture()
        bad["A"]["iris"]["full"].pop()
        self.assertRaises(ValueError, study.reading, bad)
