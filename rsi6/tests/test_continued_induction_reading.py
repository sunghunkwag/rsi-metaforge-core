"""Synthetic continuation tables only. No archived task outcomes are used."""
import json
import unittest
from unittest.mock import patch

from rsi6.experiments import continued_induction_reading as study, paired


def prior():
    names = ["G1-G0", "G2-G1", "G3-G2", "G4-G3", *study.CONTROLS]
    return {f"{p}/{d}/{key}": {"p": .9, "adjusted": 1.}
            for p in ("A", "B") for d in ("proof", "wine", "iris") for key in names}


def fixture(block=1):
    n = 9 * block

    def table(domain):
        if domain == "proof":
            rows = [[int(i < g*block) for i in range(n)] for g in range(1, 10)]
            frozen = 0
        else:
            rows = [[-1 + g/10]*n for g in range(1, 10)]
            frozen = -1.
        return dict(full=rows, **{a: [[frozen]*n] for a in study.CONTROLS})

    return {p: {d: table(d) for d in study.DOMAINS} for p in study.PANELS}


class ContinuedInductionReading(unittest.TestCase):
    @patch.object(paired, "sign_flip", return_value={"p": .1})
    def test_all_158_tests_reprice_the_old_family_and_include_guide(self, flips):
        old = prior()
        old["A/proof/frozen"]["p"] = .0001
        scores = fixture()
        scores["B"]["guide"]["same_evidence"] = [[-.25, -.1, 0.]*3]
        result = study.reading(scores, old)
        json.dumps(result, allow_nan=False)
        self.assertEqual(result["method"]["previous"], 54)
        self.assertEqual(result["method"]["family_size"], 158)
        self.assertEqual(len(result["holm"]), 158)
        self.assertEqual(result["holm"], paired.holm({k: row["p"] for k, row in result["holm"].items()}))
        self.assertAlmostEqual(result["holm"]["prior/A/proof/frozen"]["adjusted"], .0158)
        self.assertEqual(old["A/proof/frozen"]["adjusted"], 1.)
        self.assertEqual(flips.call_count, 2 * 3 * 13)
        self.assertEqual(flips.call_args.kwargs, {"resamples": 20000, "seed": 20261207})
        self.assertIn("B/guide/G12-G11", result["holm"])
        self.assertIn("A/wine/G5-G4", result["holm"])
        proof = result["panels"]["A"]["proof"]
        self.assertEqual(proof["means"]["full"][0], 1/9)
        self.assertEqual(proof["means"]["frozen"], [0.])
        self.assertEqual(proof["controls"]["frozen"]["p"], 2/512)
        guide = result["panels"]["B"]["guide"]["controls"]["same_evidence"]
        self.assertEqual((guide["wins"], guide["ties"], guide["losses"]), (3, 3, 3))
        self.assertEqual(guide["adjusted"], result["holm"]["B/guide/same_evidence"]["adjusted"])
        self.assertEqual(result["window"], [4, 12])
        self.assertIsNone(result["significant_window"])

    @patch.object(paired, "sign_flip", return_value={"p": 1/20001})
    def test_guide_can_neither_block_nor_rescue_primary_gains(self, _):
        scores = fixture(16)
        scores["B"]["guide"]["full"].reverse()
        scores["B"]["guide"]["ordinary"] = [[0.]*144]
        result = study.reading(scores, prior())
        self.assertTrue(result["endpoint"]["joint_significant"])
        self.assertEqual(result["significant_window"], [4, 12])
        self.assertEqual(result["longest_significant_streak"], 8)
        self.assertEqual([r["generation"] for r in result["transitions"]], list(range(5, 13)))
        scores["B"]["guide"]["full"].reverse()
        proof = scores["A"]["proof"]
        proof["full"][3] = proof["full"][2].copy()
        proof["same_evidence"] = [proof["full"][-1].copy()]
        result = study.reading(scores, prior())
        self.assertEqual(result["window"], [7, 12])
        self.assertEqual(result["longest_common_streak"], 5)
        self.assertEqual(result["significant_window"], [7, 12])
        self.assertFalse(result["endpoint"]["joint_positive"])
        self.assertFalse(result["endpoints"]["same_evidence"]["joint_significant"])
        self.assertTrue(result["endpoints"]["ordinary"]["joint_significant"])

    def test_changed_prior_and_malformed_inputs_fail_closed(self):
        bad = prior()
        entry = bad.pop("A/proof/G1-G0")
        bad["A/proof/G5-G4"] = entry
        for previous in ({}, bad, None, {**prior(), "extra": entry}):
            self.assertRaises(ValueError, study.reading, fixture(), previous)
        for p in (float("nan"), float("inf"), -1, 1.1, True, ".1", None):
            bad = prior()
            bad["B/wine/skills"]["p"] = p
            self.assertRaises(ValueError, study.reading, fixture(), bad)
        for domain, value in (("guide", -1.1), ("guide", .01), ("iris", -2.1),
                              ("wine", float("nan")), ("proof", .7)):
            data = fixture()
            data["B"][domain]["full"][0][0] = value
            self.assertRaises(ValueError, study.reading, data, prior())
        for arm, value in (("full", [[0.]*9]*8), ("frozen", [[0.]*9]*2),
                           ("skills", [[]]), ("ordinary", [[0.]])):
            data = fixture()
            data["A"]["wine"][arm] = value
            self.assertRaises(ValueError, study.reading, data, prior())
        data = fixture()
        del data["B"]["guide"]
        self.assertRaises(ValueError, study.reading, data, prior())
