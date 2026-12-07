"""Tests of the paired comparisons of the decision rules of 2026-12-07 (rsi6/experiments/paired.py)."""
import math
import unittest

from rsi6.experiments import paired


class TestSignTest(unittest.TestCase):
    def test_small_cases_by_hand(self):
        self.assertAlmostEqual(paired.sign_test_two_sided(0, 5), 2 / 32)
        self.assertAlmostEqual(paired.sign_test_two_sided(5, 5), 2 / 32)
        self.assertEqual(paired.sign_test_two_sided(2, 4), 1.0)          # 2 * 11/16 is capped at 1
        self.assertEqual(paired.sign_test_two_sided(0, 0), 1.0)
        self.assertAlmostEqual(paired.sign_test_two_sided(1, 10), 2 * 11 / 1024)

    def test_symmetry_and_range(self):
        for n in range(0, 40):
            for k in range(0, n + 1):
                p = paired.sign_test_two_sided(k, n)
                self.assertGreaterEqual(p, 0.0)
                self.assertLessEqual(p, 1.0)
                self.assertEqual(p, paired.sign_test_two_sided(n - k, n))

    def test_large_counts_do_not_lose_precision(self):
        p = paired.sign_test_two_sided(411, 412)                        # amendment 7, T1 against T0
        self.assertGreater(p, 0.0)
        self.assertAlmostEqual(math.log10(p), math.log10(2 * 413 / 2 ** 412), places=9)

    def test_rejects_impossible_counts(self):
        with self.assertRaises(ValueError):
            paired.sign_test_two_sided(6, 5)
        with self.assertRaises(ValueError):
            paired.sign_test_two_sided(-1, 5)


class TestMcNemar(unittest.TestCase):
    def test_counts_the_discordant_items(self):
        r = paired.mcnemar({1, 2, 3, 4}, {3, 4, 5})
        self.assertEqual((r["a"], r["b"], r["difference"], r["gained"], r["lost"]), (4, 3, 1, 2, 1))
        self.assertEqual(r["p"], paired.sign_test_two_sided(2, 3))

    def test_a_known_reading(self):
        # amendment 8 at 20,000 units, T6 against TR: 35 gained, 22 lost (independently recounted)
        a = set(range(35)) | set(range(100, 800))
        b = set(range(35, 57)) | set(range(100, 800))
        r = paired.mcnemar(a, b)
        self.assertEqual((r["gained"], r["lost"], r["difference"]), (35, 22, 13))
        self.assertAlmostEqual(r["p"], 0.1110, places=3)

    def test_items_outside_the_measured_set_are_an_error(self):
        with self.assertRaises(ValueError):
            paired.mcnemar({1, 2}, {3}, items={1, 2})


class TestSignFlip(unittest.TestCase):
    def test_repeats_exactly_and_detects_a_clear_shift(self):
        diffs = {"x": [0.02, 0.03, 0.01, 0.025] * 4, "y": [0.01, 0.015, 0.02, 0.012] * 4}
        r1 = paired.sign_flip(diffs, resamples=4000)
        r2 = paired.sign_flip(diffs, resamples=4000)
        self.assertEqual(r1, r2)
        self.assertLess(r1["p"], 0.001)
        self.assertGreater(r1["mean"], 0)

    def test_no_shift_is_not_significant(self):
        diffs = {"x": [0.01, -0.01] * 8, "y": [0.02, -0.02] * 8}
        r = paired.sign_flip(diffs, resamples=4000)
        self.assertAlmostEqual(r["mean"], 0.0)
        self.assertGreater(r["p"], 0.5)


class TestHolm(unittest.TestCase):
    def test_step_down(self):
        out = paired.holm({"a": 0.01, "b": 0.04, "c": 0.03})
        self.assertAlmostEqual(out["a"]["adjusted"], 0.03)
        self.assertAlmostEqual(out["c"]["adjusted"], 0.06)
        self.assertAlmostEqual(out["b"]["adjusted"], 0.06)                 # monotone: max with the step before
        self.assertEqual([out[k]["rejected"] for k in "abc"], [True, False, False])

    def test_single_comparison_is_unchanged(self):
        out = paired.holm({"only": 0.04})
        self.assertEqual(out["only"]["adjusted"], 0.04)
        self.assertTrue(out["only"]["rejected"])


if __name__ == "__main__":
    unittest.main()
